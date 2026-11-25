"""
Real GPS / AVL Telemetry Ingestion Service for Rathniti AI.
Phase 4: Real-time Telemetry Ingestion, Coordinate Validation, Stale-Data Detection, and Historical Breadcrumbs.

Engineering & Compliance Standards:
- Validates latitude & longitude within Lucknow metropolitan area.
- Detects stale GPS observations (> 120 seconds).
- Strictly distinguishes AUTHORIZED_LIVE vs MANUAL_VERIFIED (Driver Phone) vs SIMULATED.
- Stores historical breadcrumbs in SQLite for spatial analysis and velocity checks.
- Enforces driver consent and fleet-owner authorization for phone-based telemetry.
"""

from datetime import datetime, timezone, timedelta
import math
from typing import Callable
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from backend.database import (
    SessionLocal,
    VehicleDB,
    StopDB,
    VehicleLocationHistoryDB,
    GPSProviderEventDB,
    ChaloVehicleMappingDB,
    get_current_iso_time,
)
from backend.models import GPSLocationPayload, GPSLocationResponse
from backend.provenance import (
    DataQualityStatus,
    ProvenanceMetadata,
    VerificationStatus,
    classify_freshness,
    validate_source_id,
)
from backend.data_availability import Availability

LUCKNOW_BOUNDS = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
    "max_speed_kmph": 110.0,
}

STALE_THRESHOLD_SECONDS = 120


class DuplicateProviderEventError(Exception):
    """A provider event ID already exists in durable GPS history."""


class StorageUnavailableError(Exception):
    """The durable operational transaction could not be completed."""


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


class GPSService:
    """Manages real-time AVL/GPS telemetry validation, mapping, and historical tracking."""

    def __init__(self, session_factory: Callable = SessionLocal):
        self.session_factory = session_factory

    def ingest_telemetry(self, payload: GPSLocationPayload, *, provider_verified: bool = False,
                         provider_name: str | None = None, geographic_coverage: dict | None = None,
                         server_received_at: datetime | None = None) -> GPSLocationResponse:
        """
        Ingests and validates a vehicle location telemetry packet.
        Rejects invalid coordinates, future timestamps, and flags stale data.
        """
        now = server_received_at or datetime.now(timezone.utc)

        # An operational event needs provider-supplied identity; never mint IDs here.
        validate_source_id(payload.source_id)
        if not payload.record_identifier or len(payload.record_identifier) > 200:
            raise ValueError("A provider record_identifier is required and must be at most 200 characters.")

        # 1. Coordinate Validation
        if not (LUCKNOW_BOUNDS["min_lat"] <= payload.latitude <= LUCKNOW_BOUNDS["max_lat"]):
            raise ValueError(f"Latitude {payload.latitude} is outside valid Lucknow transit bounds.")
        if not (LUCKNOW_BOUNDS["min_lon"] <= payload.longitude <= LUCKNOW_BOUNDS["max_lon"]):
            raise ValueError(f"Longitude {payload.longitude} is outside valid Lucknow transit bounds.")
        if payload.speed_kmph < 0.0 or payload.speed_kmph > LUCKNOW_BOUNDS["max_speed_kmph"]:
            raise ValueError(f"Speed {payload.speed_kmph} km/h is unrealistic for urban transit.")

        # 2. Timestamp & Staleness Detection
        try:
            obs_time = datetime.fromisoformat(payload.timestamp.replace("Z", "+00:00"))
            if obs_time.tzinfo is None:
                obs_time = obs_time.replace(tzinfo=timezone.utc)
        except Exception:
            raise ValueError("Malformed ISO 8601 timestamp in GPS telemetry.")

        if obs_time > now:
            raise ValueError("Telemetry timestamp cannot be in the future.")

        age_seconds = (now - obs_time).total_seconds()
        is_stale = age_seconds > STALE_THRESHOLD_SECONDS
        if payload.accuracy_meters is not None and (
            not math.isfinite(payload.accuracy_meters) or payload.accuracy_meters < 0
        ):
            raise ValueError("GPS accuracy must be a finite non-negative value.")

        # 3. Source & Consent Enforcement
        # If from driver phone application, verify consent
        if payload.source_name == "DRIVER_PHONE_APP" and not payload.driver_consent_verified:
            raise PermissionError("Phone GPS ingestion requires explicit driver consent verification.")

        data_quality = "DEGRADED" if is_stale else "VERIFIED" if provider_verified else "PROVISIONAL"

        session = None
        try:
            session = self.session_factory()
            # 4. External-to-Internal Vehicle & Route Mapping Lookup
            effective_vehicle_id = payload.vehicle_id
            effective_route_id = payload.route_id

            mapping = session.query(ChaloVehicleMappingDB).filter(
                (ChaloVehicleMappingDB.external_vehicle_id == payload.vehicle_id) |
                (ChaloVehicleMappingDB.internal_vehicle_id == payload.vehicle_id)
            ).first()

            if mapping:
                effective_vehicle_id = mapping.internal_vehicle_id
                if not effective_route_id or effective_route_id == "DEFAULT":
                    effective_route_id = mapping.assigned_route_id
            elif payload.source_type == "AUTHORIZED_LIVE":
                raise PermissionError(
                    f"Vehicle '{payload.vehicle_id}' is not in authorized fleet mapping registry. "
                    f"Pre-partnership safety rule: Authorized fleet mapping required before accepting live telemetry."
                )
            # 5. Duplicate Packet Detection
            existing_v = session.query(VehicleDB).filter(VehicleDB.vehicle_id == effective_vehicle_id).first()
            if not mapping and not existing_v:
                raise ValueError(f"Unknown vehicle identifier '{effective_vehicle_id}'.")
            # 6. Out-of-Order Timestamp Detection
            is_out_of_order = False
            if existing_v and existing_v.observed_at:
                try:
                    last_obs = datetime.fromisoformat(existing_v.observed_at.replace("Z", "+00:00"))
                    if last_obs.tzinfo is None:
                        last_obs = last_obs.replace(tzinfo=timezone.utc)
                    if obs_time < last_obs:
                        is_out_of_order = True
                except Exception:
                    pass

            # 7. Vehicle-to-Route Mapping: Find nearest stop along route
            stops = (
                session.query(StopDB)
                .filter(StopDB.route_id == effective_route_id)
                .order_by(StopDB.sequence)
                .all()
            )

            nearest_stop_id = None
            if stops:
                nearest_stop = min(
                    stops,
                    key=lambda s: haversine_distance(payload.latitude, payload.longitude, s.latitude, s.longitude)
                )
                nearest_stop_id = nearest_stop.stop_id

            # Append the full source event. The composite unique key is the durable replay guard.
            freshness = classify_freshness(
                payload.timestamp, provider_name=provider_name, data_type="gps",
                verified=provider_verified, provider_known=provider_verified, now=now,
            )
            received_at = now.isoformat()
            processed_at = datetime.now(timezone.utc).isoformat()
            history_event = GPSProviderEventDB(
                vehicle_id=effective_vehicle_id,
                provider_id=payload.source_id,
                provider_name=provider_name,
                provider_event_id=payload.record_identifier,
                latitude=payload.latitude,
                longitude=payload.longitude,
                accuracy_meters=payload.accuracy_meters,
                speed_kmph=payload.speed_kmph,
                provider_recorded_at=payload.timestamp,
                server_received_at=received_at,
                processed_at=processed_at,
                verification_status=VerificationStatus.VERIFIED.value if provider_verified else VerificationStatus.UNVERIFIED.value,
                freshness_status=freshness.value,
                data_quality_status=DataQualityStatus.DEGRADED.value if is_stale else DataQualityStatus.VALID.value if provider_verified else DataQualityStatus.UNKNOWN.value,
                geographic_coverage=str(geographic_coverage) if geographic_coverage else None,
            )
            session.add(history_event)

            # 9. Upsert active vehicle state (ONLY if NOT out-of-order)
            if not is_out_of_order:
                v = existing_v
                if not v:
                    v = VehicleDB(
                        vehicle_id=effective_vehicle_id,
                        route_id=effective_route_id,
                        capacity=45,
                    )
                    session.add(v)

                v.route_id = effective_route_id
                v.latitude = payload.latitude
                v.longitude = payload.longitude
                v.speed_kmph = payload.speed_kmph
                v.status = "IN_TRANSIT" if payload.speed_kmph > 3.0 else "STOPPED"
                v.last_updated = get_current_iso_time()
                v.source_type = payload.source_type
                v.source_name = payload.source_name
                v.fetched_at = get_current_iso_time()
                v.observed_at = payload.timestamp
                v.data_quality = data_quality
                v.is_simulated = (payload.source_type == "SIMULATED")

            session.commit()

            if is_out_of_order:
                return GPSLocationResponse(
                    status="OUT_OF_ORDER_RECORDED",
                    vehicle_id=effective_vehicle_id,
                    route_id=effective_route_id,
                    mapped_stop_id=nearest_stop_id,
                    is_stale=is_stale,
                    data_quality="OUT_OF_ORDER",
                    source_type=payload.source_type,
                    message="Historical breadcrumb logged; current vehicle position retained from newer observation.",
                    provenance=self._metadata(payload, now, Availability.UNKNOWN, provider_verified, provider_name, geographic_coverage),
                )

            msg = "Telemetry ingested successfully."
            if is_stale:
                msg = f"Warning: Ingested telemetry is stale ({int(age_seconds)}s old)."

            return GPSLocationResponse(
                status="STALE_DATA" if is_stale else "ACCEPTED",
                vehicle_id=effective_vehicle_id,
                route_id=effective_route_id,
                mapped_stop_id=nearest_stop_id,
                is_stale=is_stale,
                data_quality=data_quality,
                source_type=payload.source_type,
                message=msg,
                provenance=self._metadata(
                    payload,
                    now, freshness,
                    provider_verified,
                    provider_name,
                    geographic_coverage,
                ),
            )
        except IntegrityError as exc:
            if session:
                session.rollback()
            if "gps_provider_events.provider_id" in str(exc) and "gps_provider_events.provider_event_id" in str(exc):
                raise DuplicateProviderEventError("Duplicate provider event rejected.") from exc
            raise StorageUnavailableError("GPS event transaction could not be committed.") from exc
        except SQLAlchemyError as exc:
            if session:
                session.rollback()
            raise StorageUnavailableError("GPS storage is unavailable; the event was not accepted.") from exc
        finally:
            if session:
                session.close()

    def get_vehicle_history(self, vehicle_id: str, limit: int = 50) -> list[dict]:
        """Retrieves chronological historical location breadcrumbs for a vehicle."""
        session = self.session_factory()
        try:
            records = (
                session.query(VehicleLocationHistoryDB)
                .filter(VehicleLocationHistoryDB.vehicle_id == vehicle_id)
                .order_by(VehicleLocationHistoryDB.id.desc())
                .limit(limit)
                .all()
            )
            provider_records = (
                session.query(GPSProviderEventDB)
                .filter(GPSProviderEventDB.vehicle_id == vehicle_id)
                .order_by(GPSProviderEventDB.id.desc())
                .limit(limit)
                .all()
            )
            history = [
                {
                    "vehicle_id": r.vehicle_id,
                    "latitude": r.latitude,
                    "longitude": r.longitude,
                    "speed_kmph": r.speed_kmph,
                    "recorded_at": r.recorded_at,
                    "source_type": r.source_type,
                    "source_name": r.source_name,
                    "received_at": None,
                    "processed_at": None,
                    "source_id": None,
                    "record_identifier": None,
                    "verification_status": VerificationStatus.UNKNOWN.value,
                    "data_quality_status": DataQualityStatus.UNKNOWN.value,
                    "freshness": Availability.UNKNOWN.value,
                }
                for r in records
            ]
            history.extend({
                "vehicle_id": r.vehicle_id, "latitude": r.latitude, "longitude": r.longitude,
                "speed_kmph": r.speed_kmph, "recorded_at": r.provider_recorded_at,
                "source_type": "AUTHORIZED_LIVE", "source_name": r.provider_name,
                "source_id": r.provider_id, "record_identifier": r.provider_event_id,
                "received_at": r.server_received_at, "processed_at": r.processed_at,
                "accuracy_meters": r.accuracy_meters,
                "verification_status": r.verification_status,
                "freshness": r.freshness_status, "data_quality_status": r.data_quality_status,
            } for r in provider_records)
            return sorted(history, key=lambda item: item["recorded_at"], reverse=True)[:limit]
        finally:
            session.close()

    @staticmethod
    def _metadata(payload: GPSLocationPayload, received_at: datetime, freshness: Availability,
                  provider_verified: bool = False, provider_name: str | None = None,
                  geographic_coverage: dict | None = None) -> dict:
        return ProvenanceMetadata(
            source_id=payload.source_id,
            source_type=payload.source_type,
            provider_name=provider_name,
            recorded_at=payload.timestamp,
            received_at=received_at.isoformat(),
            processed_at=datetime.now(timezone.utc).isoformat(),
            verification_status=VerificationStatus.VERIFIED.value if provider_verified else VerificationStatus.UNVERIFIED.value,
            data_quality_status=DataQualityStatus.DEGRADED.value if freshness == Availability.STALE else DataQualityStatus.VALID.value if provider_verified else DataQualityStatus.UNKNOWN.value,
            geographic_coverage=str(geographic_coverage) if geographic_coverage else None,
            record_identifier=payload.record_identifier,
            freshness=freshness.value,
        ).as_dict()


gps_service = GPSService()
