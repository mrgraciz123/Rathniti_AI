"""
M3 Walking Network — Transit stop footpath connector.

Provides utilities to:
  1. Snap a transit stop to the nearest walking graph node.
  2. Compute walking access from origin coordinates to a set of stops.
  3. Compute walking egress from a stop to a destination.
  4. Enumerate stop-to-stop transfer footpaths within a radius.
  5. Identify bus-to-metro interchange footpaths.

Independence guarantee:
  Reads M1/M2 transit stop tables (transit_stops) for stop coordinates.
  Does NOT trigger transit routing or modify transit tables.
  All footpaths use real graph-distance — never straight-line substitutes.
"""

import math
from typing import List, Dict, Optional, Any

from backend.database import SessionLocal
from backend.transit_data.models import TransitStopDB
from backend.walking.graph import WalkingGraph, haversine_m, walking_registry
from backend.walking.constants import (
    DEFAULT_MAX_SNAP_DISTANCE_M,
    DEFAULT_MAX_WALK_DISTANCE_M,
    DEFAULT_WALKING_SPEED_MPS,
)
from backend.walking.models import WalkingRouteResult, NearestNodeResult


def get_transit_stop_coords(dataset_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Returns all transit stops from the M1/M2 transit_stops table (production only).
    If dataset_id is specified, filters to that GTFS dataset.
    """
    db = SessionLocal()
    try:
        query = db.query(TransitStopDB)
        if dataset_id:
            query = query.filter(TransitStopDB.dataset_id == dataset_id)
        stops = query.all()
        return [
            {
                "stop_id": s.stop_id,
                "stop_name": s.stop_name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "stop_type": s.stop_type,
                "agency_id": s.agency_id,
                "is_simulated": s.is_simulated,
                "source_type": s.source_type,
                "transit_dataset_id": s.dataset_id,
            }
            for s in stops
            if not s.is_simulated  # Never expose simulated demo stops in production footpaths
        ]
    finally:
        db.close()


def snap_stop_to_graph(
    stop_lat: float,
    stop_lon: float,
    graph: WalkingGraph,
    max_snap_distance_m: float = DEFAULT_MAX_SNAP_DISTANCE_M,
) -> NearestNodeResult:
    """
    Finds the nearest walking graph node to a transit stop.
    Returns NearestNodeResult with snapped=False if beyond max_snap_distance_m.
    Proximity alone does NOT imply a usable walking connection — only a graph path does.
    """
    return graph.find_nearest_node(stop_lat, stop_lon, max_snap_distance_m)


def compute_access_footpaths(
    origin_lat: float,
    origin_lon: float,
    candidate_stops: List[Dict[str, Any]],
    graph: WalkingGraph,
    max_walk_distance_m: float = DEFAULT_MAX_WALK_DISTANCE_M,
    max_snap_distance_m: float = DEFAULT_MAX_SNAP_DISTANCE_M,
    walking_speed_mps: float = DEFAULT_WALKING_SPEED_MPS,
) -> List[Dict[str, Any]]:
    """
    Returns walking routes from origin to each candidate stop.
    Only stops reachable by an actual graph path within max_walk_distance_m are returned.
    Stops that are disconnected from the origin node are excluded — not substituted with straight-line.
    """
    results = []
    for stop in candidate_stops:
        route = graph.route(
            origin_lat, origin_lon,
            stop["latitude"], stop["longitude"],
            walking_speed_mps=walking_speed_mps,
            max_snap_distance_m=max_snap_distance_m,
        )
        if route.found and route.total_distance_m <= max_walk_distance_m:
            results.append({
                "stop_id": stop["stop_id"],
                "stop_name": stop["stop_name"],
                "agency_id": stop["agency_id"],
                "stop_type": stop["stop_type"],
                "total_distance_m": route.total_distance_m,
                "total_duration_secs": route.total_duration_secs,
                "total_duration_min": route.total_duration_min,
                "route": route,
            })
    results.sort(key=lambda r: r["total_distance_m"])
    return results


def compute_transfer_footpaths(
    stops: List[Dict[str, Any]],
    graph: WalkingGraph,
    max_walk_distance_m: float = 500.0,
    max_snap_distance_m: float = DEFAULT_MAX_SNAP_DISTANCE_M,
    walking_speed_mps: float = DEFAULT_WALKING_SPEED_MPS,
) -> List[Dict[str, Any]]:
    """
    Computes stop-to-stop transfer footpaths between all pairs of transit stops.
    Only pairs connected by an actual walking graph path within max_walk_distance_m are returned.
    Mixed bus-and-metro pairs are explicitly flagged for interchange identification.
    
    NOTE: Proximity alone does NOT create a transfer.  Every returned pair has a verified
    graph-distance path.
    """
    transfers = []
    # Precompute: filter to stops where snap succeeds
    snappable = []
    for s in stops:
        snap = graph.find_nearest_node(s["latitude"], s["longitude"], max_snap_distance_m)
        if snap.snapped:
            snappable.append({**s, "_snap": snap})

    for i, from_stop in enumerate(snappable):
        for j, to_stop in enumerate(snappable):
            if i == j:
                continue
            # Quick Haversine pre-filter to avoid routing every pair
            straight_dist = haversine_m(
                from_stop["latitude"], from_stop["longitude"],
                to_stop["latitude"], to_stop["longitude"],
            )
            if straight_dist > max_walk_distance_m * 2.0:
                continue  # definitely too far even with detours

            route = graph.route(
                from_stop["latitude"], from_stop["longitude"],
                to_stop["latitude"], to_stop["longitude"],
                walking_speed_mps=walking_speed_mps,
                max_snap_distance_m=max_snap_distance_m,
            )
            if not route.found or route.total_distance_m > max_walk_distance_m:
                continue

            is_interchange = from_stop.get("agency_id") != to_stop.get("agency_id")
            transfers.append({
                "from_stop_id": from_stop["stop_id"],
                "from_stop_name": from_stop["stop_name"],
                "to_stop_id": to_stop["stop_id"],
                "to_stop_name": to_stop["stop_name"],
                "from_agency": from_stop.get("agency_id"),
                "to_agency": to_stop.get("agency_id"),
                "is_interchange": is_interchange,
                "total_distance_m": route.total_distance_m,
                "total_duration_secs": route.total_duration_secs,
                "total_duration_min": route.total_duration_min,
                "route": route,
            })

    return transfers
