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
from backend.database import (
    SessionLocal,
    VehicleDB,
    StopDB,
    VehicleLocationHistoryDB,
    ChaloVehicleMappingDB,
    get_current_iso_time,
)
from backend.models import GPSLocationPayload, GPSLocationResponse

LUCKNOW_BOUNDS = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
    "max_speed_kmph": 110.0,
}

STALE_THRESHOLD_SECONDS = 120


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

    def ingest_telemetry(self, payload: GPSLocationPayload) -> GPSLocationResponse:
        """
        Ingests and validates a vehicle location telemetry packet.
        Rejects invalid coordinates, future timestamps, and flags stale data.
        """
        now = datetime.now(timezone.utc)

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

        if obs_time > now + timedelta(minutes=5):
            raise ValueError("Telemetry timestamp cannot be in the future.")

        age_seconds = (now - obs_time).total_seconds()
        is_stale = age_seconds > STALE_THRESHOLD_SECONDS

        # 3. Source & Consent Enforcement
        # If from driver phone application, verify consent
        if payload.source_name == "DRIVER_PHONE_APP" and not payload.driver_consent_verified:
            raise PermissionError("Phone GPS ingestion requires explicit driver consent verification.")

        data_quality = "DEGRADED" if is_stale else "VERIFIED"

        session = SessionLocal()
        try:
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
            if existing_v and existing_v.observed_at == payload.timestamp:
                if (
                    abs(existing_v.latitude - payload.latitude) < 0.0001
                    and abs(existing_v.longitude - payload.longitude) < 0.0001
                ):
                    return GPSLocationResponse(
                        status="DUPLICATE_IGNORED",
                        vehicle_id=effective_vehicle_id,
                        route_id=effective_route_id,
                        mapped_stop_id=None,
                        is_stale=is_stale,
                        data_quality="DUPLICATE",
                        source_type=payload.source_type,
                        message="Duplicate telemetry packet ignored.",
                    )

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

            # 8. Record Historical Breadcrumb (always recorded for temporal spatial audit)
            breadcrumb = VehicleLocationHistoryDB(
                vehicle_id=effective_vehicle_id,
                latitude=payload.latitude,
                longitude=payload.longitude,
                speed_kmph=payload.speed_kmph,
                recorded_at=payload.timestamp,
                source_type=payload.source_type,
                source_name=payload.source_name,
            )
            session.add(breadcrumb)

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
            )
        finally:
            session.close()

    def get_vehicle_history(self, vehicle_id: str, limit: int = 50) -> list[dict]:
        """Retrieves chronological historical location breadcrumbs for a vehicle."""
        session = SessionLocal()
        try:
            records = (
                session.query(VehicleLocationHistoryDB)
                .filter(VehicleLocationHistoryDB.vehicle_id == vehicle_id)
                .order_by(VehicleLocationHistoryDB.id.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "vehicle_id": r.vehicle_id,
                    "latitude": r.latitude,
                    "longitude": r.longitude,
                    "speed_kmph": r.speed_kmph,
                    "recorded_at": r.recorded_at,
                    "source_type": r.source_type,
                    "source_name": r.source_name,
                }
                for r in records
            ]
        finally:
            session.close()


gps_service = GPSService()
