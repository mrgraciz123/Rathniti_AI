"""
Multimodal Network Loader for Rathniti AI RAPTOR Engine.

Rules:
- Production mode reads ONLY non-simulated verified transit_* records and imported OSM walking graph.
  If none are imported, returns an empty TransitNetwork with availability='UNAVAILABLE'.
- Demo/Development/Testing modes load gtfs_dev_fixture + simulated Lucknow Metro Red Line corridor
  explicitly tagged SIMULATED, and integrate OSM WalkingGraph when imported.
"""

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from backend.database import SessionLocal
from backend.runtime_config import is_production
from backend.transit_data.constants import TransportMode
from backend.transit_data.models import (
    TransitRouteDB,
    TransitStopDB,
    TransitStopTimeDB,
    TransitTransferDB,
    TransitTripDB,
)
from backend.walking.graph import walking_registry


FIXTURE_DIR = Path(__file__).resolve().parent.parent / "ml" / "data" / "gtfs_dev_fixture"
WALKING_SPEED_MPS = 1.25  # 4.5 km/h urban pedestrian speed


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def parse_gtfs_time_secs(time_str: str) -> int:
    parts = [int(x) for x in time_str.strip().split(":")]
    if len(parts) == 2:
        return parts[0] * 3600 + parts[1] * 60
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def format_secs_hhmm(secs: int) -> str:
    secs = max(0, int(secs))
    h = (secs // 3600) % 24
    m = (secs % 3600) // 60
    return f"{h:02d}:{m:02d}"


@dataclass
class StopNode:
    stop_id: str
    stop_name: str
    latitude: float
    longitude: float
    wheelchair_accessible: bool = False
    provenance: str = "SIMULATED"


@dataclass
class RouteInfo:
    route_id: str
    route_name: str
    mode: str  # "BUS" | "METRO"
    provenance: str = "SIMULATED"


@dataclass
class TripSchedule:
    trip_id: str
    route_id: str
    mode: str
    direction_id: int
    wheelchair_accessible: bool
    provenance: str
    # Ordered list of (stop_id, arr_secs, dep_secs, sequence)
    stop_times: List[Tuple[str, int, int, int]] = field(default_factory=list)


@dataclass
class TransferEdge:
    from_stop_id: str
    to_stop_id: str
    distance_m: float
    walk_seconds: int
    min_transfer_seconds: int
    via_osm_graph: bool = False


@dataclass
class TransitNetwork:
    stops: Dict[str, StopNode] = field(default_factory=dict)
    routes: Dict[str, RouteInfo] = field(default_factory=dict)
    trips: Dict[str, TripSchedule] = field(default_factory=dict)
    routes_at_stop: Dict[str, List[str]] = field(default_factory=dict)
    route_trips: Dict[str, List[TripSchedule]] = field(default_factory=dict)
    transfers_from: Dict[str, List[TransferEdge]] = field(default_factory=dict)
    provenance: str = "UNAVAILABLE"
    is_available: bool = False
    walking_graph_imported: bool = False
    missing_dependencies: List[str] = field(default_factory=list)


def _add_simulated_metro_corridor(net: TransitNetwork) -> None:
    """Adds a deterministic SIMULATED Lucknow Metro North-South corridor for multimodal demo."""
    metro_stops = [
        ("METRO-LKO-1", "CCS Airport Metro", 26.7606, 80.8893),
        ("METRO-LKO-2", "Alambagh Metro", 26.8150, 80.9000),
        ("METRO-LKO-3", "Charbagh Metro", 26.8324, 80.9220),
        ("METRO-LKO-4", "Hussainganj Metro", 26.8420, 80.9330),
        ("METRO-LKO-5", "Hazratganj Metro Station", 26.8530, 80.9450),
        ("METRO-LKO-6", "IT Chauraha Metro", 26.8710, 80.9460),
        ("METRO-LKO-7", "Badshahnagar Metro", 26.8780, 80.9680),
        ("METRO-LKO-8", "Munshi Pulia Metro", 26.8890, 80.9980),
    ]
    for sid, sname, lat, lon in metro_stops:
        net.stops[sid] = StopNode(
            stop_id=sid,
            stop_name=sname,
            latitude=lat,
            longitude=lon,
            wheelchair_accessible=True,
            provenance="SIMULATED",
        )

    rid = "METRO-LKO-NS"
    net.routes[rid] = RouteInfo(
        route_id=rid,
        route_name="Lucknow Metro North-South Corridor [SIMULATED]",
        mode="METRO",
        provenance="SIMULATED",
    )

    # Headway every 10 minutes from 06:00 to 22:00 (both directions)
    for direction in (0, 1):
        ordered = metro_stops if direction == 0 else list(reversed(metro_stops))
        for dep_min in range(6 * 60, 22 * 60 + 1, 10):
            tid = f"METRO-NS-D{direction}-{dep_min:04d}"
            stop_times: List[Tuple[str, int, int, int]] = []
            for seq, (sid, _, _, _) in enumerate(ordered, start=1):
                t_sec = (dep_min + (seq - 1) * 4) * 60
                stop_times.append((sid, t_sec, t_sec + 20, seq))
            trip = TripSchedule(
                trip_id=tid,
                route_id=rid,
                mode="METRO",
                direction_id=direction,
                wheelchair_accessible=True,
                provenance="SIMULATED",
                stop_times=stop_times,
            )
            net.trips[tid] = trip
            net.route_trips.setdefault(rid, []).append(trip)


def _build_indexes_and_transfers(net: TransitNetwork) -> None:
    """Indexes routes_at_stop, sorts route_trips by first departure, and builds transfer edges."""
    for rid, tlist in net.route_trips.items():
        tlist.sort(key=lambda t: t.stop_times[0][2] if t.stop_times else 0)
        seen_stops = set()
        for t in tlist:
            for sid, _, _, _ in t.stop_times:
                seen_stops.add(sid)
        for sid in seen_stops:
            net.routes_at_stop.setdefault(sid, [])
            if rid not in net.routes_at_stop[sid]:
                net.routes_at_stop[sid].append(rid)

    active_walk_graph = walking_registry.get_active()
    net.walking_graph_imported = active_walk_graph is not None and active_walk_graph.is_loaded()
    if not net.walking_graph_imported:
        net.missing_dependencies.append(
            "OSM walking graph not imported; inter-stop transfers use bounded proximity (<=450m) instead of street footpaths."
        )

    stop_list = list(net.stops.values())
    for s1 in stop_list:
        for s2 in stop_list:
            if s1.stop_id == s2.stop_id:
                continue
            straight_m = haversine_m(s1.latitude, s1.longitude, s2.latitude, s2.longitude)
            if straight_m > 450.0:
                continue
            via_osm = False
            dist_m = straight_m
            if active_walk_graph is not None and net.walking_graph_imported:
                route_res = active_walk_graph.route(s1.latitude, s1.longitude, s2.latitude, s2.longitude)
                if route_res.found and route_res.total_distance_m is not None and route_res.total_distance_m <= 600.0:
                    dist_m = route_res.total_distance_m
                    via_osm = True
                elif active_walk_graph.is_loaded():
                    continue
            walk_sec = max(60, int(math.ceil(dist_m / WALKING_SPEED_MPS)))
            net.transfers_from.setdefault(s1.stop_id, []).append(
                TransferEdge(
                    from_stop_id=s1.stop_id,
                    to_stop_id=s2.stop_id,
                    distance_m=round(dist_m, 1),
                    walk_seconds=walk_sec,
                    min_transfer_seconds=max(120, walk_sec + 60),
                    via_osm_graph=via_osm,
                )
            )


def load_transit_network() -> TransitNetwork:
    """
    Loads the active transit network respecting production fail-closed isolation.
    """
    net = TransitNetwork()

    # 1. Check verified non-simulated GTFS tables first
    session = SessionLocal()
    try:
        verified_routes = session.query(TransitRouteDB).filter(TransitRouteDB.is_simulated.is_(False)).all()
        if verified_routes:
            stops = session.query(TransitStopDB).filter(TransitStopDB.is_simulated.is_(False)).all()
            trips = session.query(TransitTripDB).filter(TransitTripDB.is_simulated.is_(False)).all()
            trip_ids = {t.trip_id for t in trips}
            stop_times_rows = (
                session.query(TransitStopTimeDB)
                .filter(TransitStopTimeDB.trip_id.in_(trip_ids))
                .order_by(TransitStopTimeDB.trip_id, TransitStopTimeDB.stop_sequence)
                .all()
                if trip_ids
                else []
            )
            for s in stops:
                net.stops[s.stop_id] = StopNode(
                    stop_id=s.stop_id,
                    stop_name=s.stop_name,
                    latitude=s.latitude,
                    longitude=s.longitude,
                    wheelchair_accessible=(s.wheelchair_boarding == 1),
                    provenance=s.source_type,
                )
            for r in verified_routes:
                mode_str = "METRO" if r.transport_mode == TransportMode.METRO.value else "BUS"
                net.routes[r.route_id] = RouteInfo(
                    route_id=r.route_id,
                    route_name=r.route_name,
                    mode=mode_str,
                    provenance=r.source_type,
                )
            st_by_trip: Dict[str, List[Tuple[str, int, int, int]]] = {}
            for st in stop_times_rows:
                st_by_trip.setdefault(st.trip_id, []).append(
                    (st.stop_id, st.arrival_time_secs, st.departure_time_secs, st.stop_sequence)
                )
            for t in trips:
                r_info = net.routes.get(t.route_id)
                if not r_info or t.trip_id not in st_by_trip:
                    continue
                sched = TripSchedule(
                    trip_id=t.trip_id,
                    route_id=t.route_id,
                    mode=r_info.mode,
                    direction_id=t.direction_id,
                    wheelchair_accessible=(t.wheelchair_accessible == 1),
                    provenance=t.source_type,
                    stop_times=st_by_trip[t.trip_id],
                )
                net.trips[t.trip_id] = sched
                net.route_trips.setdefault(t.route_id, []).append(sched)

            transfers = session.query(TransitTransferDB).all()
            for tr in transfers:
                if tr.from_stop_id in net.stops and tr.to_stop_id in net.stops:
                    net.transfers_from.setdefault(tr.from_stop_id, []).append(
                        TransferEdge(
                            from_stop_id=tr.from_stop_id,
                            to_stop_id=tr.to_stop_id,
                            distance_m=tr.walking_distance_m,
                            walk_seconds=max(60, int(tr.walking_distance_m / WALKING_SPEED_MPS)),
                            min_transfer_seconds=tr.minimum_transfer_time,
                            via_osm_graph=False,
                        )
                    )
            _build_indexes_and_transfers(net)
            net.is_available = len(net.trips) > 0
            net.provenance = "OFFICIAL_STATIC" if net.is_available else "UNAVAILABLE"
            return net
    finally:
        session.close()

    # 2. Production mode MUST fail closed when no verified GTFS is loaded
    if is_production():
        net.is_available = False
        net.provenance = "UNAVAILABLE"
        net.missing_dependencies.append("No verified GTFS schedule dataset is imported in production.")
        return net

    # 3. Demo/Development/Testing: load explicitly labeled SIMULATED gtfs_dev_fixture + simulated Metro
    if not FIXTURE_DIR.exists():
        net.is_available = False
        net.provenance = "UNAVAILABLE"
        net.missing_dependencies.append("Simulated GTFS fixture directory not found.")
        return net

    with open(FIXTURE_DIR / "stops.txt", "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            net.stops[row["stop_id"]] = StopNode(
                stop_id=row["stop_id"],
                stop_name=row["stop_name"],
                latitude=float(row["stop_lat"]),
                longitude=float(row["stop_lon"]),
                wheelchair_accessible=False,
                provenance="SIMULATED",
            )

    with open(FIXTURE_DIR / "routes.txt", "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rtype = int(row.get("route_type", 3))
            mode_str = "METRO" if rtype == TransportMode.METRO.value else "BUS"
            net.routes[row["route_id"]] = RouteInfo(
                route_id=row["route_id"],
                route_name=row["route_long_name"],
                mode=mode_str,
                provenance="SIMULATED",
            )

    trip_meta: Dict[str, Tuple[str, int]] = {}
    with open(FIXTURE_DIR / "trips.txt", "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            trip_meta[row["trip_id"]] = (row["route_id"], int(row.get("direction_id", 0)))

    st_by_trip: Dict[str, List[Tuple[str, int, int, int]]] = {}
    with open(FIXTURE_DIR / "stop_times.txt", "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tid = row["trip_id"]
            st_by_trip.setdefault(tid, []).append(
                (
                    row["stop_id"],
                    parse_gtfs_time_secs(row["arrival_time"]),
                    parse_gtfs_time_secs(row["departure_time"]),
                    int(row["stop_sequence"]),
                )
            )

    for tid, (rid, direction) in trip_meta.items():
        if rid not in net.routes or tid not in st_by_trip:
            continue
        stops_seq = sorted(st_by_trip[tid], key=lambda x: x[3])
        sched = TripSchedule(
            trip_id=tid,
            route_id=rid,
            mode=net.routes[rid].mode,
            direction_id=direction,
            wheelchair_accessible=False,
            provenance="SIMULATED",
            stop_times=stops_seq,
        )
        net.trips[tid] = sched
        net.route_trips.setdefault(rid, []).append(sched)

    _add_simulated_metro_corridor(net)
    _build_indexes_and_transfers(net)
    net.is_available = len(net.trips) > 0
    net.provenance = "SIMULATED" if net.is_available else "UNAVAILABLE"
    return net
