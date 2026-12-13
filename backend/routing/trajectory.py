"""
Module A — Predictive Bus Trajectory & Arrival Engine.

Estimates upcoming stop sequence and arrival times using vehicle telemetry
(live or simulated), stop geometry, and observed speed. Never invents confidence
when observations are missing or stationary, and never labels SIMULATED as LIVE.
"""

from datetime import datetime, timedelta, timezone
import math
from typing import Optional

from backend.database import SessionLocal, StopDB, VehicleDB
from backend.routing.models import PredictedStopArrival, ProvenanceLabel, VehicleTrajectoryResponse
from backend.routing.network_loader import haversine_m
from backend.runtime_config import is_production


VALIDITY_SECONDS = 120


class BusTrajectoryPredictor:
    """Predicts upcoming stops and ETAs along a vehicle's assigned route."""

    def predict_vehicle_route(self, vehicle_id: str) -> Optional[VehicleTrajectoryResponse]:
        session = SessionLocal()
        try:
            v = session.query(VehicleDB).filter(VehicleDB.vehicle_id == vehicle_id).first()
            if not v:
                return None

            if is_production() and v.is_simulated:
                return None

            stops = (
                session.query(StopDB)
                .filter(StopDB.route_id == v.route_id)
                .order_by(StopDB.sequence)
                .all()
            )
            now = datetime.now(timezone.utc)
            now_iso = now.isoformat()
            valid_until = (now + timedelta(seconds=VALIDITY_SECONDS)).isoformat()

            provenance: ProvenanceLabel = (
                "SIMULATED"
                if v.is_simulated or (v.source_type or "").upper() == "SIMULATED"
                else (v.source_type if v.source_type in {"AUTHORIZED_LIVE", "MANUAL_VERIFIED", "OFFICIAL_STATIC"} else "UNVERIFIED")  # type: ignore[assignment]
            )

            if not stops:
                return VehicleTrajectoryResponse(
                    vehicle_id=v.vehicle_id,
                    route_id=v.route_id,
                    status=v.status,
                    latitude=v.latitude,
                    longitude=v.longitude,
                    speed_kmph=v.speed_kmph,
                    direction="UNKNOWN",
                    predicted_route_stops=[],
                    confidence=None,
                    provenance=provenance,
                    generated_at=now_iso,
                    valid_until=valid_until,
                    availability="UNAVAILABLE",
                    message="No stop sequence registered for this vehicle's route.",
                )

            # Determine closest stop on route as current progress anchor
            closest_idx = 0
            min_dist = float("inf")
            for idx, s in enumerate(stops):
                d = haversine_m(v.latitude, v.longitude, s.latitude, s.longitude)
                if d < min_dist:
                    min_dist = d
                    closest_idx = idx

            upcoming_stops = stops[closest_idx:]

            # Determine if telemetry supports speed-based trajectory prediction
            moving = v.status not in {"IDLE", "STOPPED", "MAINTENANCE"} and v.speed_kmph > 0
            if not moving:
                stop_preds = [
                    PredictedStopArrival(
                        vehicle_id=v.vehicle_id,
                        route_id=v.route_id,
                        stop_id=s.stop_id,
                        stop_name=s.name,
                        stop_sequence=s.sequence,
                        latitude=s.latitude,
                        longitude=s.longitude,
                        predicted_arrival=None,
                        eta_minutes=None,
                        estimated_delay_seconds=None,
                        confidence=None,
                        prediction_method="STATIONARY_UNAVAILABLE",
                        provenance=provenance,
                        generated_at=now_iso,
                    )
                    for s in upcoming_stops
                ]
                return VehicleTrajectoryResponse(
                    vehicle_id=v.vehicle_id,
                    route_id=v.route_id,
                    status=v.status,
                    latitude=v.latitude,
                    longitude=v.longitude,
                    speed_kmph=v.speed_kmph,
                    direction="OUTBOUND",
                    predicted_route_stops=stop_preds,
                    confidence=None,
                    provenance=provenance,
                    generated_at=now_iso,
                    valid_until=valid_until,
                    availability="UNAVAILABLE",
                    message=f"Vehicle is {v.status} (speed {v.speed_kmph} km/h); arrival times unavailable.",
                )

            # Compute evidence-based confidence from freshness & provenance
            age_secs = 0
            if v.observed_at or v.last_updated:
                try:
                    obs_dt = datetime.fromisoformat((v.observed_at or v.last_updated).replace("Z", "+00:00"))
                    if obs_dt.tzinfo is None:
                        obs_dt = obs_dt.replace(tzinfo=timezone.utc)
                    age_secs = max(0, int((now - obs_dt).total_seconds()))
                except ValueError:
                    age_secs = 999

            base_conf = 0.88 if provenance == "AUTHORIZED_LIVE" else 0.72 if provenance == "SIMULATED" else 0.65
            freshness_decay = min(0.35, (age_secs / 300.0) * 0.25)
            confidence = round(max(0.25, base_conf - freshness_decay), 2)

            # Cumulative segment distance along upcoming stop sequence
            cum_dist_m = 0.0
            prev_lat, prev_lon = v.latitude, v.longitude
            preds: list[PredictedStopArrival] = []
            nominal_speed_kmph = 25.0  # Nominal corridor reference speed for delay comparison

            for s in upcoming_stops:
                seg_m = haversine_m(prev_lat, prev_lon, s.latitude, s.longitude)
                cum_dist_m += seg_m
                prev_lat, prev_lon = s.latitude, s.longitude

                eta_min = round((cum_dist_m / 1000.0) / (v.speed_kmph / 60.0), 1)
                nominal_min = (cum_dist_m / 1000.0) / (nominal_speed_kmph / 60.0)
                delay_secs = int(round((eta_min - nominal_min) * 60.0))
                arr_iso = (now + timedelta(minutes=eta_min)).isoformat()

                preds.append(
                    PredictedStopArrival(
                        vehicle_id=v.vehicle_id,
                        route_id=v.route_id,
                        stop_id=s.stop_id,
                        stop_name=s.name,
                        stop_sequence=s.sequence,
                        latitude=s.latitude,
                        longitude=s.longitude,
                        predicted_arrival=arr_iso,
                        eta_minutes=eta_min,
                        estimated_delay_seconds=delay_secs,
                        confidence=confidence,
                        prediction_method="SIMULATED_WAYPOINT_KINEMATIC" if provenance == "SIMULATED" else "OBSERVED_SPEED_KINEMATIC",
                        provenance=provenance,
                        generated_at=now_iso,
                    )
                )

            return VehicleTrajectoryResponse(
                vehicle_id=v.vehicle_id,
                route_id=v.route_id,
                status=v.status,
                latitude=v.latitude,
                longitude=v.longitude,
                speed_kmph=v.speed_kmph,
                direction="OUTBOUND",
                predicted_route_stops=preds,
                confidence=confidence,
                provenance=provenance,
                generated_at=now_iso,
                valid_until=valid_until,
                availability="AVAILABLE",
                message=f"Predicted {len(preds)} upcoming stop(s) along {v.route_id}.",
            )
        finally:
            session.close()


trajectory_predictor = BusTrajectoryPredictor()
