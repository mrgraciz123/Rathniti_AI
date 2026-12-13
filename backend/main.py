"""
Rathniti AI — Unified Urban Mobility Platform API
Supports both Transport Operator Dashboard and Passenger Experience.
Phase 2 to 7: Real Data Architecture, LCTSL Route 101, Real GPS Ingestion, and ETA Engine.
Phase 8 (M3): Pedestrian Walking Network — OSM-derived graph routing.
"""

import os
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional
from fastapi import FastAPI, HTTPException, Query, Header, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.models import (
    FleetResponse,
    Vehicle,
    VehicleCreateUpdate,
    RouteListResponse,
    DemandResponse,
    OptimizationResult,
    ChaloStatus,
    NearbyResponse,
    JourneyPlanResponse,
    BusDetailResponse,
    OccupancyResponse,
    AlertsResponse,
    GPSLocationPayload,
    GPSLocationResponse,
    ETAResponse,
    RouteTimetableResponse,
    DemandSurveyPayload,
    ChaloCredentials,
    ChaloHealthReport,
    ChaloTelemetryPacket,
    ETAObservationCreate,
    ETAQualityReport,
)
from backend.fleet_service import fleet_service
from backend.demand_service import demand_service
from backend.optimizer import optimizer
from backend.chalo_adapter import chalo_adapter
from backend.simulation_service import simulation_service
from backend.passenger_service import passenger_service
from backend.lctsl_importer import lctsl_importer, LCTSL_ROUTE_101_SPEC
from backend.gps_service import gps_service, DuplicateProviderEventError, StorageUnavailableError
from backend.eta_engine import real_eta_engine
from backend.demand_provenance import demand_provenance_service
from backend.eta_validator import eta_validator
from backend.database import SessionLocal, ChaloVehicleMappingDB
from backend.runtime_config import get_runtime_environment, is_demo, is_production
from backend.data_availability import Availability
from backend.routing.models import (
    RecalculateJourneyRequest,
    RecalculateJourneyResponse,
    RecommendJourneyRequest,
    RecommendJourneyResponse,
    VehicleTrajectoryResponse,
)
from backend.routing.network_loader import load_transit_network
from backend.routing.opportunistic import opportunistic_engine
from backend.routing.trajectory import trajectory_predictor
from backend.sustainability_service import compute_network_sustainability_overview
from backend.security import (
    verify_admin_key,
    check_rate_limit,
    mask_secret,
)
from backend.provider_registry import (
    ProviderAuthError,
    ProviderState,
    provider_registry,
    verify_provider_admin_key,
)
from backend.weather_service import WeatherUnavailableError, open_meteo_adapter
from backend.ml.models.demand_predictor import ModelLoadError, ml_demand_predictor
from backend.ml.models.router import ml_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load v2 ML demand models once during application startup (inference-only)."""
    try:
        ml_demand_predictor.load_models()
    except ModelLoadError as exc:
        logger.warning("ML v2 demand models not loaded at startup: %s", exc)
    yield


# Initialize FastAPI application
app = FastAPI(
    title="Rathniti AI — Unified Urban Mobility Platform API",
    description="Real-world urban mobility intelligence platform for Lucknow, India (LCTSL Integration)",
    version="1.2.0",
    lifespan=lifespan,
)
app.include_router(ml_router)

# CORS configuration: configurable via CORS_ORIGINS, defaulting to local frontend ports.
# Wildcard '*' is explicitly disallowed because allow_credentials=True.
cors_env = os.getenv("CORS_ORIGINS")
allowed_origins = (
    [o.strip() for o in cors_env.split(",") if o.strip() and o.strip() != "*"]
    if cors_env
    else [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def prevent_unverified_production_responses(request: Request, call_next):
    """Quarantine operational APIs until a real provider adapter is implemented."""
    public_provider_status = request.url.path == "/api/providers" and request.method == "GET"
    provider_admin = request.url.path.startswith("/api/admin/providers")
    public_static_network = (
        request.method in {"GET", "POST"}
        and request.url.path in {
            "/api/walking/data-status", "/api/walking/nearest-node", "/api/walking/route",
            "/api/road/data-status", "/api/road/nearest-node", "/api/road/route",
        }
    )
    if is_production() and request.method != "OPTIONS" and not public_provider_status and not provider_admin and not public_static_network and request.url.path not in {
        "/health", "/api/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"
    }:
        response = JSONResponse(
            status_code=503,
            content={
                "availability": Availability.UNAVAILABLE.value,
                "data": None,
                "source_metadata": None,
                "recorded_at": None,
                "received_at": None,
                "verification_status": "UNKNOWN",
                "freshness_status": "UNAVAILABLE",
                "data_quality_status": "UNKNOWN",
                "message": "No authorized, verified live data provider is connected.",
            },
        )
        origin = request.headers.get("origin")
        if origin in allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Vary"] = "Origin"
        return response
    if is_demo() and request.method != "OPTIONS":
        allowed_demo_gets = {
            "/health",
            "/api/health",
            "/docs",
            "/docs/oauth2-redirect",
            "/redoc",
            "/openapi.json",
            "/routes",
            "/api/routes",
            "/routes/101/timetable",
            "/api/routes/101/timetable",
            "/demand",
            "/api/demand",
            "/vehicles",
            "/api/vehicles",
            "/ml/demo-catalog",
            "/passenger/routes",
            "/api/passenger/routes",
            "/passenger/stops",
            "/api/passenger/stops",
            "/passenger/nearby",
            "/api/passenger/nearby",
            "/passenger/alerts",
            "/api/passenger/alerts",
            "/passenger/occupancy",
            "/api/passenger/occupancy",
            "/passenger/journey-plan",
            "/api/passenger/journey-plan",
            "/api/walking/data-status",
            "/api/road/data-status",
            "/api/provenance/audit",
            "/network/multimodal",
            "/api/network/multimodal",
            "/sustainability/overview",
            "/api/sustainability/overview",
        }
        allowed_demo_get_prefixes = (
            "/vehicles/",
            "/api/vehicles/",
            "/passenger/bus/",
            "/api/passenger/bus/",
            "/journeys/",
            "/api/journeys/",
        )
        allowed_demo_posts = {
            "/ml/demo-forecast",
            "/optimize",
            "/api/optimize",
            "/simulation/tick",
            "/api/simulation/tick",
            "/journeys/recommend",
            "/api/journeys/recommend",
            "/journeys/recalculate",
            "/api/journeys/recalculate",
        }
        path = request.url.path
        is_allowed = (
            (request.method in {"GET", "HEAD"} and (path in allowed_demo_gets or path.startswith(allowed_demo_get_prefixes)))
            or (request.method == "POST" and path in allowed_demo_posts)
        )
        if not is_allowed:
            resp = JSONResponse(
                status_code=403,
                content={
                    "error": "DEMO_READ_ONLY",
                    "message": "Endpoint is disabled in isolated reviewer demo mode.",
                },
            )
            origin = request.headers.get("origin")
            if origin in allowed_origins:
                resp.headers["Access-Control-Allow-Origin"] = origin
                resp.headers["Access-Control-Allow-Credentials"] = "true"
                resp.headers["Vary"] = "Origin"
            return resp
    return await call_next(request)


@app.middleware("http")
async def add_provenance_response_contract(request: Request, call_next):
    """Add an UNKNOWN-by-default, additive provenance envelope to API responses."""
    response = await call_next(request)
    if request.method == "OPTIONS" or request.url.path in {"/health", "/api/health", "/openapi.json", "/docs", "/redoc"}:
        return response
    if "application/json" not in response.headers.get("content-type", ""):
        return response
    try:
        body_chunks = [chunk async for chunk in response.body_iterator]
        body_bytes = b"".join(chunk.encode("utf-8") if isinstance(chunk, str) else bytes(chunk) for chunk in body_chunks)
        parsed = json.loads(body_bytes)
        if not isinstance(parsed, dict):
            return JSONResponse(status_code=response.status_code, content=parsed)
        provenance = parsed.get("provenance")
        provenance = provenance if isinstance(provenance, dict) else {}
        original_data = parsed.get("data") if "data" in parsed else dict(parsed)
        parsed.setdefault("data", original_data)
        parsed.setdefault("availability", provenance.get("freshness", "UNKNOWN"))
        parsed.setdefault("source_metadata", provenance or None)
        parsed.setdefault("recorded_at", provenance.get("recorded_at"))
        parsed.setdefault("received_at", provenance.get("received_at"))
        parsed.setdefault("verification_status", provenance.get("verification_status", "UNKNOWN"))
        parsed.setdefault("freshness_status", provenance.get("freshness", "UNKNOWN"))
        parsed.setdefault("data_quality_status", provenance.get("data_quality_status", "UNKNOWN"))
        return JSONResponse(status_code=response.status_code, content=parsed,
                            headers={k: v for k, v in response.headers.items() if k.lower() != "content-length"})
    except (ValueError, TypeError, json.JSONDecodeError):
        return response


@app.get("/api/providers")
def list_providers() -> dict:
    """Return safe provider status; secrets and credential environment names are omitted."""
    providers = provider_registry.list_public()
    has_authorized = any(p["authorization_status"] == "AUTHORIZED" for p in providers)
    return {"availability": "UNKNOWN" if has_authorized else "UNAVAILABLE", "data": providers}


@app.put("/api/admin/providers/{provider_id}/state")
def update_provider_state(provider_id: str, state: ProviderState, x_provider_admin_key: str | None = Header(default=None, alias="X-Provider-Admin-Key")) -> dict:
    verify_provider_admin_key(x_provider_admin_key)
    try:
        return {"data": provider_registry.set_state(provider_id, state)}
    except ProviderAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


# ================= SYSTEM HEALTH =================

@app.get("/health")
@app.get("/api/health")
def health_check() -> dict:
    """Reports application mode separately from operational data availability."""
    runtime_environment = get_runtime_environment()
    return {
        "status": "healthy",
        "service": "rathniti-ai-api",
        "mode": runtime_environment,
        "data_availability": (
            Availability.UNAVAILABLE.value if runtime_environment == "production"
            else Availability.UNKNOWN.value
        ),
        "provider_connected": False,
        "version": "1.2.0",
        "persistence": "SQLite",
        "official_routes_supported": [],
    }


@app.get("/api/weather/lucknow", tags=["Public Weather"])
def lucknow_weather() -> dict:
    """Optional non-commercial development weather; values are model output, not observations."""
    try:
        return open_meteo_adapter.get_lucknow()
    except WeatherUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"availability": "UNAVAILABLE", "data": None, "message": str(exc)},
        ) from exc


# ================= SHARED FLEET MANAGEMENT =================

@app.get("/vehicles", response_model=FleetResponse)
@app.get("/api/vehicles", response_model=FleetResponse)
def get_vehicles() -> FleetResponse:
    """Returns all vehicles with source-aware provenance labels."""
    return fleet_service.list_vehicles()


@app.get("/vehicles/{vehicle_id}", response_model=Vehicle)
@app.get("/api/vehicles/{vehicle_id}", response_model=Vehicle)
def get_vehicle(vehicle_id: str) -> Vehicle:
    """Retrieves a single vehicle by ID."""
    v = fleet_service.get_vehicle(vehicle_id)
    if not v:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    return v


@app.put("/vehicles/{vehicle_id}", response_model=Vehicle)
@app.put("/api/vehicles/{vehicle_id}", response_model=Vehicle)
def update_vehicle(vehicle_id: str, updates: VehicleCreateUpdate) -> Vehicle:
    """Updates vehicle route assignment, operational status, coordinates, or capacity."""
    updated = fleet_service.update_vehicle(vehicle_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    return updated


@app.post("/vehicles/reset", response_model=FleetResponse)
@app.post("/api/vehicles/reset", response_model=FleetResponse)
def reset_vehicles() -> FleetResponse:
    """Resets fleet to baseline configuration."""
    return fleet_service.reset_fleet()


# ================= ROUTES, STOPS & TIMETABLES =================

@app.get("/routes", response_model=RouteListResponse)
@app.get("/api/routes", response_model=RouteListResponse)
def get_routes() -> RouteListResponse:
    """Returns Lucknow transit corridors with sequential stops."""
    return demand_service.list_routes()


@app.get("/api/routes/101/timetable", response_model=RouteTimetableResponse)
@app.get("/routes/101/timetable", response_model=RouteTimetableResponse)
def get_route_101_timetable() -> RouteTimetableResponse:
    """Returns official LCTSL Route 101 published timetable departures (Phase 3)."""
    return lctsl_importer.get_route_timetable("LCTSL-101")


@app.post("/api/routes/import")
@app.post("/routes/import")
def import_lctsl_route(spec: dict) -> dict:
    """Reusable pipeline to import official LCTSL route specifications."""
    try:
        return lctsl_importer.import_route(spec)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/demand", response_model=DemandResponse)
@app.get("/api/demand", response_model=DemandResponse)
def get_demand(is_peak: bool = Query(default=True, description="Toggle peak vs off-peak passenger volume")) -> DemandResponse:
    """Returns passenger demand by corridor."""
    return demand_service.get_demand(is_peak=is_peak)


# ================= REAL GPS INGESTION (PHASE 4) =================

@app.post("/api/gps/telemetry", response_model=GPSLocationResponse)
@app.post("/gps/telemetry", response_model=GPSLocationResponse)
async def ingest_gps_telemetry(payload: GPSLocationPayload, request: Request,
    x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    x_provider_signature: str | None = Header(default=None, alias="X-Provider-Signature")) -> GPSLocationResponse:
    """
    Ingests and validates real-time vehicle GPS telemetry.
    Checks boundary constraints, staleness (>120s), rate limits, and authorized mapping.
    """
    provider = None
    server_received_at = datetime.now(timezone.utc)
    try:
        raw_body = await request.body()
        provider = provider_registry.authenticate(
            payload.source_id, credential=x_provider_signature or x_provider_api_key, body=raw_body,
            mtls_peer=bool(request.scope.get("extensions", {}).get("tls", {}).get("client_cert_chain")), data_type="gps",
        )
        with provider_registry.ingestion_guard(provider.provider_id) as active_provider:
            if not payload.record_identifier:
                raise ValueError("Provider record_identifier is required.")
            provider_registry.check_coverage(active_provider, payload.latitude, payload.longitude)
            provider_registry.ensure_new_event(active_provider.provider_id, payload.record_identifier)
            if not check_rate_limit(f"{active_provider.provider_id}:{payload.vehicle_id}", max_requests=120):
                provider_registry.release_event_claim(active_provider.provider_id, payload.record_identifier)
                provider_registry.record_failure(active_provider.provider_id)
                raise HTTPException(status_code=429, detail="Rate limit exceeded for provider telemetry.")
            trusted_payload = payload.model_copy(update={"source_type": "AUTHORIZED_LIVE", "source_name": active_provider.provider_name})
            result = gps_service.ingest_telemetry(trusted_payload, provider_verified=True, provider_name=active_provider.provider_name,
                                                  geographic_coverage=active_provider.geographic_coverage,
                                                  server_received_at=server_received_at)
            if result.status in {"ACCEPTED", "STALE_DATA", "OUT_OF_ORDER_RECORDED"}:
                provider_registry.accept_event(active_provider.provider_id, payload.record_identifier)
            else:
                provider_registry.record_failure(active_provider.provider_id)
            return result
    except DuplicateProviderEventError as e:
        if provider:
            provider_registry.record_failure(provider.provider_id, reason_code="REPLAY_DETECTED", event_id=payload.record_identifier)
        raise HTTPException(status_code=409, detail=str(e)) from e
    except StorageUnavailableError as e:
        if provider and payload.record_identifier:
            provider_registry.release_event_claim(provider.provider_id, payload.record_identifier)
            provider_registry.record_failure(provider.provider_id, reason_code="STORAGE_FAILURE", event_id=payload.record_identifier)
        raise HTTPException(status_code=503, detail="GPS storage unavailable; event was not accepted.") from e
    except ValueError as e:
        if provider:
            provider_registry.record_failure(provider.provider_id)
        raise HTTPException(status_code=422, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ProviderAuthError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from e


@app.get("/api/gps/vehicles/{vehicle_id}/history")
def get_vehicle_location_history(vehicle_id: str, limit: int = Query(default=30, ge=1, le=500)) -> dict:
    """Returns historical location breadcrumbs for telemetry audit."""
    history = gps_service.get_vehicle_history(vehicle_id, limit=limit)
    return {
        "vehicle_id": vehicle_id,
        "count": len(history),
        "history": history,
    }


@app.get("/api/providers/{provider_id}/events")
def get_provider_event_history(provider_id: str, limit: int = Query(default=100, ge=1, le=500)) -> dict:
    provider = provider_registry.get(provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found.")
    return {"provider_id": provider_id, "events": provider_registry.event_history(provider_id, limit)}


# ================= REAL ETA ENGINE & ACCURACY VALIDATION =================

@app.get("/api/eta/{route_id}/{stop_id}", response_model=ETAResponse)
@app.get("/eta/{route_id}/{stop_id}", response_model=ETAResponse)
def get_real_eta(route_id: str, stop_id: str) -> ETAResponse:
    """
    Computes real ETA based on verified GPS position, route geometry, and timetable.
    Falls back gracefully to scheduled departures if live data is stale or unavailable.
    """
    return real_eta_engine.predict_eta(route_id=route_id, stop_id=stop_id)


@app.get("/api/eta/quality-report", response_model=ETAQualityReport)
@app.get("/eta/quality-report", response_model=ETAQualityReport)
def get_eta_quality_report() -> ETAQualityReport:
    """Returns empirical ETA accuracy metrics (MAE, MedAE, coverage, calibration)."""
    return eta_validator.evaluate_quality()


@app.post("/api/eta/observations")
@app.post("/eta/observations")
def record_eta_observation(payload: ETAObservationCreate) -> dict:
    """Records a ground-truth arrival checkpoint to benchmark ETA accuracy."""
    return eta_validator.record_observation(payload)


@app.post("/api/eta/seed-observations")
def seed_eta_sample_observations(count: int = Query(default=35)) -> dict:
    """Seeds empirical arrival observations for testing and quality evaluation."""
    eta_validator.seed_sample_observations(count=count)
    return {"status": "success", "message": f"Seeded {count} arrival observations."}


# ================= REAL PASSENGER DEMAND PROVENANCE (PHASE 6) =================

@app.post("/api/demand/survey")
@app.post("/demand/survey")
def record_passenger_survey(payload: DemandSurveyPayload) -> dict:
    """Records privacy-compliant passenger boarding tallies from manual counts or ETMs."""
    return demand_provenance_service.record_survey(payload)


@app.get("/api/provenance/audit")
def get_data_provenance_audit() -> dict:
    """Audits data provenance across all routes, vehicles, and demand sources."""
    return demand_provenance_service.get_provenance_audit()


# ================= FLEET OPTIMIZATION (PHASE 7) =================

@app.post("/optimize", response_model=OptimizationResult)
@app.post("/api/optimize", response_model=OptimizationResult)
def run_optimization(is_peak: bool = Query(default=True)) -> OptimizationResult:
    """Runs transparent fleet optimization distinguishing measured baseline from projected improvements."""
    return optimizer.optimize(is_peak=is_peak)


@app.post("/optimize/apply")
@app.post("/api/optimize/apply")
def apply_optimization_plan(is_peak: bool = Query(default=True)) -> dict:
    """Applies recommended vehicle assignments to the active fleet database."""
    plan = optimizer.optimize(is_peak=is_peak)
    optimizer.apply_plan(plan)
    return {
        "status": "success",
        "message": "Optimization plan applied successfully to active fleet.",
        "plan": plan,
    }


# ================= CHALO INTEGRATION ADAPTER =================

@app.get("/chalo/status", response_model=ChaloStatus)
@app.get("/api/chalo/status", response_model=ChaloStatus)
def get_chalo_status() -> ChaloStatus:
    """Reports Chalo connector operational mode, auth status, and last sync."""
    return chalo_adapter.get_status()


@app.get("/chalo/health", response_model=ChaloHealthReport)
@app.get("/api/chalo/health", response_model=ChaloHealthReport)
def get_chalo_health() -> ChaloHealthReport:
    """Reports detailed connection health, failure rates, and telemetry latency."""
    return chalo_adapter.official_connector.get_health_report()


@app.post("/chalo/credentials")
@app.post("/api/chalo/credentials")
def configure_chalo_credentials(
    creds: ChaloCredentials,
    _authorized: bool = Depends(verify_admin_key),
) -> dict:
    """
    Configures or updates Chalo partner API credentials securely.
    Protected by X-Admin-Key administrative authorization header when ADMIN_API_KEY is configured.
    Never exposes raw secrets or tokens in API response.
    """
    chalo_adapter.official_connector.set_credentials(creds)
    auth_result = chalo_adapter.official_connector.authenticate()
    return {
        "status": "success",
        "configured": chalo_adapter.official_connector.is_configured(),
        "auth_result": {
            "authenticated": auth_result.get("authenticated", False),
            "status": auth_result.get("status", "STANDBY"),
            "token_type": auth_result.get("token_type", "Bearer"),
            "message": auth_result.get("message", ""),
        },
    }


@app.post("/chalo/telemetry", response_model=GPSLocationResponse)
@app.post("/api/chalo/telemetry", response_model=GPSLocationResponse)
async def ingest_chalo_telemetry(
    packet: ChaloTelemetryPacket,
    request: Request,
    x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    x_provider_signature: str | None = Header(default=None, alias="X-Provider-Signature"),
) -> GPSLocationResponse:
    """
    Ingests a normalized Chalo AVL telemetry packet, mapping vehicle and route identifiers.
    Validates HMAC-SHA256 signature when CHALO_WEBHOOK_SECRET is active.
    Enforces per-vehicle rate limits to protect backend against telemetry floods.
    """
    # Authenticate against the configured provider identity, not the claimed source ID alone.
    server_received_at = datetime.now(timezone.utc)
    raw_body = await request.body()
    provider = None
    try:
        provider = provider_registry.authenticate(
            packet.source_id, credential=x_provider_signature or x_provider_api_key, body=raw_body,
            mtls_peer=bool(request.scope.get("extensions", {}).get("tls", {}).get("client_cert_chain")), data_type="gps",
        )
    except ProviderAuthError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from e

    try:
        with provider_registry.ingestion_guard(provider.provider_id) as active_provider:
            if not packet.record_identifier:
                raise ValueError("Provider record_identifier is required.")
            provider_registry.check_coverage(active_provider, packet.latitude, packet.longitude)
            provider_registry.ensure_new_event(active_provider.provider_id, packet.record_identifier)
            if not check_rate_limit(f"{active_provider.provider_id}:{packet.vehicle_id}", max_requests=120):
                provider_registry.release_event_claim(active_provider.provider_id, packet.record_identifier)
                provider_registry.record_failure(active_provider.provider_id)
                raise HTTPException(status_code=429, detail="Rate limit exceeded for provider telemetry.")
            result = chalo_adapter.official_connector.ingest_packet(packet.model_dump(), provider_verified=True,
                provider_name=active_provider.provider_name, geographic_coverage=active_provider.geographic_coverage,
                server_received_at=server_received_at)
            if result.status in {"ACCEPTED", "STALE_DATA", "OUT_OF_ORDER_RECORDED"}:
                provider_registry.accept_event(active_provider.provider_id, packet.record_identifier)
            else:
                provider_registry.record_failure(active_provider.provider_id)
            return result
    except ValueError as e:
        if provider:
            provider_registry.record_failure(provider.provider_id)
        raise HTTPException(status_code=422, detail=str(e))
    except DuplicateProviderEventError as e:
        provider_registry.record_failure(provider.provider_id, reason_code="REPLAY_DETECTED", event_id=packet.record_identifier)
        raise HTTPException(status_code=409, detail=str(e)) from e
    except StorageUnavailableError as e:
        provider_registry.release_event_claim(provider.provider_id, packet.record_identifier)
        provider_registry.record_failure(provider.provider_id, reason_code="STORAGE_FAILURE", event_id=packet.record_identifier)
        raise HTTPException(status_code=503, detail="GPS storage unavailable; event was not accepted.") from e
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ProviderAuthError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from e
    except Exception as e:
        provider_registry.record_failure(provider.provider_id)
        raise HTTPException(status_code=500, detail="Provider ingestion failed; sensitive error details are withheld.") from e


@app.get("/api/chalo/mappings")
def list_chalo_vehicle_mappings() -> dict:
    """Returns external Chalo to internal Rathniti fleet asset mappings with data classification."""
    session = SessionLocal()
    try:
        rows = session.query(ChaloVehicleMappingDB).all()
        return {
            "total": len(rows),
            "mappings": [
                {
                    "external_vehicle_id": r.external_vehicle_id,
                    "internal_vehicle_id": r.internal_vehicle_id,
                    "registration_number": r.registration_number,
                    "assigned_route_id": r.assigned_route_id,
                    "depot_name": r.depot_name,
                    "status": r.status,
                    "data_classification": getattr(r, "data_classification", "DEMONSTRATION_DATA"),
                }
                for r in rows
            ],
        }
    finally:
        session.close()


@app.post("/chalo/provider")
@app.post("/api/chalo/provider")
def set_chalo_provider(provider: Literal["MOCK", "OFFICIAL_API"]) -> ChaloStatus:
    """Switches active Chalo connector provider between MOCK and OFFICIAL_API placeholder."""
    chalo_adapter.set_provider(provider)
    return chalo_adapter.get_status()


@app.post("/chalo/sync", response_model=FleetResponse)
@app.post("/api/chalo/sync", response_model=FleetResponse)
def sync_chalo_feed() -> FleetResponse:
    """Syncs telemetry from Chalo adapter into the active vehicle fleet."""
    try:
        vehicles = chalo_adapter.sync_vehicles()
        for v in vehicles:
            fleet_service.update_telemetry(
                vehicle_id=v.vehicle_id,
                lat=v.latitude,
                lon=v.longitude,
                speed=v.speed_kmph,
                status=v.status,
            )
        return fleet_service.list_vehicles()
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


# ================= SIMULATION TICK =================

@app.post("/simulation/tick", response_model=FleetResponse)
@app.post("/api/simulation/tick", response_model=FleetResponse)
def step_simulation() -> FleetResponse:
    """Advances simulated bus positions along route waypoints."""
    return simulation_service.tick()


# ================= PASSENGER EXPERIENCE ENDPOINTS =================

@app.get("/api/passenger/routes", response_model=RouteListResponse)
@app.get("/passenger/routes", response_model=RouteListResponse)
def passenger_routes() -> RouteListResponse:
    """Returns passenger-accessible transit corridors and stop sequences."""
    return demand_service.list_routes()


@app.get("/api/passenger/stops")
@app.get("/passenger/stops")
def passenger_stops():
    """Returns flat list of all Lucknow transit stops with coordinates."""
    routes_data = demand_service.list_routes()
    all_stops = []
    seen = set()
    for r in routes_data.routes:
        for s in r.stops:
            if s.stop_id not in seen:
                seen.add(s.stop_id)
                all_stops.append(s)
    return {
        "total": len(all_stops),
        "stops": all_stops,
        "data_source": "SIMULATED",
    }


@app.get("/api/passenger/nearby", response_model=NearbyResponse)
@app.get("/passenger/nearby", response_model=NearbyResponse)
def passenger_nearby(
    lat: float = Query(default=26.8467, description="User GPS Latitude"),
    lon: float = Query(default=80.9462, description="User GPS Longitude"),
) -> NearbyResponse:
    """Returns stops and approaching buses closest to given GPS coordinates."""
    return passenger_service.get_nearby(user_lat=lat, user_lon=lon)


@app.get("/api/passenger/journey-plan", response_model=JourneyPlanResponse)
@app.get("/passenger/journey-plan", response_model=JourneyPlanResponse)
def passenger_journey_plan(
    origin: str = Query(default="Charbagh Station", description="Origin stop name or landmark"),
    destination: str = Query(default="Munshi Pulia", description="Destination stop name or landmark"),
) -> JourneyPlanResponse:
    """Calculates ranked transit journeys with transfers and durations."""
    return passenger_service.plan_journey(origin=origin, destination=destination)


@app.get("/api/passenger/bus/{vehicle_id}", response_model=BusDetailResponse)
@app.get("/passenger/bus/{vehicle_id}", response_model=BusDetailResponse)
def passenger_bus_detail(vehicle_id: str) -> BusDetailResponse:
    """Returns deep live telemetry, occupancy, next stop ETAs, and crowding alternatives."""
    detail = passenger_service.get_bus_details(vehicle_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found in fleet.")
    return detail


@app.get("/api/passenger/occupancy", response_model=OccupancyResponse)
@app.get("/passenger/occupancy", response_model=OccupancyResponse)
def passenger_occupancy() -> OccupancyResponse:
    """Returns crowd levels and seating availability for all simulated buses."""
    return passenger_service.get_occupancy_overview()


@app.get("/api/passenger/alerts", response_model=AlertsResponse)
@app.get("/passenger/alerts", response_model=AlertsResponse)
def passenger_alerts() -> AlertsResponse:
    """Returns simulated commuter service announcements and corridor advisories."""
    return passenger_service.get_service_alerts()


# ================= MULTIMODAL NETWORK & SUSTAINABILITY ENDPOINTS =================

@app.get("/network/multimodal")
@app.get("/api/network/multimodal")
def get_multimodal_network():
    """Exposes Bus + Metro routes, stations, and walking graph status with strict provenance."""
    net = load_transit_network()
    if not net.is_available:
        return {
            "availability": "UNAVAILABLE",
            "provenance": "UNAVAILABLE",
            "walking_graph_imported": net.walking_graph_imported,
            "missing_dependencies": net.missing_dependencies,
            "routes": [],
            "stops": [],
        }

    route_stop_map: dict[str, list[dict]] = {}
    for rid, trips in net.route_trips.items():
        if not trips:
            continue
        first_trip = trips[0]
        seq_stops = []
        for sid, _, _, seq in first_trip.stop_times:
            node = net.stops.get(sid)
            if node:
                seq_stops.append({
                    "stop_id": node.stop_id,
                    "name": node.stop_name,
                    "latitude": node.latitude,
                    "longitude": node.longitude,
                    "sequence": seq,
                    "wheelchair_accessible": node.wheelchair_accessible,
                    "provenance": node.provenance,
                })
        route_stop_map[rid] = seq_stops

    routes_out = [
        {
            "route_id": r.route_id,
            "name": r.route_name,
            "mode": r.mode,
            "provenance": r.provenance,
            "stops": route_stop_map.get(r.route_id, []),
        }
        for r in net.routes.values()
    ]
    stops_out = [
        {
            "stop_id": s.stop_id,
            "name": s.stop_name,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "wheelchair_accessible": s.wheelchair_accessible,
            "provenance": s.provenance,
            "modes": sorted({net.routes[rid].mode for rid in net.routes_at_stop.get(s.stop_id, []) if rid in net.routes}),
        }
        for s in net.stops.values()
    ]
    return {
        "availability": "AVAILABLE",
        "provenance": net.provenance,
        "walking_graph_imported": net.walking_graph_imported,
        "missing_dependencies": net.missing_dependencies,
        "routes": routes_out,
        "stops": stops_out,
    }


@app.get("/sustainability/overview")
@app.get("/api/sustainability/overview")
def get_sustainability_overview(is_peak: bool = Query(default=True)):
    """Returns estimated multimodal CO2e, mode split, and private-vehicle trips potentially avoided."""
    return compute_network_sustainability_overview(is_peak=is_peak).model_dump()


# ================= TRAJECTORY & OPPORTUNISTIC MULTIMODAL ROUTING =================

@app.get("/vehicles/{vehicle_id}/predicted-route", response_model=VehicleTrajectoryResponse)
@app.get("/api/vehicles/{vehicle_id}/predicted-route", response_model=VehicleTrajectoryResponse)
def get_vehicle_predicted_route(vehicle_id: str) -> VehicleTrajectoryResponse:
    """Predicts upcoming stop sequence and arrival ETAs for a vehicle."""
    result = trajectory_predictor.predict_vehicle_route(vehicle_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found or unavailable.")
    return result


@app.post("/journeys/recommend", response_model=RecommendJourneyResponse)
@app.post("/api/journeys/recommend", response_model=RecommendJourneyResponse)
def recommend_multimodal_journeys(payload: RecommendJourneyRequest) -> RecommendJourneyResponse:
    """Computes multimodal RAPTOR & opportunistic alternative journeys."""
    return opportunistic_engine.recommend(payload)


@app.post("/journeys/recalculate", response_model=RecalculateJourneyResponse)
@app.post("/api/journeys/recalculate", response_model=RecalculateJourneyResponse)
def recalculate_multimodal_journey(payload: RecalculateJourneyRequest) -> RecalculateJourneyResponse:
    """Dynamically recalculates an active journey under updated availability/preferences."""
    res = opportunistic_engine.recalculate(payload)
    if not res:
        raise HTTPException(status_code=404, detail=f"Journey session {payload.journey_id} not found.")
    return res


@app.get("/journeys/{journey_id}", response_model=RecommendJourneyResponse)
@app.get("/api/journeys/{journey_id}", response_model=RecommendJourneyResponse)
def get_multimodal_journey(journey_id: str) -> RecommendJourneyResponse:
    """Retrieves a previously computed journey recommendation session."""
    res = opportunistic_engine.get_journey(journey_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Journey session {journey_id} not found.")
    return res


@app.get("/journeys/{journey_id}/alternatives")
@app.get("/api/journeys/{journey_id}/alternatives")
def get_multimodal_journey_alternatives(journey_id: str) -> dict:
    """Lists alternative itineraries for a computed journey session."""
    res = opportunistic_engine.get_journey(journey_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Journey session {journey_id} not found.")
    return {
        "journey_id": journey_id,
        "provenance": res.provenance,
        "availability": res.availability,
        "alternatives": [a.model_dump() for a in res.alternatives],
    }


# =============================================================================
# M3 — PEDESTRIAN WALKING NETWORK APIS
# Data source: OpenStreetMap (ODbL 1.0)
# All walking data is tagged OSM_DERIVED and labelled accordingly.
# No real-time GPS used in this module; network distance only.
# =============================================================================

from backend.walking.models import (
    WalkingRouteRequest,
    WalkingRouteResult,
    RoadRouteRequest,
    RoadRouteResponse,
    WalkingDataStatusResponse,
    WalkingDatasetSchema,
    WalkingDatasetDB as _WalkingDatasetDB,
)
from backend.walking.graph import walking_registry
from backend.walking.constants import OSM_LICENSE


@app.get("/api/walking/data-status", response_model=WalkingDataStatusResponse,
         tags=["Walking Network"])
def walking_data_status():
    """
    Returns the registry of imported walking graph datasets and the active graph stats.

    Walking data is sourced from OpenStreetMap (ODbL 1.0).
    No live GPS is used; this is a static pedestrian routing graph.
    """
    db = SessionLocal()
    try:
        datasets = (
            db.query(_WalkingDatasetDB)
            .order_by(_WalkingDatasetDB.imported_at.desc())
            .all()
        )
        active = walking_registry.get_active()
        return WalkingDataStatusResponse(
            datasets=[WalkingDatasetSchema.model_validate(d) for d in datasets],
            total_nodes=active._total_nodes if active else 0,
            total_edges=active._total_edges if active else 0,
            active_dataset_id=walking_registry._active_dataset_id,
            production_eligible=(
                len(datasets) > 0
                and not all(d.source_type == "SIMULATED" for d in datasets)
            ),
        )
    finally:
        db.close()


@app.get("/api/walking/nearest-node", tags=["Walking Network"])
def walking_nearest_node(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude of query point"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude of query point"),
    max_snap_m: float = Query(default=500.0, gt=0.0, description="Maximum snap distance in metres"),
):
    """
    Finds the nearest pedestrian graph node to a given coordinate.

    Returns snapped=False if the nearest node exceeds max_snap_m.
    Data source: OpenStreetMap (ODbL 1.0).
    """
    graph = walking_registry.get_active()
    if not graph:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "DATA_UNAVAILABLE",
                "message": "No walking dataset is loaded. Import an OSM file via /api/walking/import.",
            },
        )
    result = graph.find_nearest_node(lat, lon, max_snap_m)
    return result.model_dump()


@app.post("/api/walking/route", response_model=WalkingRouteResult,
          tags=["Walking Network"])
def walking_route(req: WalkingRouteRequest):
    """
    Calculates the shortest pedestrian path between two coordinates using A*.

    Returns actual network distance — NOT straight-line crow-fly distance.
    Returns found=False with an error message when no path exists (disconnected graph)
    or when coordinates cannot be snapped to the network.

    Data source: OpenStreetMap (ODbL 1.0).
    Attribution: © OpenStreetMap contributors, ODbL 1.0
    """
    if req.dataset_id:
        graph = walking_registry.get_or_load(req.dataset_id, req.walking_speed_mps)
    else:
        graph = walking_registry.get_active()

    if not graph:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "DATA_UNAVAILABLE",
                "message": "No walking dataset is loaded. Import an OSM file via /api/walking/import.",
            },
        )

    result = graph.route(
        req.origin_lat,
        req.origin_lon,
        req.destination_lat,
        req.destination_lon,
        walking_speed_mps=req.walking_speed_mps,
        max_snap_distance_m=req.max_snap_distance_m,
    )
    result.attribution = OSM_LICENSE
    return result


@app.post("/api/walking/import", tags=["Walking Network — Admin"])
def walking_import(
    file_path: str = Query(..., description="Absolute path to an OSM PBF or OSM XML file"),
    dataset_id: Optional[str] = Query(default=None, description="Optional explicit dataset ID"),
    source_name: str = Query(default="OpenStreetMap Extract"),
    source_url: Optional[str] = Query(default=None),
    download_date: Optional[str] = Query(default=None),
    network_mode: str = Query(default="walking", pattern="^(walking|road)$"),
    admin_key: str = Header(alias="X-Admin-Key"),
):
    """
    Admin-only: imports an OSM PBF or OSM XML file and builds the walking graph.

    After a successful import the new dataset is set as the active routing graph.
    Data is tagged OSM_DERIVED with full ODbL 1.0 attribution.

    Requires X-Admin-Key header.
    """
    verify_admin_key(admin_key)

    from backend.walking.importer import OSMWalkingImporter

    importer = OSMWalkingImporter()
    result = importer.import_file(
        file_path,
        dataset_id=dataset_id,
        source_name=source_name,
        source_url=source_url,
        download_date=download_date,
        network_mode=network_mode,
        validate_lucknow_bounds=False,
    )

    if result.get("success") and network_mode == "walking":
        walking_registry.reload(result["dataset_id"])
    elif result.get("success") and network_mode == "road":
        _road_graphs.pop(result["dataset_id"], None)

    return result


_road_graphs = {}


def _get_road_graph(dataset_id: str):
    """Load a road graph explicitly; road datasets are never selected as walking graphs."""
    if not dataset_id.startswith("OSM-LKO-ROAD-"):
        raise HTTPException(status_code=404, detail="Road dataset not found.")
    from backend.walking.graph import WalkingGraph
    from backend.walking.models import WalkingDatasetDB

    if dataset_id not in _road_graphs:
        db = SessionLocal()
        try:
            dataset = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.dataset_id == dataset_id,
                WalkingDatasetDB.source_type == "OSM_DERIVED",
            ).first()
        finally:
            db.close()
        if not dataset or '"network_mode": "road"' not in (dataset.notes or ""):
            raise HTTPException(status_code=404, detail="Road dataset not found.")
        graph = WalkingGraph(dataset_id)
        graph.load()
        _road_graphs[dataset_id] = graph
    return _road_graphs[dataset_id]


@app.get("/api/road/data-status", tags=["OSM Road Network"])
def road_data_status():
    from backend.walking.models import WalkingDatasetDB
    db = SessionLocal()
    try:
        datasets = db.query(WalkingDatasetDB).filter(
            WalkingDatasetDB.dataset_id.like("OSM-LKO-ROAD-%")
        ).order_by(WalkingDatasetDB.imported_at.desc()).all()
        return {
            "availability": "UNKNOWN" if datasets else "UNAVAILABLE",
            "freshness": "UNKNOWN",
            "message": "This is a dated static OSM network snapshot, not live traffic.",
            "data": [WalkingDatasetSchema.model_validate(item).model_dump() for item in datasets],
            "attribution": "© OpenStreetMap contributors, ODbL 1.0",
        }
    finally:
        db.close()


@app.get("/api/road/nearest-node", tags=["OSM Road Network"])
def road_nearest_node(
    dataset_id: str = Query(...),
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    max_snap_m: float = Query(default=500.0, gt=0.0),
):
    nearest = _get_road_graph(dataset_id).find_nearest_node(lat, lon, max_snap_m)
    return {
        **nearest.model_dump(),
        "source_type": "OSM_DERIVED",
        "attribution": "© OpenStreetMap contributors, ODbL 1.0",
    }


@app.post("/api/road/route", response_model=RoadRouteResponse, tags=["OSM Road Network"])
def road_route(req: RoadRouteRequest):
    graph = _get_road_graph(req.dataset_id)
    route = graph.route(
        req.origin_lat,
        req.origin_lon,
        req.destination_lat,
        req.destination_lon,
        max_snap_distance_m=req.max_snap_distance_m,
    )
    from backend.walking.models import WalkingDatasetDB
    db = SessionLocal()
    try:
        dataset = db.query(WalkingDatasetDB).filter(
            WalkingDatasetDB.dataset_id == req.dataset_id
        ).first()
        if dataset is None:
            raise HTTPException(status_code=404, detail="Road dataset not found.")
        try:
            import json as _json
            metadata = _json.loads(dataset.notes or "{}")
        except ValueError:
            metadata = {}
        return RoadRouteResponse(
            found=route.found,
            origin_lat=route.origin_lat,
            origin_lon=route.origin_lon,
            destination_lat=route.destination_lat,
            destination_lon=route.destination_lon,
            total_distance_m=route.total_distance_m if route.found else None,
            legs=[leg.model_dump(exclude={"duration_secs"}) for leg in route.legs],
            snap_origin_distance_m=route.snap_origin_distance_m,
            snap_destination_distance_m=route.snap_destination_distance_m,
            dataset_id=route.dataset_id,
            source_type=route.source_type,
            attribution=OSM_LICENSE,
            source_url=metadata.get("source_url", "https://openstreetmap.org/"),
            dataset_timestamp=dataset.osm_timestamp,
            error=route.error,
        )
    finally:
        db.close()
