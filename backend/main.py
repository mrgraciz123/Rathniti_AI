"""
Rathniti AI — Unified Urban Mobility Platform API
Supports both Transport Operator Dashboard and Passenger Experience.
Phase 2 to 7: Real Data Architecture, LCTSL Route 101, Real GPS Ingestion, and ETA Engine.
"""

import os
from typing import Literal
from fastapi import FastAPI, HTTPException, Query, Header, Depends, Request
from fastapi.middleware.cors import CORSMiddleware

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
from backend.gps_service import gps_service
from backend.eta_engine import real_eta_engine
from backend.demand_provenance import demand_provenance_service
from backend.eta_validator import eta_validator
from backend.database import SessionLocal, ChaloVehicleMappingDB
from backend.security import (
    verify_admin_key,
    verify_webhook_signature,
    check_rate_limit,
    mask_secret,
)

# Initialize FastAPI application
app = FastAPI(
    title="Rathniti AI — Unified Urban Mobility Platform API",
    description="Real-world urban mobility intelligence platform for Lucknow, India (LCTSL Integration)",
    version="1.2.0",
)

# CORS configuration: configurable via CORS_ORIGINS, defaulting to local frontend ports
cors_env = os.getenv("CORS_ORIGINS")
allowed_origins = [o.strip() for o in cors_env.split(",") if o.strip()] if cors_env else [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["*"],
)


# ================= SYSTEM HEALTH =================

@app.get("/health")
@app.get("/api/health")
def health_check() -> dict:
    """Health check endpoint reporting persistence and simulated data mode."""
    return {
        "status": "healthy",
        "service": "rathniti-ai-api",
        "mode": "SIMULATED",
        "version": "1.2.0",
        "persistence": "SQLite",
        "official_routes_supported": ["LCTSL-101"],
    }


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
def ingest_gps_telemetry(payload: GPSLocationPayload) -> GPSLocationResponse:
    """
    Ingests and validates real-time vehicle GPS telemetry.
    Checks boundary constraints, staleness (>120s), rate limits, and authorized mapping.
    """
    if not check_rate_limit(payload.vehicle_id, max_requests=120):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded for vehicle '{payload.vehicle_id}' telemetry (max 120/min).",
        )

    try:
        return gps_service.ingest_telemetry(payload)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@app.get("/api/gps/vehicles/{vehicle_id}/history")
def get_vehicle_location_history(vehicle_id: str, limit: int = Query(default=30)) -> dict:
    """Returns historical location breadcrumbs for telemetry audit."""
    history = gps_service.get_vehicle_history(vehicle_id, limit=limit)
    return {
        "vehicle_id": vehicle_id,
        "count": len(history),
        "history": history,
    }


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
    x_chalo_signature: str | None = Header(default=None, alias="X-Chalo-Signature"),
) -> GPSLocationResponse:
    """
    Ingests a normalized Chalo AVL telemetry packet, mapping vehicle and route identifiers.
    Validates HMAC-SHA256 signature when CHALO_WEBHOOK_SECRET is active.
    Enforces per-vehicle rate limits to protect backend against telemetry floods.
    """
    # 1. HMAC-SHA256 Webhook Signature Validation (if secret configured)
    raw_body = await request.body()
    verify_webhook_signature(raw_body, x_chalo_signature)

    # 2. Rate Limiting Check
    if not check_rate_limit(packet.vehicle_id, max_requests=120):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded for Chalo telemetry packet stream (max 120/min).",
        )

    try:
        return chalo_adapter.official_connector.ingest_packet(packet.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
    """Returns live commuter service announcements and corridor advisories."""
    return passenger_service.get_service_alerts()
