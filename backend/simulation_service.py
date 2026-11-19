"""
Simulation ticker and telemetry generator for Rathniti AI.
Updates vehicle positions incrementally along their assigned Lucknow corridors.
"""

import math
from backend.database import SessionLocal, VehicleDB, RouteDB, StopDB, get_current_iso_time
from backend.models import FleetResponse, Vehicle


class SimulationService:
    """Advances simulated bus positions along route waypoints."""

    def __init__(self):
        self._step_counter = 0

    def tick(self) -> FleetResponse:
        session = SessionLocal()
        try:
            vehicles = session.query(VehicleDB).filter(VehicleDB.vehicle_id.like("RTH-%")).all()
            stops_by_route: dict[str, list[StopDB]] = {}
            for s in session.query(StopDB).order_by(StopDB.sequence).all():
                stops_by_route.setdefault(s.route_id, []).append(s)

            self._step_counter += 1

            for v in vehicles:
                if v.status == "IDLE":
                    # Keep idle buses parked with 0 speed
                    v.speed_kmph = 0.0
                    continue

                stops = stops_by_route.get(v.route_id, [])
                if not stops:
                    continue

                # Compute cyclic position along stops
                num_stops = len(stops)
                # Offset each bus slightly based on its vehicle_id hash
                bus_num = int(v.vehicle_id.split("-")[-1])
                phase = (self._step_counter + bus_num * 2) % (num_stops * 10)
                seg_idx = (phase // 10) % num_stops
                next_idx = (seg_idx + 1) % num_stops

                s1 = stops[seg_idx]
                s2 = stops[next_idx]
                frac = (phase % 10) / 10.0

                new_lat = round(s1.latitude + frac * (s2.latitude - s1.latitude), 5)
                new_lon = round(s1.longitude + frac * (s2.longitude - s1.longitude), 5)

                # Simulated speed varies between 20 and 42 km/h
                new_speed = round(22.0 + 15.0 * math.sin((phase / 10.0) * math.pi), 1)

                v.latitude = new_lat
                v.longitude = new_lon
                v.speed_kmph = new_speed
                v.status = "IN_TRANSIT" if new_speed > 5.0 else "STOPPED"
                v.last_updated = get_current_iso_time()

            session.commit()

            updated = [
                Vehicle(
                    vehicle_id=row.vehicle_id,
                    route_id=row.route_id,
                    status=row.status,
                    latitude=row.latitude,
                    longitude=row.longitude,
                    speed_kmph=row.speed_kmph,
                    capacity=row.capacity,
                    data_source="SIMULATED",
                    last_updated=row.last_updated,
                )
                for row in vehicles
            ]

            return FleetResponse(
                total=len(updated),
                data_source="SIMULATED",
                vehicles=updated,
            )
        finally:
            session.close()


simulation_service = SimulationService()
