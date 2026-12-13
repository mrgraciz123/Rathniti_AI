"""
Demand Intelligence and Route Management Service for Rathniti AI.
Provides synthetic passenger load distributions and corridor geometry for Lucknow.
"""

from backend.database import SessionLocal, RouteDB, StopDB, DemandDB, get_current_iso_time
from backend.models import Route, Stop, RouteListResponse, RouteDemand, DemandResponse


class DemandService:
    """Manages Lucknow corridor definitions and simulated passenger demand modeling."""

    def list_routes(self) -> RouteListResponse:
        """Retrieves all corridors with their ordered stops."""
        session = SessionLocal()
        try:
            route_rows = session.query(RouteDB).all()
            stop_rows = session.query(StopDB).order_by(StopDB.sequence).all()

            stops_by_route: dict[str, list[Stop]] = {}
            for s in stop_rows:
                stop_obj = Stop(
                    stop_id=s.stop_id,
                    route_id=s.route_id,
                    name=s.name,
                    sequence=s.sequence,
                    latitude=s.latitude,
                    longitude=s.longitude,
                    source_type=getattr(s, "source_type", "SIMULATED"),
                    source_name=getattr(s, "source_name", "RATHNITI_STOP_SPEC"),
                    is_simulated=getattr(s, "is_simulated", True),
                )
                stops_by_route.setdefault(s.route_id, []).append(stop_obj)

            routes: list[Route] = []
            for r in route_rows:
                routes.append(
                    Route(
                        route_id=r.route_id,
                        name=r.name,
                        origin=r.origin,
                        destination=r.destination,
                        distance_km=r.distance_km,
                        base_cycle_time_min=r.base_cycle_time_min,
                        color=r.color,
                        depot_name=getattr(r, "depot_name", "Gomti Nagar Depot"),
                        operating_hours=getattr(r, "operating_hours", "06:15 - 20:00"),
                        scheduled_frequency_min=getattr(r, "scheduled_frequency_min", 9),
                        source_type=getattr(r, "source_type", "SIMULATED"),
                        source_name=getattr(r, "source_name", "RATHNITI_CORRIDOR_SPEC"),
                        is_simulated=getattr(r, "is_simulated", True),
                        stops=stops_by_route.get(r.route_id, []),
                    )
                )

            return RouteListResponse(
                total=len(routes),
                data_source="SIMULATED",
                routes=routes,
            )
        finally:
            session.close()

    def get_demand(self, is_peak: bool = True) -> DemandResponse:
        """
        Returns passenger demand by corridor.
        For SIMULATED corridors, applies the documented peak/off-peak scenario factor (1.0 peak, 0.7 off-peak).
        Observed/verified demand rows are returned without synthetic scaling.
        """
        session = SessionLocal()
        try:
            records = session.query(DemandDB).all()
            result: list[RouteDemand] = []
            total_passengers = 0

            for d in records:
                is_sim = bool(getattr(d, "is_simulated", True)) or getattr(d, "source_type", "SIMULATED") == "SIMULATED"
                if is_sim:
                    effective_demand = int(round(d.hourly_passenger_demand * (1.0 if is_peak else 0.7)))
                else:
                    effective_demand = int(d.hourly_passenger_demand)
                total_passengers += effective_demand

                is_overcrowded = effective_demand > 180
                is_underutilized = effective_demand < 80

                result.append(
                    RouteDemand(
                        route_id=d.route_id,
                        hourly_passenger_demand=effective_demand,
                        is_peak=is_peak,
                        underutilized=is_underutilized,
                        overcrowded=is_overcrowded,
                        data_source="SIMULATED",
                        last_updated=d.last_updated or get_current_iso_time(),
                    )
                )

            return DemandResponse(
                total_hourly_demand=total_passengers,
                routes_demand=result,
                data_source="SIMULATED",
            )
        finally:
            session.close()


demand_service = DemandService()
