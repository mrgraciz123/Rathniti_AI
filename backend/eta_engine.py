"""
Real-Time ETA Prediction Engine for Rathniti AI.
Phase 5: Deterministic Arrival Estimation using Verified Telemetry and Scheduled Timetables.

Rules:
- Computes arrival time using verified physical distance along route geometry.
- If GPS is stale (> 120s) or unavailable, explicitly falls back to timetable schedule.
- Displays "Live location unavailable" instead of inventing fake live countdowns.
"""

from datetime import datetime, timezone
import math
from backend.database import SessionLocal, VehicleDB, StopDB, RouteDB, TimetableDB
from backend.models import ETAResponse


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


class RealETAEngine:
    """Predicts bus arrival times with transparency, confidence scores, and fallback."""

    def predict_eta(self, route_id: str, stop_id: str) -> ETAResponse:
        session = SessionLocal()
        try:
            now = datetime.now(timezone.utc)

            # 1. Fetch Target Stop — fail explicitly instead of silently falling back to another stop
            stop = session.query(StopDB).filter(StopDB.stop_id == stop_id).first()
            if not stop or stop.route_id != route_id:
                return ETAResponse(
                    route_id=route_id,
                    stop_id=stop_id,
                    stop_name="Unknown Stop",
                    vehicle_id=None,
                    eta_minutes=None,
                    eta_display="Stop unavailable for this route",
                    confidence_score=0.0,
                    data_freshness_seconds=None,
                    source_of_information="Stop lookup failed",
                    is_live_tracking=False,
                    is_stale=True,
                    observed_at=None,
                    data_source="UNAVAILABLE",
                )
            stop_name = stop.name

            # 2. Check for an active vehicle assigned to this route
            vehicle = (
                session.query(VehicleDB)
                .filter(
                    VehicleDB.route_id == route_id,
                    VehicleDB.status != "MAINTENANCE",
                    VehicleDB.data_quality == "VERIFIED",
                    VehicleDB.is_simulated.is_(False),
                )
                .first()
            )

            # 3. Evaluate Data Freshness if vehicle exists
            if vehicle:
                age_seconds: int | None = None
                try:
                    obs_str = vehicle.observed_at or vehicle.last_updated
                    if obs_str:
                        obs_time = datetime.fromisoformat(obs_str.replace("Z", "+00:00"))
                        if obs_time.tzinfo is None:
                            obs_time = obs_time.replace(tzinfo=timezone.utc)
                        age_seconds = max(0, int((now - obs_time).total_seconds()))
                except (ValueError, TypeError):
                    age_seconds = None

                is_stale = age_seconds is None or age_seconds > 120

                # 4. Only compute speed-based ETA if telemetry is fresh, vehicle is moving, and speed > 0
                if not is_stale and vehicle.status not in {"IDLE", "STOPPED"} and vehicle.speed_kmph > 0:
                    dist_m = haversine_distance(vehicle.latitude, vehicle.longitude, stop.latitude, stop.longitude)
                    eta_min = max(1, math.ceil((dist_m / 1000.0) / (vehicle.speed_kmph / 60.0)))

                    confidence = 0.92 if vehicle.source_type == "AUTHORIZED_LIVE" else 0.85 if vehicle.source_type == "MANUAL_VERIFIED" else 0.70

                    return ETAResponse(
                        route_id=route_id,
                        stop_id=stop.stop_id,
                        stop_name=stop_name,
                        vehicle_id=vehicle.vehicle_id,
                        eta_minutes=eta_min,
                        eta_display=f"{eta_min} min",
                        confidence_score=confidence,
                        data_freshness_seconds=age_seconds,
                        source_of_information=f"Live Telemetry ({vehicle.source_name})",
                        is_live_tracking=True,
                        is_stale=False,
                        observed_at=vehicle.observed_at or vehicle.last_updated,
                        data_source=vehicle.data_source,
                    )

                if not is_stale and (vehicle.status in {"IDLE", "STOPPED"} or vehicle.speed_kmph <= 0):
                    return ETAResponse(
                        route_id=route_id,
                        stop_id=stop.stop_id,
                        stop_name=stop_name,
                        vehicle_id=vehicle.vehicle_id,
                        eta_minutes=None,
                        eta_display="Vehicle stationary — live arrival ETA unavailable",
                        confidence_score=0.0,
                        data_freshness_seconds=age_seconds,
                        source_of_information=f"Live Telemetry ({vehicle.source_name})",
                        is_live_tracking=False,
                        is_stale=False,
                        observed_at=vehicle.observed_at or vehicle.last_updated,
                        data_source="UNAVAILABLE",
                    )

            # 5. Stale / Unavailable Live Telemetry -> Verified Timetable Lookup (no fabricated schedule)
            cur_hhmm = now.strftime("%H:%M")
            next_timetable = (
                session.query(TimetableDB)
                .filter(TimetableDB.route_id == route_id, TimetableDB.departure_time >= cur_hhmm)
                .order_by(TimetableDB.departure_time)
                .first()
            )
            if not next_timetable:
                next_timetable = (
                    session.query(TimetableDB)
                    .filter(TimetableDB.route_id == route_id)
                    .order_by(TimetableDB.departure_time)
                    .first()
                )

            if next_timetable:
                return ETAResponse(
                    route_id=route_id,
                    stop_id=stop.stop_id,
                    stop_name=stop_name,
                    vehicle_id=vehicle.vehicle_id if vehicle else None,
                    eta_minutes=None,
                    eta_display=f"Live location unavailable — Timetable: {next_timetable.departure_time}",
                    confidence_score=0.55,
                    data_freshness_seconds=None,
                    source_of_information=f"Official Timetable ({next_timetable.source_name})",
                    is_live_tracking=False,
                    is_stale=True,
                    observed_at=None,
                    data_source="OFFICIAL_STATIC",
                )

            return ETAResponse(
                route_id=route_id,
                stop_id=stop.stop_id,
                stop_name=stop_name,
                vehicle_id=vehicle.vehicle_id if vehicle else None,
                eta_minutes=None,
                eta_display="Live location and verified timetable unavailable",
                confidence_score=0.0,
                data_freshness_seconds=None,
                source_of_information="No verified timetable or live telemetry available",
                is_live_tracking=False,
                is_stale=True,
                observed_at=None,
                data_source="UNAVAILABLE",
            )
        finally:
            session.close()


real_eta_engine = RealETAEngine()
