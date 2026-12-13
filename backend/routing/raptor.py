"""
Round-Based Public Transit Routing (RAPTOR) Engine for Rathniti AI.

Computes multimodal (Bus + Metro + Walking) journeys over the active TransitNetwork,
respecting availability states, walking distance limits, transfer limits, and
accessibility preferences.
"""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple
import uuid

from backend.routing.availability import RouteAvailability
from backend.routing.models import (
    AvailabilityState,
    JourneyCandidate,
    JourneyLeg,
    JourneyPreferences,
    JourneyStopRef,
    ProvenanceLabel,
)
from backend.routing.network_loader import (
    StopNode,
    TransitNetwork,
    TripSchedule,
    WALKING_SPEED_MPS,
    format_secs_hhmm,
    haversine_m,
)


INF_TIME = 10**9


@dataclass
class _Label:
    arrival_secs: int
    prev_stop_id: Optional[str]
    trip: Optional[TripSchedule]
    board_stop_id: Optional[str]
    board_secs: int
    alight_secs: int
    walk_from_stop_id: Optional[str]
    walk_distance_m: float
    walk_seconds: int
    cum_walk_m: float
    delay_seconds: int
    leg_availability: AvailabilityState


def resolve_stops(
    net: TransitNetwork,
    query: Optional[str],
    lat: Optional[float],
    lon: Optional[float],
    max_walk_m: float,
) -> List[Tuple[StopNode, float, int]]:
    """
    Resolves an origin or destination to candidate stops with (stop, walk_distance_m, walk_seconds).
    Never matches empty strings.
    """
    if lat is not None and lon is not None:
        matches: List[Tuple[StopNode, float, int]] = []
        for s in net.stops.values():
            d = haversine_m(lat, lon, s.latitude, s.longitude)
            if d <= max_walk_m:
                matches.append((s, round(d, 1), max(0, int(math.ceil(d / WALKING_SPEED_MPS)))))
        matches.sort(key=lambda x: x[1])
        return matches

    q = " ".join((query or "").split()).lower()
    if not q:
        return []

    # Exact stop_id or stop_name match first
    exact = [
        s for s in net.stops.values()
        if s.stop_id.lower() == q or s.stop_name.lower() == q
    ]
    if exact:
        anchor = exact[0]
        nearby = [(anchor, 0.0, 0)]
        for s in net.stops.values():
            if s.stop_id == anchor.stop_id:
                continue
            d = haversine_m(anchor.latitude, anchor.longitude, s.latitude, s.longitude)
            if d <= min(max_walk_m, 450.0):
                nearby.append((s, round(d, 1), max(30, int(math.ceil(d / WALKING_SPEED_MPS)))))
        return nearby

    # Substring match
    sub = [
        s for s in net.stops.values()
        if q in s.stop_name.lower() or q in s.stop_id.lower()
    ]
    if not sub:
        return []
    anchor = sub[0]
    nearby = [(anchor, 0.0, 0)]
    for s in net.stops.values():
        if s.stop_id == anchor.stop_id:
            continue
        d = haversine_m(anchor.latitude, anchor.longitude, s.latitude, s.longitude)
        if d <= min(max_walk_m, 450.0):
            nearby.append((s, round(d, 1), max(30, int(math.ceil(d / WALKING_SPEED_MPS)))))
    return nearby


def _worst_availability(states: List[AvailabilityState]) -> AvailabilityState:
    order = ["UNAVAILABLE", "UNKNOWN", "DELAYED", "LIMITED_CAPACITY", "AVAILABLE"]
    for st in order:
        if st in states:
            return st  # type: ignore[return-value]
    return "UNKNOWN"


def run_raptor(
    net: TransitNetwork,
    origin_stops: List[Tuple[StopNode, float, int]],
    dest_stops: List[Tuple[StopNode, float, int]],
    departure_secs: int,
    prefs: JourneyPreferences,
    availability_map: Dict[str, RouteAvailability],
    origin_label: str,
    dest_label: str,
    blocked_routes: Optional[set[str]] = None,
    forced_origin_stop_id: Optional[str] = None,
    origin_coords: Optional[Tuple[float, float]] = None,
    dest_coords: Optional[Tuple[float, float]] = None,
) -> List[JourneyCandidate]:
    """
    Executes Round-Based Public Transit Routing (RAPTOR) across rounds 1..(max_transfers + 1).
    Returns feasible JourneyCandidate itineraries.
    """
    if not net.is_available or not origin_stops or not dest_stops:
        return []

    blocked = blocked_routes or set()
    allowed_modes = set(prefs.allowed_modes)
    max_rounds = prefs.max_transfers + 1

    # Filter origin stops if forced (used for opportunistic alternative boarding comparison)
    start_stops = (
        [item for item in origin_stops if item[0].stop_id == forced_origin_stop_id]
        if forced_origin_stop_id
        else origin_stops
    )
    if not start_stops:
        return []

    dest_map = {s.stop_id: (s, dist_m, walk_s) for s, dist_m, walk_s in dest_stops}

    # rounds[k][stop_id] -> _Label
    rounds: List[Dict[str, _Label]] = [{} for _ in range(max_rounds + 1)]
    best_arr: Dict[str, int] = {sid: INF_TIME for sid in net.stops}
    marked_stops: set[str] = set()

    for stop, dist_m, walk_s in start_stops:
        if prefs.accessibility_required and not stop.wheelchair_accessible:
            continue
        if dist_m > prefs.max_walking_distance_m:
            continue
        arr = departure_secs + walk_s
        rounds[0][stop.stop_id] = _Label(
            arrival_secs=arr,
            prev_stop_id=None,
            trip=None,
            board_stop_id=None,
            board_secs=departure_secs,
            alight_secs=arr,
            walk_from_stop_id=None,
            walk_distance_m=dist_m,
            walk_seconds=walk_s,
            cum_walk_m=dist_m,
            delay_seconds=0,
            leg_availability="AVAILABLE",
        )
        best_arr[stop.stop_id] = arr
        marked_stops.add(stop.stop_id)

    for k in range(1, max_rounds + 1):
        if not marked_stops:
            break
        rounds[k] = {}
        # Group marked stops by route
        routes_to_scan: set[str] = set()
        for sid in marked_stops:
            for rid in net.routes_at_stop.get(sid, []):
                routes_to_scan.add(rid)

        newly_marked: set[str] = set()

        for rid in sorted(routes_to_scan):
            if rid in blocked:
                continue
            r_info = net.routes.get(rid)
            if not r_info or r_info.mode not in allowed_modes:
                continue
            avail = availability_map.get(rid)
            # Critical rule: UNAVAILABLE and UNKNOWN services cannot be used for feasible trips
            if not avail or avail.availability in {"UNAVAILABLE", "UNKNOWN"}:
                continue

            trips_for_route = net.route_trips.get(rid, [])
            by_dir: Dict[int, List[TripSchedule]] = {}
            for t in trips_for_route:
                if prefs.accessibility_required and not t.wheelchair_accessible:
                    continue
                by_dir.setdefault(t.direction_id, []).append(t)

            for direction, dir_trips in by_dir.items():
                if not dir_trips:
                    continue
                template_stops = [st[0] for st in dir_trips[0].stop_times]
                active_trip: Optional[TripSchedule] = None
                board_stop_id: Optional[str] = None
                board_time: int = INF_TIME
                board_cum_walk_m: float = 0.0

                for idx, sid in enumerate(template_stops):
                    # Relax alighting from active_trip at sid
                    if active_trip is not None and idx < len(active_trip.stop_times):
                        st_sid, sched_arr, _, _ = active_trip.stop_times[idx]
                        if st_sid == sid:
                            eff_arr = sched_arr + avail.delay_seconds
                            existing_k = rounds[k].get(sid)
                            existing_arr = existing_k.arrival_secs if existing_k else INF_TIME
                            if eff_arr < best_arr[sid] and eff_arr < existing_arr:
                                rounds[k][sid] = _Label(
                                    arrival_secs=eff_arr,
                                    prev_stop_id=board_stop_id,
                                    trip=active_trip,
                                    board_stop_id=board_stop_id,
                                    board_secs=board_time,
                                    alight_secs=eff_arr,
                                    walk_from_stop_id=None,
                                    walk_distance_m=0.0,
                                    walk_seconds=0,
                                    cum_walk_m=board_cum_walk_m,
                                    delay_seconds=avail.delay_seconds,
                                    leg_availability=avail.availability,
                                )
                                best_arr[sid] = eff_arr
                                newly_marked.add(sid)

                    # Compare candidate departure at THIS stop (sid) against active_trip's departure at THIS stop
                    prev_label = rounds[k - 1].get(sid)
                    if prev_label is not None:
                        min_board = prev_label.arrival_secs + (120 if k > 1 else 0)
                        active_dep_at_sid = INF_TIME
                        if active_trip is not None and idx < len(active_trip.stop_times):
                            a_sid, _, a_sched_dep, _ = active_trip.stop_times[idx]
                            if a_sid == sid:
                                active_dep_at_sid = a_sched_dep + avail.delay_seconds

                        best_cand_trip: Optional[TripSchedule] = None
                        best_cand_dep: int = active_dep_at_sid
                        for cand_trip in dir_trips:
                            if idx >= len(cand_trip.stop_times):
                                continue
                            c_sid, _, sched_dep, _ = cand_trip.stop_times[idx]
                            if c_sid != sid:
                                continue
                            eff_dep = sched_dep + avail.delay_seconds
                            if eff_dep >= min_board and eff_dep < best_cand_dep:
                                best_cand_trip = cand_trip
                                best_cand_dep = eff_dep

                        if best_cand_trip is not None:
                            active_trip = best_cand_trip
                            board_stop_id = sid
                            board_time = best_cand_dep
                            board_cum_walk_m = prev_label.cum_walk_m

        # Transfer footpaths from newly_marked stops (strictly enforcing cumulative walking limit)
        if "WALK" in allowed_modes:
            for sid in list(newly_marked):
                lbl = rounds[k].get(sid)
                if not lbl:
                    continue
                for tr in net.transfers_from.get(sid, []):
                    to_stop = net.stops.get(tr.to_stop_id)
                    if not to_stop:
                        continue
                    if prefs.accessibility_required and not to_stop.wheelchair_accessible:
                        continue
                    next_walk_m = lbl.cum_walk_m + tr.distance_m
                    if next_walk_m > prefs.max_walking_distance_m:
                        continue
                    arr_after_walk = lbl.arrival_secs + tr.walk_seconds
                    if arr_after_walk < best_arr[tr.to_stop_id]:
                        rounds[k][tr.to_stop_id] = _Label(
                            arrival_secs=arr_after_walk,
                            prev_stop_id=sid,
                            trip=None,
                            board_stop_id=None,
                            board_secs=lbl.arrival_secs,
                            alight_secs=arr_after_walk,
                            walk_from_stop_id=sid,
                            walk_distance_m=tr.distance_m,
                            walk_seconds=tr.walk_seconds,
                            cum_walk_m=next_walk_m,
                            delay_seconds=0,
                            leg_availability="AVAILABLE",
                        )
                        best_arr[tr.to_stop_id] = arr_after_walk
                        newly_marked.add(tr.to_stop_id)

        marked_stops = newly_marked

    # Reconstruct candidate journeys across rounds 1..max_rounds for all dest_stops
    candidates: List[JourneyCandidate] = []
    seen_signatures: set[Tuple[str, ...]] = set()

    for k in range(1, max_rounds + 1):
        for dest_sid, (dest_node, egress_dist_m, egress_walk_s) in dest_map.items():
            if dest_sid not in rounds[k]:
                continue
            legs_rev: List[JourneyLeg] = []
            cur_sid = dest_sid
            cur_k = k
            valid = True
            total_walk_m = egress_dist_m
            total_walk_s = egress_walk_s
            access_walk_m = 0.0
            access_walk_s = 0

            while cur_k >= 0 and cur_sid is not None:
                lbl = rounds[cur_k].get(cur_sid)
                if lbl is None:
                    valid = False
                    break
                if cur_k == 0:
                    access_walk_m = lbl.walk_distance_m
                    access_walk_s = lbl.walk_seconds
                    if access_walk_m > 0:
                        stop_obj = net.stops[cur_sid]
                        o_lat = origin_coords[0] if origin_coords else stop_obj.latitude
                        o_lon = origin_coords[1] if origin_coords else stop_obj.longitude
                        legs_rev.append(
                            JourneyLeg(
                                mode="WALK",
                                route_id=None,
                                route_name=(
                                    "Walk Access"
                                    if net.walking_graph_imported
                                    else "Walk Access (Approximate Straight-Line)"
                                ),
                                boarding_stop=JourneyStopRef(
                                    stop_id="ORIGIN",
                                    stop_name=origin_label,
                                    latitude=o_lat,
                                    longitude=o_lon,
                                ),
                                alighting_stop=JourneyStopRef(
                                    stop_id=stop_obj.stop_id,
                                    stop_name=stop_obj.stop_name,
                                    latitude=stop_obj.latitude,
                                    longitude=stop_obj.longitude,
                                ),
                                departure_time=format_secs_hhmm(departure_secs),
                                arrival_time=format_secs_hhmm(lbl.arrival_secs),
                                expected_duration_minutes=round(access_walk_s / 60.0, 1),
                                distance_meters=round(access_walk_m, 1),
                                availability="AVAILABLE",
                                provenance="SIMULATED" if not net.walking_graph_imported else "PUBLIC_DATA",
                                is_approximate_geometry=not net.walking_graph_imported,
                                path_coords=[[o_lat, o_lon], [stop_obj.latitude, stop_obj.longitude]],
                            )
                        )
                    break

                if lbl.walk_from_stop_id is not None:
                    from_s = net.stops[lbl.walk_from_stop_id]
                    to_s = net.stops[cur_sid]
                    total_walk_m += lbl.walk_distance_m
                    total_walk_s += lbl.walk_seconds
                    legs_rev.append(
                        JourneyLeg(
                            mode="WALK",
                            route_id=None,
                            route_name=(
                                "Transfer Walk"
                                if net.walking_graph_imported
                                else "Transfer Walk (Approximate Straight-Line)"
                            ),
                            boarding_stop=JourneyStopRef(
                                stop_id=from_s.stop_id,
                                stop_name=from_s.stop_name,
                                latitude=from_s.latitude,
                                longitude=from_s.longitude,
                            ),
                            alighting_stop=JourneyStopRef(
                                stop_id=to_s.stop_id,
                                stop_name=to_s.stop_name,
                                latitude=to_s.latitude,
                                longitude=to_s.longitude,
                            ),
                            departure_time=format_secs_hhmm(lbl.board_secs),
                            arrival_time=format_secs_hhmm(lbl.alight_secs),
                            expected_duration_minutes=round(lbl.walk_seconds / 60.0, 1),
                            distance_meters=round(lbl.walk_distance_m, 1),
                            availability="AVAILABLE",
                            provenance="SIMULATED" if not net.walking_graph_imported else "PUBLIC_DATA",
                            is_approximate_geometry=not net.walking_graph_imported,
                            path_coords=[[from_s.latitude, from_s.longitude], [to_s.latitude, to_s.longitude]],
                        )
                    )
                    cur_sid = lbl.walk_from_stop_id
                    continue

                if lbl.trip is not None and lbl.board_stop_id is not None:
                    b_s = net.stops[lbl.board_stop_id]
                    a_s = net.stops[cur_sid]
                    r_info = net.routes[lbl.trip.route_id]
                    avail_info = availability_map.get(lbl.trip.route_id)
                    dist_m = haversine_m(b_s.latitude, b_s.longitude, a_s.latitude, a_s.longitude)
                    # Build stop-sequence coordinates along the trip between boarding and alighting
                    trip_stop_ids = [st[0] for st in lbl.trip.stop_times]
                    try:
                        b_idx = trip_stop_ids.index(lbl.board_stop_id)
                        a_idx = trip_stop_ids.index(cur_sid, b_idx)
                        leg_coords = [
                            [net.stops[sid_i].latitude, net.stops[sid_i].longitude]
                            for sid_i in trip_stop_ids[b_idx : a_idx + 1]
                            if sid_i in net.stops
                        ]
                    except ValueError:
                        leg_coords = [[b_s.latitude, b_s.longitude], [a_s.latitude, a_s.longitude]]
                    legs_rev.append(
                        JourneyLeg(
                            mode=r_info.mode,  # type: ignore[arg-type]
                            route_id=r_info.route_id,
                            route_name=r_info.route_name,
                            trip_id=lbl.trip.trip_id,
                            vehicle_id=avail_info.vehicle_id if avail_info else None,
                            boarding_stop=JourneyStopRef(
                                stop_id=b_s.stop_id,
                                stop_name=b_s.stop_name,
                                latitude=b_s.latitude,
                                longitude=b_s.longitude,
                            ),
                            alighting_stop=JourneyStopRef(
                                stop_id=a_s.stop_id,
                                stop_name=a_s.stop_name,
                                latitude=a_s.latitude,
                                longitude=a_s.longitude,
                            ),
                            departure_time=format_secs_hhmm(lbl.board_secs),
                            arrival_time=format_secs_hhmm(lbl.alight_secs),
                            expected_duration_minutes=round(max(1.0, (lbl.alight_secs - lbl.board_secs) / 60.0), 1),
                            distance_meters=round(dist_m, 1),
                            availability=lbl.leg_availability,
                            estimated_delay_seconds=lbl.delay_seconds,
                            provenance=r_info.provenance,  # type: ignore[arg-type]
                            is_approximate_geometry=False,
                            path_coords=leg_coords,
                        )
                    )
                    cur_sid = lbl.board_stop_id
                    cur_k -= 1
                else:
                    valid = False
                    break

            if not valid or not legs_rev:
                continue

            legs = list(reversed(legs_rev))
            if egress_dist_m > 0:
                d_lat = dest_coords[0] if dest_coords else dest_node.latitude
                d_lon = dest_coords[1] if dest_coords else dest_node.longitude
                legs.append(
                    JourneyLeg(
                        mode="WALK",
                        route_id=None,
                        route_name=(
                            "Walk Egress"
                            if net.walking_graph_imported
                            else "Walk Egress (Approximate Straight-Line)"
                        ),
                        boarding_stop=JourneyStopRef(
                            stop_id=dest_node.stop_id,
                            stop_name=dest_node.stop_name,
                            latitude=dest_node.latitude,
                            longitude=dest_node.longitude,
                        ),
                        alighting_stop=JourneyStopRef(
                            stop_id="DESTINATION",
                            stop_name=dest_label,
                            latitude=d_lat,
                            longitude=d_lon,
                        ),
                        departure_time=legs[-1].arrival_time,
                        arrival_time=format_secs_hhmm(rounds[k][dest_sid].arrival_secs + egress_walk_s),
                        expected_duration_minutes=round(egress_walk_s / 60.0, 1),
                        distance_meters=round(egress_dist_m, 1),
                        availability="AVAILABLE",
                        provenance="SIMULATED" if not net.walking_graph_imported else "PUBLIC_DATA",
                        is_approximate_geometry=not net.walking_graph_imported,
                        path_coords=[[dest_node.latitude, dest_node.longitude], [d_lat, d_lon]],
                    )
                )

            transit_legs = [l for l in legs if l.mode != "WALK"]
            if not transit_legs:
                continue
            exact_walk_m = round(sum(l.distance_meters for l in legs if l.mode == "WALK"), 1)
            if exact_walk_m > prefs.max_walking_distance_m:
                continue

            sig = tuple(f"{l.mode}:{l.route_id}:{l.boarding_stop.stop_id}:{l.alighting_stop.stop_id}" for l in transit_legs)
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)

            final_arr_secs = rounds[k][dest_sid].arrival_secs + egress_walk_s
            total_dur_min = round(max(1.0, (final_arr_secs - departure_secs) / 60.0), 1)
            transit_dur_min = round(sum(l.expected_duration_minutes for l in transit_legs), 1)
            walk_dur_min = round((total_walk_s + access_walk_s) / 60.0, 1)
            wait_dur_min = round(max(0.0, total_dur_min - transit_dur_min - walk_dur_min), 1)

            boarding_stops = [l.boarding_stop for l in transit_legs]
            alighting_stops = [l.alighting_stop for l in transit_legs]
            interchanges = alighting_stops[:-1]
            transfers = max(0, len(transit_legs) - 1)
            if transfers > prefs.max_transfers:
                continue

            overall_avail = _worst_availability([l.availability for l in transit_legs])
            prov: ProvenanceLabel = (
                "SIMULATED"
                if any(l.provenance == "SIMULATED" for l in transit_legs)
                else transit_legs[0].provenance
            )

            candidates.append(
                JourneyCandidate(
                    journey_id=f"jrn-{uuid.uuid4().hex[:10]}",
                    origin=origin_label,
                    destination=dest_label,
                    departure_time=format_secs_hhmm(departure_secs),
                    estimated_arrival_time=format_secs_hhmm(final_arr_secs),
                    total_duration_minutes=total_dur_min,
                    walking_duration_minutes=walk_dur_min,
                    waiting_duration_minutes=wait_dur_min,
                    transit_duration_minutes=transit_dur_min,
                    walking_distance_meters=exact_walk_m,
                    transfer_count=transfers,
                    transport_legs=legs,
                    boarding_stops=boarding_stops,
                    alighting_stops=alighting_stops,
                    interchange_points=interchanges,
                    availability=overall_avail,
                    feasibility_status="FEASIBLE",
                    provenance=prov,
                    is_alternative_boarding=(access_walk_m > 0),
                )
            )

    return candidates
