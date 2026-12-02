"""
Simulation ticker and telemetry generator for Rathniti AI.
Updates vehicle positions incrementally along their assigned Lucknow corridors.
"""

import math
from backend.database import SessionLocal, VehicleDB, RouteDB, StopDB, get_current_iso_time
from backend.models import FleetResponse, Vehicle
from backend.runtime_config import is_demo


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
            demo_mode = is_demo()
            simulated_vehicles: list[Vehicle] = []

            for v in vehicles:
                if v.status == "IDLE":
                    # Keep idle buses parked with 0 speed
                    if not demo_mode:
                        v.speed_kmph = 0.0
                    simulated_vehicles.append(
                        Vehicle(
                            vehicle_id=v.vehicle_id,
                            route_id=v.route_id,
                            status=v.status,
                            latitude=v.latitude,
                            longitude=v.longitude,
                            speed_kmph=0.0,
                            capacity=v.capacity,
                            data_source="SIMULATED",
                            last_updated=v.last_updated,
                        )
                    )
                    continue

                stops = stops_by_route.get(v.route_id, [])
                if not stops:
                    continue

                # Compute cyclic position along stops
                num_stops = len(stops)
                bus_num = int(v.vehicle_id.split("-")[-1])
                phase = (self._step_counter + bus_num * 2) % (num_stops * 10)
                seg_idx = (phase // 10) % num_stops
                next_idx = (seg_idx + 1) % num_stops

                s1 = stops[seg_idx]
                s2 = stops[next_idx]
                frac = (phase % 10) / 10.0

                new_lat = round(s1.latitude + frac * (s2.latitude - s1.latitude), 5)
                new_lon = round(s1.longitude + frac * (s2.longitude - s1.longitude), 5)
                new_speed = round(22.0 + 15.0 * math.sin((phase / 10.0) * math.pi), 1)
                new_status = "IN_TRANSIT" if new_speed > 5.0 else "STOPPED"
                new_ts = get_current_iso_time()

                if not demo_mode:
                    v.latitude = new_lat
                    v.longitude = new_lon
                    v.speed_kmph = new_speed
                    v.status = new_status
                    v.last_updated = new_ts

                simulated_vehicles.append(
                    Vehicle(
                        vehicle_id=v.vehicle_id,
                        route_id=v.route_id,
                        status=new_status,
                        latitude=new_lat,
                        longitude=new_lon,
                        speed_kmph=new_speed,
                        capacity=v.capacity,
                        data_source="SIMULATED",
                        last_updated=new_ts,
                    )
                )

            if not demo_mode:
                session.commit()

            return FleetResponse(
                total=len(simulated_vehicles),
                data_source="SIMULATED",
                vehicles=simulated_vehicles,
            )
        finally:
            session.close()


simulation_service = SimulationService()
