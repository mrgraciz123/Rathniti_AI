"""
Passenger Experience & Mobility Intelligence Service for Rathniti AI.
Provides passenger-facing journey planning, nearby stop/bus discovery, occupancy intelligence, and service alerts.
"""

import math
from datetime import datetime, timezone
from backend.database import SessionLocal, RouteDB, StopDB, VehicleDB, get_current_iso_time
from backend.models import (
    NearbyStop,
    NearbyBus,
    NearbyResponse,
    JourneyLeg,
    JourneyOption,
    JourneyPlanResponse,
    UpcomingStopETA,
    BusDetailResponse,
    OccupancyInfo,
    OccupancyResponse,
    ServiceAlert,
    AlertsResponse,
)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS coordinates in meters."""
    R = 6371000.0  # Earth radius in meters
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


# Deterministic simulated occupancy mapping per vehicle
OCCUPANCY_MAP: dict[str, dict] = {
    "RTH-101": {"occupied": 39, "capacity": 45, "level": "HIGH", "alt": "RTH-102"},
    "RTH-102": {"occupied": 26, "capacity": 45, "level": "MODERATE", "alt": None},
    "RTH-103": {"occupied": 28, "capacity": 50, "level": "MODERATE", "alt": None},
    "RTH-104": {"occupied": 0, "capacity": 45, "level": "LOW", "alt": None},
    "RTH-105": {"occupied": 14, "capacity": 40, "level": "LOW", "alt": None},
}


class PassengerService:
    """Provides passenger experience and mobility intelligence for Lucknow commuters."""

    def get_nearby(self, user_lat: float = 26.8467, user_lon: float = 80.9462) -> NearbyResponse:
        """Finds nearby bus stops and approaching buses relative to user location."""
        session = SessionLocal()
        try:
            stops = session.query(StopDB).all()
            vehicles = session.query(VehicleDB).filter(VehicleDB.vehicle_id.like("RTH-%")).all()
            routes = {r.route_id: r for r in session.query(RouteDB).all()}

            # 1. Compute nearby stops
            nearby_stops: list[NearbyStop] = []
            for s in stops:
                dist = int(haversine_distance(user_lat, user_lon, s.latitude, s.longitude))
                # Walking speed ~80 m/min (~4.8 km/h)
                walk_min = max(1, math.ceil(dist / 80))
                nearby_stops.append(
                    NearbyStop(
                        stop_id=s.stop_id,
                        name=s.name,
                        route_id=s.route_id,
                        distance_m=dist,
                        walking_time_min=walk_min,
                        latitude=s.latitude,
                        longitude=s.longitude,
                    )
                )

            # Sort by proximity, take top 6
            nearby_stops.sort(key=lambda s: s.distance_m)
            top_stops = nearby_stops[:6]

            # 2. Compute nearby approaching buses
            nearby_buses: list[NearbyBus] = []
            for v in vehicles:
                dist = int(haversine_distance(user_lat, user_lon, v.latitude, v.longitude))
                r = routes.get(v.route_id)
                r_name = r.name if r else v.route_id

                speed = max(v.speed_kmph, 15.0)  # assume nominal 15 km/h if stopped at stop
                # ETA in minutes: (dist / 1000) / (speed / 60)
                eta = max(1, math.ceil((dist / 1000.0) / (speed / 60.0)))

                occ = OCCUPANCY_MAP.get(v.vehicle_id, {"level": "MODERATE"})

                nearby_buses.append(
                    NearbyBus(
                        vehicle_id=v.vehicle_id,
                        route_id=v.route_id,
                        route_name=r_name,
                        status=v.status,
                        speed_kmph=v.speed_kmph,
                        distance_m=dist,
                        eta_min=eta,
                        occupancy=occ["level"],
                    )
                )

            nearby_buses.sort(key=lambda b: b.distance_m)

            return NearbyResponse(
                user_lat=user_lat,
                user_lon=user_lon,
                nearby_stops=top_stops,
                nearby_buses=nearby_buses,
                data_source="SIMULATED",
            )
        finally:
            session.close()

    def plan_journey(self, origin: str, destination: str) -> JourneyPlanResponse:
        """Plans optimal routes between origin and destination with transfer intelligence."""
        session = SessionLocal()
        try:
            routes = session.query(RouteDB).all()
            stops = session.query(StopDB).order_by(StopDB.sequence).all()

            origin_clean = origin.strip().lower()
            dest_clean = destination.strip().lower()

            # Find matching stops
            origin_stops = [s for s in stops if origin_clean in s.name.lower() or origin_clean in s.stop_id.lower()]
            dest_stops = [s for s in stops if dest_clean in s.name.lower() or dest_clean in s.stop_id.lower()]

            orig_name = origin_stops[0].name if origin_stops else (origin.title() or "Charbagh Station")
            dest_name = dest_stops[0].name if dest_stops else (destination.title() or "Munshi Pulia")

            options: list[JourneyOption] = []

            # Check direct route options
            common_routes = set(s.route_id for s in origin_stops) & set(s.route_id for s in dest_stops)

            if common_routes:
                for r_id in common_routes:
                    r = next((route for route in routes if route.route_id == r_id), None)
                    if not r:
                        continue
                    leg = JourneyLeg(
                        route_id=r.route_id,
                        route_name=r.name,
                        from_stop=orig_name,
                        to_stop=dest_name,
                        stops_count=5,
                        duration_min=r.base_cycle_time_min // 2,
                        color=r.color,
                    )
                    options.append(
                        JourneyOption(
                            journey_id=f"DIRECT-{r.route_id}",
                            origin=orig_name,
                            destination=dest_name,
                            total_duration_min=leg.duration_min + 3,
                            transfers=0,
                            legs=[leg],
                            walking_distance_m=180,
                            fare_inr=15,
                            crowd_level="MODERATE",
                            badge="FASTEST COMMUTE",
                        )
                    )

            # Option: Corridor 101 -> Corridor 204 interchange via Hazratganj
            leg1 = JourneyLeg(
                route_id="ROUTE-LKO-101",
                route_name="Corridor 1: Charbagh to Munshi Pulia",
                from_stop=orig_name,
                to_stop="Hazratganj Metro",
                stops_count=3,
                duration_min=14,
                color="#f59e0b",
            )
            leg2 = JourneyLeg(
                route_id="ROUTE-LKO-204",
                route_name="Corridor 2: Hazratganj to Gomti Nagar Ext",
                from_stop="Hazratganj Metro",
                to_stop=dest_name,
                stops_count=4,
                duration_min=18,
                color="#38bdf8",
            )
            options.append(
                JourneyOption(
                    journey_id="INTERCHANGE-HZR-1",
                    origin=orig_name,
                    destination=dest_name,
                    total_duration_min=36,
                    transfers=1,
                    legs=[leg1, leg2],
                    walking_distance_m=240,
                    fare_inr=25,
                    crowd_level="LOW",
                    badge="RECOMMENDED INTERCHANGE" if not common_routes else "LESS CROWDED",
                )
            )

            # Option: Corridor 308 feeder option
            leg_feeder = JourneyLeg(
                route_id="ROUTE-LKO-308",
                route_name="Corridor 3: Alambagh to Engg College",
                from_stop=orig_name,
                to_stop=dest_name,
                stops_count=4,
                duration_min=28,
                color="#a855f7",
            )
            options.append(
                JourneyOption(
                    journey_id="ALT-308",
                    origin=orig_name,
                    destination=dest_name,
                    total_duration_min=31,
                    transfers=0,
                    legs=[leg_feeder],
                    walking_distance_m=320,
                    fare_inr=20,
                    crowd_level="LOW",
                    badge="SEATS GUARANTEED",
                )
            )

            return JourneyPlanResponse(
                origin=orig_name,
                destination=dest_name,
                options=options,
                data_source="SIMULATED",
            )
        finally:
            session.close()

    def get_bus_details(self, vehicle_id: str) -> BusDetailResponse | None:
        """Returns deep telemetry, live upcoming stops, and crowding intelligence for a specific vehicle."""
        session = SessionLocal()
        try:
            v = session.query(VehicleDB).filter(VehicleDB.vehicle_id == vehicle_id).first()
            if not v:
                return None

            r = session.query(RouteDB).filter(RouteDB.route_id == v.route_id).first()
            r_name = r.name if r else v.route_id

            stops = (
                session.query(StopDB)
                .filter(StopDB.route_id == v.route_id)
                .order_by(StopDB.sequence)
                .all()
            )

            occ = OCCUPANCY_MAP.get(
                v.vehicle_id,
                {"occupied": 25, "capacity": v.capacity, "level": "MODERATE", "alt": None},
            )

            # Generate realistic upcoming stop ETAs
            upcoming: list[UpcomingStopETA] = []
            base_eta = 3
            for idx, s in enumerate(stops):
                upcoming.append(
                    UpcomingStopETA(
                        stop_id=s.stop_id,
                        name=s.name,
                        sequence=s.sequence,
                        eta_min=base_eta + idx * 4,
                    )
                )

            next_stop_name = upcoming[0].name if upcoming else "Upcoming Station"
            next_stop_eta = upcoming[0].eta_min if upcoming else 3

            alt_rec = None
            if occ["level"] == "HIGH" and occ.get("alt"):
                alt_rec = f"Vehicle {vehicle_id} is heavily crowded (87% full). Bus {occ['alt']} is trailing 5 min behind with moderate seating available."

            return BusDetailResponse(
                vehicle_id=v.vehicle_id,
                route_id=v.route_id,
                route_name=r_name,
                status=v.status,
                speed_kmph=v.speed_kmph,
                latitude=v.latitude,
                longitude=v.longitude,
                capacity=v.capacity,
                current_occupancy=occ["occupied"],
                available_seats=max(0, v.capacity - occ["occupied"]),
                crowd_level=occ["level"],
                next_stop=next_stop_name,
                next_stop_eta_min=next_stop_eta,
                upcoming_stops=upcoming,
                alternative_recommendation=alt_rec,
                data_source="SIMULATED",
            )
        finally:
            session.close()

    def get_occupancy_overview(self) -> OccupancyResponse:
        """Returns live crowding & occupancy intelligence across all simulated vehicles."""
        session = SessionLocal()
        try:
            vehicles = session.query(VehicleDB).all()
            result: list[OccupancyInfo] = []

            for v in vehicles:
                occ = OCCUPANCY_MAP.get(
                    v.vehicle_id,
                    {"occupied": 20, "capacity": v.capacity, "level": "MODERATE", "alt": None},
                )
                cap = v.capacity
                occupied = occ["occupied"]
                avail = max(0, cap - occupied)
                pct = round((occupied / max(cap, 1)) * 100.0, 1)

                result.append(
                    OccupancyInfo(
                        vehicle_id=v.vehicle_id,
                        route_id=v.route_id,
                        capacity=cap,
                        occupied_seats=occupied,
                        available_seats=avail,
                        occupancy_pct=pct,
                        crowd_level=occ["level"],
                        alternative_bus_id=occ.get("alt"),
                    )
                )

            return OccupancyResponse(vehicles=result, data_source="SIMULATED")
        finally:
            session.close()

    def get_service_alerts(self) -> AlertsResponse:
        """Returns current live passenger alerts and operational corridor announcements."""
        alerts = [
            ServiceAlert(
                alert_id="ALT-LKO-01",
                title="Metro Interchange Operational",
                description="Synchronized passenger boarding active at Hazratganj Metro & Charbagh Station hubs with Corridor 101 & 204.",
                severity="SUCCESS",
                corridor="Hazratganj / Charbagh",
                timestamp=get_current_iso_time(),
            ),
            ServiceAlert(
                alert_id="ALT-LKO-02",
                title="Peak Hour Advisory (Corridor 101)",
                description="High commuter volume between 5:30 PM & 8:00 PM on Charbagh &ndash; Munshi Pulia. Trailing relief bus RTH-102 recommended.",
                severity="WARNING",
                corridor="Corridor 101",
                timestamp=get_current_iso_time(),
            ),
            ServiceAlert(
                alert_id="ALT-LKO-03",
                title="Eco-Mobility Pilot",
                description="Low-emission synthetic fleet deployed across Gomti Nagar Extension. Zero fare surcharge during trial period.",
                severity="INFO",
                corridor="Corridor 204",
                timestamp=get_current_iso_time(),
            ),
            ServiceAlert(
                alert_id="ALT-LKO-04",
                title="Alambagh Terminal Platform Gate Shift",
                description="Corridor 308 departures currently boarding from Gate 3 due to depot access optimization.",
                severity="INFO",
                corridor="Corridor 308",
                timestamp=get_current_iso_time(),
            ),
        ]
        return AlertsResponse(alerts=alerts, data_source="SIMULATED")


passenger_service = PassengerService()
