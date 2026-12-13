"""Regression tests for RAPTOR trip comparison, cumulative walking limits, and immutable snapshots."""

from concurrent.futures import ThreadPoolExecutor
import time
import pytest

from backend.database import init_db
from backend.routing.availability import RouteAvailability
from backend.routing.models import (
    JourneyPreferences,
    RecalculateJourneyRequest,
    RecommendJourneyRequest,
)
from backend.routing.network_loader import (
    RouteInfo,
    StopNode,
    TransferEdge,
    TransitNetwork,
    TripSchedule,
    parse_gtfs_time_secs,
)
from backend.routing.opportunistic import OpportunisticJourneyEngine
from backend.routing.raptor import run_raptor


@pytest.fixture(autouse=True)
def _ensure_db_tables():
    init_db()


def _build_downstream_comparison_network() -> TransitNetwork:
    """
    S0 -> S1 -> S2 on R1:
      - T_SLOW: S0@08:00 -> S1@08:10 -> S2@08:30
      - T_FAST_DOWNSTREAM: S0@07:45 -> S1@08:03 -> S2@08:15
    Passenger arrives at S1 from feeder R_FEED (S_START@07:50 -> S1@07:58) and can board T_FAST_DOWNSTREAM at 08:03!
    """
    net = TransitNetwork(is_available=True, provenance="SIMULATED", walking_graph_imported=False)
    for sid, lat, lon in [
        ("S_START", 26.830, 80.920),
        ("S0", 26.832, 80.922),
        ("S1", 26.842, 80.933),
        ("S2", 26.853, 80.945),
    ]:
        net.stops[sid] = StopNode(stop_id=sid, stop_name=sid, latitude=lat, longitude=lon, provenance="SIMULATED")

    net.routes["R1"] = RouteInfo(route_id="R1", route_name="Route 1", mode="BUS", provenance="SIMULATED")
    net.routes["R_FEED"] = RouteInfo(route_id="R_FEED", route_name="Feeder", mode="BUS", provenance="SIMULATED")

    t_slow = TripSchedule(
        trip_id="T_SLOW",
        route_id="R1",
        mode="BUS",
        direction_id=0,
        wheelchair_accessible=False,
        provenance="SIMULATED",
        stop_times=[
            ("S0", parse_gtfs_time_secs("08:00"), parse_gtfs_time_secs("08:00"), 1),
            ("S1", parse_gtfs_time_secs("08:10"), parse_gtfs_time_secs("08:10"), 2),
            ("S2", parse_gtfs_time_secs("08:30"), parse_gtfs_time_secs("08:30"), 3),
        ],
    )
    t_fast = TripSchedule(
        trip_id="T_FAST_DOWNSTREAM",
        route_id="R1",
        mode="BUS",
        direction_id=0,
        wheelchair_accessible=False,
        provenance="SIMULATED",
        stop_times=[
            ("S0", parse_gtfs_time_secs("07:45"), parse_gtfs_time_secs("07:45"), 1),
            ("S1", parse_gtfs_time_secs("08:03"), parse_gtfs_time_secs("08:03"), 2),
            ("S2", parse_gtfs_time_secs("08:15"), parse_gtfs_time_secs("08:15"), 3),
        ],
    )
    t_feed = TripSchedule(
        trip_id="T_FEED",
        route_id="R_FEED",
        mode="BUS",
        direction_id=0,
        wheelchair_accessible=False,
        provenance="SIMULATED",
        stop_times=[
            ("S_START", parse_gtfs_time_secs("07:50"), parse_gtfs_time_secs("07:50"), 1),
            ("S1", parse_gtfs_time_secs("07:58"), parse_gtfs_time_secs("07:58"), 2),
        ],
    )
    net.trips = {"T_SLOW": t_slow, "T_FAST_DOWNSTREAM": t_fast, "T_FEED": t_feed}
    net.route_trips = {"R1": [t_fast, t_slow], "R_FEED": [t_feed]}
    net.routes_at_stop = {
        "S_START": ["R_FEED"],
        "S0": ["R1"],
        "S1": ["R1", "R_FEED"],
        "S2": ["R1"],
    }
    return net


def test_raptor_downstream_trip_comparison_catches_earlier_trip():
    net = _build_downstream_comparison_network()
    avail = {
        "R1": RouteAvailability(route_id="R1", availability="AVAILABLE"),
        "R_FEED": RouteAvailability(route_id="R_FEED", availability="AVAILABLE"),
    }
    # Passenger can walk 0m to S0 (boards T_SLOW at 08:00 -> S1@08:10) OR take T_FEED from S_START (arrives S1@07:58, +2m transfer = 08:00 -> catches T_FAST_DOWNSTREAM@08:03 -> S2@08:15!)
    cands = run_raptor(
        net=net,
        origin_stops=[(net.stops["S0"], 0.0, 0), (net.stops["S_START"], 0.0, 0)],
        dest_stops=[(net.stops["S2"], 0.0, 0)],
        departure_secs=parse_gtfs_time_secs("07:50"),
        prefs=JourneyPreferences(max_walking_distance_m=800.0, max_transfers=2),
        availability_map=avail,
        origin_label="Origin",
        dest_label="S2",
    )
    assert any(
        any(l.trip_id == "T_FAST_DOWNSTREAM" for l in c.transport_legs)
        for c in cands
    )
    fastest = min(cands, key=lambda c: c.estimated_arrival_time)
    assert fastest.estimated_arrival_time == "08:15"


def _build_cumulative_walk_network(transfer_dist_m: float) -> TransitNetwork:
    net = TransitNetwork(is_available=True, provenance="SIMULATED", walking_graph_imported=False)
    for sid, lat, lon in [
        ("A", 26.830, 80.920),
        ("B", 26.835, 80.925),
        ("C", 26.838, 80.928),
        ("D", 26.850, 80.940),
    ]:
        net.stops[sid] = StopNode(stop_id=sid, stop_name=sid, latitude=lat, longitude=lon, provenance="SIMULATED")
    net.routes["RB1"] = RouteInfo(route_id="RB1", route_name="RB1", mode="BUS", provenance="SIMULATED")
    net.routes["RB2"] = RouteInfo(route_id="RB2", route_name="RB2", mode="BUS", provenance="SIMULATED")
    t1 = TripSchedule(
        trip_id="T1", route_id="RB1", mode="BUS", direction_id=0, wheelchair_accessible=False, provenance="SIMULATED",
        stop_times=[("A", 28800, 28800, 1), ("B", 29100, 29100, 2)],
    )
    t2 = TripSchedule(
        trip_id="T2", route_id="RB2", mode="BUS", direction_id=0, wheelchair_accessible=False, provenance="SIMULATED",
        stop_times=[("C", 29700, 29700, 1), ("D", 30300, 30300, 2)],
    )
    net.trips = {"T1": t1, "T2": t2}
    net.route_trips = {"RB1": [t1], "RB2": [t2]}
    net.routes_at_stop = {"A": ["RB1"], "B": ["RB1"], "C": ["RB2"], "D": ["RB2"]}
    net.transfers_from = {
        "B": [TransferEdge(from_stop_id="B", to_stop_id="C", distance_m=transfer_dist_m, walk_seconds=int(transfer_dist_m / 1.25), min_transfer_seconds=120)]
    }
    return net


def test_cumulative_walking_limit_strictly_enforced():
    avail = {
        "RB1": RouteAvailability(route_id="RB1", availability="AVAILABLE"),
        "RB2": RouteAvailability(route_id="RB2", availability="AVAILABLE"),
    }
    # 1. Access 300m + transfer 300m + egress 300m = 900m > 800m -> REJECTED
    net_over = _build_cumulative_walk_network(300.0)
    res_over = run_raptor(
        net=net_over,
        origin_stops=[(net_over.stops["A"], 300.0, 240)],
        dest_stops=[(net_over.stops["D"], 300.0, 240)],
        departure_secs=28500,
        prefs=JourneyPreferences(max_walking_distance_m=800.0, max_transfers=2),
        availability_map=avail,
        origin_label="Origin",
        dest_label="Dest",
    )
    assert res_over == []

    # 2. Access 200m + transfer 250m + egress 300m = 750m <= 800m -> ACCEPTED
    net_ok = _build_cumulative_walk_network(250.0)
    res_ok = run_raptor(
        net=net_ok,
        origin_stops=[(net_ok.stops["A"], 200.0, 160)],
        dest_stops=[(net_ok.stops["D"], 300.0, 240)],
        departure_secs=28500,
        prefs=JourneyPreferences(max_walking_distance_m=800.0, max_transfers=2),
        availability_map=avail,
        origin_label="Origin",
        dest_label="Dest",
    )
    assert len(res_ok) == 1
    assert res_ok[0].walking_distance_meters == 750.0
    walk_sum = round(sum(l.distance_meters for l in res_ok[0].transport_legs if l.mode == "WALK"), 1)
    assert walk_sum == 750.0

    # 3. Exceeding by 1m (801m > 800m) -> REJECTED
    net_801 = _build_cumulative_walk_network(301.0)
    res_801 = run_raptor(
        net=net_801,
        origin_stops=[(net_801.stops["A"], 250.0, 200)],
        dest_stops=[(net_801.stops["D"], 250.0, 200)],
        departure_secs=28500,
        prefs=JourneyPreferences(max_walking_distance_m=800.0, max_transfers=2),
        availability_map=avail,
        origin_label="Origin",
        dest_label="Dest",
    )
    assert res_801 == []


def test_original_journey_snapshot_immutable_and_reason_codes_accurate():
    eng = OpportunisticJourneyEngine()
    init = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Munshi Pulia",
            departure_time="08:00",
            scenario="normal",
        )
    )
    assert init.journey_id is not None
    assert init.recommended_journey is not None
    orig_snapshot_dump = init.recommended_journey.model_dump()

    # 1. normal -> service_disruption
    r1 = eng.recalculate(RecalculateJourneyRequest(journey_id=init.journey_id, scenario="service_disruption"))
    assert r1 is not None
    assert r1.recommendation_changed is True
    assert r1.reason_code == "PREVIOUS_SERVICE_UNAVAILABLE"
    assert r1.original_journey is not None
    assert r1.original_journey.model_dump() == orig_snapshot_dump

    # 2. service_disruption -> high_demand (must compare against immutable original, never say "due to available status")
    r2 = eng.recalculate(RecalculateJourneyRequest(journey_id=init.journey_id, scenario="high_demand"))
    assert r2 is not None
    assert "due to available status" not in r2.reason.lower()
    assert r2.original_journey is not None
    assert r2.original_journey.model_dump() == orig_snapshot_dump

    # 3. normal -> bus_delay -> normal (returns to optimal original baseline)
    r3 = eng.recalculate(RecalculateJourneyRequest(journey_id=init.journey_id, scenario="normal"))
    assert r3 is not None
    assert r3.recommendation_changed is False
    assert r3.reason_code == "NO_MATERIAL_IMPROVEMENT"
    assert eng.get_original_journey(init.journey_id).recommended_journey.model_dump() == orig_snapshot_dump


def test_bug001_identical_origin_destination_cases():
    """BUG-001: Identical stop IDs, normalized names, or coordinates return ALREADY_AT_DESTINATION."""
    eng = OpportunisticJourneyEngine()

    # 1. Identical stop IDs
    r_id = eng.recommend(RecommendJourneyRequest(origin="ST-101-1", destination="ST-101-1"))
    assert r_id.availability == "AVAILABLE"
    assert r_id.recommended_journey is not None
    assert r_id.recommended_journey.total_duration_minutes == 0.0
    assert r_id.recommended_journey.walking_distance_meters == 0.0
    assert r_id.recommended_journey.transfer_count == 0
    assert r_id.recommended_journey.transport_legs == []
    assert any("ALREADY_AT_DESTINATION" in e for e in r_id.recommended_journey.explanations)

    # 2. Identical normalized stop names
    r_norm = eng.recommend(RecommendJourneyRequest(origin="Charbagh Station", destination="  charbagh   station "))
    assert r_norm.availability == "AVAILABLE"
    assert r_norm.recommended_journey is not None
    assert r_norm.recommended_journey.total_duration_minutes == 0.0
    assert r_norm.recommended_journey.transfer_count == 0
    assert r_norm.recommended_journey.transport_legs == []

    # 3. Different aliases/coordinates resolving to the same stop (Charbagh Station -> Charbagh coords)
    charbagh_stop = r_norm.recommended_journey.boarding_stops[0]
    r_alias = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination_lat=charbagh_stop.latitude,
            destination_lon=charbagh_stop.longitude,
        )
    )
    assert r_alias.availability == "AVAILABLE"
    assert r_alias.recommended_journey is not None
    assert r_alias.recommended_journey.total_duration_minutes == 0.0
    assert r_alias.recommended_journey.transport_legs == []

    # 4. Different stops must NOT be treated as identical
    r_diff = eng.recommend(RecommendJourneyRequest(origin="Charbagh Station", destination="Hazratganj Metro"))
    assert r_diff.availability == "AVAILABLE"
    assert r_diff.recommended_journey is not None
    assert r_diff.recommended_journey.total_duration_minutes > 0.0
    assert len(r_diff.recommended_journey.transport_legs) >= 1

    # 5. Invalid or unresolved stops
    r_invalid = eng.recommend(RecommendJourneyRequest(origin="NonExistentStopXYZ", destination="Charbagh Station"))
    assert r_invalid.availability == "UNAVAILABLE"
    assert r_invalid.recommended_journey is None

    # 6. Missing origin or destination
    r_missing = eng.recommend(RecommendJourneyRequest(origin="", destination="Charbagh Station"))
    assert r_missing.availability == "UNAVAILABLE"
    assert r_missing.recommended_journey is None


def test_bug002_journey_store_concurrency_snapshot_isolation_and_ttl():
    """BUG-002: Thread-safe recalculation, defensive snapshot copies, and TTL expiration."""
    eng = OpportunisticJourneyEngine(session_ttl_seconds=0.35)
    init = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Hazratganj",
            departure_time="08:00",
            scenario="normal",
        )
    )
    assert init.journey_id is not None
    assert init.recommended_journey is not None
    orig_dur = init.recommended_journey.total_duration_minutes

    # Caller mutates returned object; stored snapshot must remain untouched
    init.recommended_journey.total_duration_minutes = 9999.0
    fetched_orig = eng.get_original_journey(init.journey_id)
    assert fetched_orig is not None
    assert fetched_orig.recommended_journey is not None
    assert fetched_orig.recommended_journey.total_duration_minutes == orig_dur

    # Concurrent recalculations across threads must not corrupt original or raise
    scenarios = ["bus_delay", "service_disruption", "high_demand", "normal"] * 3
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(
                lambda sc: eng.recalculate(RecalculateJourneyRequest(journey_id=init.journey_id, scenario=sc)),
                scenarios,
            )
        )
    assert all(r is not None and r.recalculated for r in results)
    assert all(
        r.original_journey is not None and r.original_journey.total_duration_minutes == orig_dur
        for r in results
    )

    # Wait past TTL and verify explicit expiration handling
    time.sleep(0.45)
    assert eng.get_journey(init.journey_id) is None
    assert eng.get_original_journey(init.journey_id) is None
    assert eng.recalculate(RecalculateJourneyRequest(journey_id=init.journey_id, scenario="normal")) is None


def test_bug004_bidirectional_gtfs_fixture_and_return_journeys():
    """BUG-004: GTFS dev fixture supports valid direction_id=1 return trips and bidirectional routing."""
    import csv
    from collections import defaultdict

    with open("backend/ml/data/gtfs_dev_fixture/trips.txt", newline="", encoding="utf-8") as f:
        trips = list(csv.DictReader(f))
    with open("backend/ml/data/gtfs_dev_fixture/stop_times.txt", newline="", encoding="utf-8") as f:
        stop_times = list(csv.DictReader(f))
    service_ids = {"SIMULATED_DAILY"}

    trip_ids = [t["trip_id"] for t in trips]
    assert len(trip_ids) == len(set(trip_ids)), "Duplicate trip_ids in GTFS fixture"
    dirs_by_route = defaultdict(set)
    for t in trips:
        assert t["service_id"] in service_ids
        dirs_by_route[t["route_id"]].add(t["direction_id"])
    for rid, dirs in dirs_by_route.items():
        assert dirs == {"0", "1"}, f"Route {rid} missing bidirectional trips: {dirs}"

    st_by_trip = defaultdict(list)
    for row in stop_times:
        st_by_trip[row["trip_id"]].append(row)
    for tid in trip_ids:
        seq = sorted(st_by_trip[tid], key=lambda r: int(r["stop_sequence"]))
        assert [int(r["stop_sequence"]) for r in seq] == list(range(1, len(seq) + 1))
        for i in range(len(seq) - 1):
            assert parse_gtfs_time_secs(seq[i]["departure_time"]) <= parse_gtfs_time_secs(seq[i + 1]["arrival_time"])

    eng = OpportunisticJourneyEngine()
    # Outbound: CCS Airport Metro -> Ekana Stadium
    fwd = eng.recommend(
        RecommendJourneyRequest(
            origin="CCS Airport Metro",
            destination="Ekana Stadium",
            departure_time="08:00",
        )
    )
    assert fwd.availability == "AVAILABLE"
    assert fwd.recommended_journey is not None
    assert len(fwd.recommended_journey.transport_legs) >= 1

    # Return: Ekana Stadium -> CCS Airport Metro (requires direction_id=1 bus + metro)
    rev = eng.recommend(
        RecommendJourneyRequest(
            origin="Ekana Stadium",
            destination="CCS Airport Metro",
            departure_time="08:00",
        )
    )
    assert rev.availability == "AVAILABLE"
    assert rev.recommended_journey is not None
    assert len(rev.recommended_journey.transport_legs) >= 1
    assert rev.recommended_journey.boarding_stops[0].stop_name == "Ekana Stadium"
    assert rev.recommended_journey.alighting_stops[-1].stop_name == "CCS Airport Metro"

    # Direct reverse bus: Munshi Pulia -> Charbagh Station
    rev_bus = eng.recommend(
        RecommendJourneyRequest(
            origin="Munshi Pulia",
            destination="Charbagh Station",
            departure_time="08:00",
        )
    )
    assert rev_bus.availability == "AVAILABLE"
    assert rev_bus.recommended_journey is not None
    assert rev_bus.recommended_journey.transfer_count == 0


def test_official_lctsl_static_reference_and_bidirectional_lctsl_101():
    """Verify official LCTSL static references (citybus.upgov.net & lctsl.co.in) and bidirectional LCTSL-101."""
    import csv

    with open("backend/ml/data/normalized/official_timetable_routes.csv", newline="", encoding="utf-8") as f:
        tt_rows = list(csv.DictReader(f))
    assert len(tt_rows) == 22
    for row in tt_rows:
        assert row["provenance"] == "OFFICIAL_STATIC"
        assert row["source_url"] == "https://citybus.upgov.net/time-table"
        assert row["up_first_departure"] and row["up_last_departure"]
        assert row["down_first_departure"] and row["down_last_departure"]

    with open("backend/ml/data/normalized/lctsl_routes_page.csv", newline="", encoding="utf-8") as f:
        lctsl_rows = list(csv.DictReader(f))
    assert len(lctsl_rows) == 8
    for row in lctsl_rows:
        assert row["provenance"] == "OFFICIAL_STATIC"
        assert row["source_url"] == "http://lctsl.co.in/en/page/routes"

    # Official Route 101 operates both UP & DOWN; verify LCTSL-101 is routable in both directions
    eng = OpportunisticJourneyEngine()
    up_101 = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Bus Station",
            destination="Dayal Institute / BBD",
            departure_time="08:00",
        )
    )
    assert up_101.availability == "AVAILABLE"
    assert up_101.recommended_journey is not None
    assert up_101.recommended_journey.transfer_count == 0

    down_101 = eng.recommend(
        RecommendJourneyRequest(
            origin="Dayal Institute / BBD",
            destination="Charbagh Bus Station",
            departure_time="08:00",
        )
    )
    assert down_101.availability == "AVAILABLE"
    assert down_101.recommended_journey is not None
    assert down_101.recommended_journey.transfer_count == 0
