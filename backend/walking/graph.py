"""
M3 Walking Network — In-memory NetworkX graph, shortest-path router, and node snapping.

The graph is loaded from the SQLite walking_nodes + walking_edges tables and held
in memory as a directed NetworkX DiGraph.  Routing uses bidirectional Dijkstra (A*
with Haversine heuristic for speed) on network distance.

Independence guarantee:
  This module imports only from backend.walking.* and backend.database.
  It does NOT import any transit routing (RAPTOR) or M1/M2 transit data modules.
"""

import math
import heapq
from typing import Dict, List, Optional, Tuple, Any

import networkx as nx

from backend.database import SessionLocal
from backend.walking.constants import (
    EARTH_RADIUS_M,
    DEFAULT_WALKING_SPEED_MPS,
    DEFAULT_MAX_SNAP_DISTANCE_M,
    DEFAULT_MAX_WALK_DISTANCE_M,
    WalkingDataProvenance,
    OSM_LICENSE,
)
from backend.walking.models import (
    WalkingNodeDB,
    WalkingEdgeDB,
    WalkingDatasetDB,
    WalkingEdgeDirection,
    NearestNodeResult,
    WalkingLeg,
    WalkingRouteResult,
)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


class WalkingGraph:
    """
    In-memory directed graph of the pedestrian network for a single dataset.
    Loaded once from the database; call reload() after a new import.
    """

    def __init__(self, dataset_id: str, walking_speed_mps: float = DEFAULT_WALKING_SPEED_MPS):
        self.dataset_id = dataset_id
        self.walking_speed_mps = walking_speed_mps
        # DiGraph where edge weight is distance_m
        self.graph: nx.DiGraph = nx.DiGraph()
        # Node coordinate lookup: {osm_node_id: (lat, lon)}
        self.node_coords: Dict[str, Tuple[float, float]] = {}
        self._loaded = False
        self._total_nodes = 0
        self._total_edges = 0

    def load(self) -> None:
        """Load all nodes and edges for dataset_id from SQLite into the in-memory graph."""
        db = SessionLocal()
        try:
            nodes = db.query(WalkingNodeDB).filter(WalkingNodeDB.dataset_id == self.dataset_id).all()
            edges = db.query(WalkingEdgeDB).filter(WalkingEdgeDB.dataset_id == self.dataset_id).all()

            self.graph = nx.DiGraph()
            self.node_coords = {}

            for n in nodes:
                self.graph.add_node(n.osm_node_id, lat=n.latitude, lon=n.longitude)
                self.node_coords[n.osm_node_id] = (n.latitude, n.longitude)

            for e in edges:
                self.graph.add_edge(
                    e.from_node_id,
                    e.to_node_id,
                    distance_m=e.distance_m,
                    duration_secs=e.duration_secs,
                    highway_tag=e.highway_tag,
                    geometry_json=e.geometry_json,
                    osm_way_id=e.osm_way_id,
                )

            self._total_nodes = len(nodes)
            self._total_edges = len(edges)
            self._loaded = True

        finally:
            db.close()

    def reload(self) -> None:
        self._loaded = False
        self.load()

    def is_loaded(self) -> bool:
        return self._loaded

    # ------------------------------------------------------------------
    # Nearest-node snapping
    # ------------------------------------------------------------------

    def find_nearest_node(
        self,
        lat: float,
        lon: float,
        max_snap_distance_m: float = DEFAULT_MAX_SNAP_DISTANCE_M,
    ) -> NearestNodeResult:
        """
        Returns the nearest graph node to (lat, lon).
        If the nearest node is farther than max_snap_distance_m, snapped=False.
        """
        if not self.node_coords:
            return NearestNodeResult(
                dataset_id=self.dataset_id,
                osm_node_id="",
                latitude=lat,
                longitude=lon,
                snap_distance_m=float("inf"),
                snapped=False,
            )

        best_id = None
        best_dist = float("inf")
        for node_id, (n_lat, n_lon) in self.node_coords.items():
            d = haversine_m(lat, lon, n_lat, n_lon)
            if d < best_dist:
                best_dist = d
                best_id = node_id

        snapped = best_dist <= max_snap_distance_m
        n_lat, n_lon = self.node_coords.get(best_id, (lat, lon))
        return NearestNodeResult(
            dataset_id=self.dataset_id,
            osm_node_id=best_id or "",
            latitude=n_lat,
            longitude=n_lon,
            snap_distance_m=round(best_dist, 2),
            snapped=snapped,
        )

    # ------------------------------------------------------------------
    # Routing (A* with Haversine heuristic)
    # ------------------------------------------------------------------

    def route(
        self,
        origin_lat: float,
        origin_lon: float,
        destination_lat: float,
        destination_lon: float,
        walking_speed_mps: Optional[float] = None,
        max_snap_distance_m: float = DEFAULT_MAX_SNAP_DISTANCE_M,
    ) -> WalkingRouteResult:
        """
        Calculates the shortest pedestrian path between two coordinates.
        Returns actual network distance and walking duration.
        Does NOT use straight-line distance as a substitute.
        Returns error info when the graph is disconnected.
        """
        speed = walking_speed_mps or self.walking_speed_mps

        if not self._loaded:
            return WalkingRouteResult(
                found=False,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[], snap_origin_distance_m=0.0, snap_destination_distance_m=0.0,
                dataset_id=self.dataset_id,
                error="Walking graph not loaded. Import an OSM dataset first.",
            )

        # Snap origin and destination to nearest nodes
        orig_snap = self.find_nearest_node(origin_lat, origin_lon, max_snap_distance_m)
        dest_snap = self.find_nearest_node(destination_lat, destination_lon, max_snap_distance_m)

        if not orig_snap.snapped:
            return WalkingRouteResult(
                found=False,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[], snap_origin_distance_m=orig_snap.snap_distance_m,
                snap_destination_distance_m=0.0,
                dataset_id=self.dataset_id,
                error=f"Origin coordinate is {orig_snap.snap_distance_m:.0f}m from the nearest node "
                      f"(limit: {max_snap_distance_m:.0f}m). No routable network access.",
            )

        if not dest_snap.snapped:
            return WalkingRouteResult(
                found=False,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[], snap_origin_distance_m=orig_snap.snap_distance_m,
                snap_destination_distance_m=dest_snap.snap_distance_m,
                dataset_id=self.dataset_id,
                error=f"Destination coordinate is {dest_snap.snap_distance_m:.0f}m from the nearest node "
                      f"(limit: {max_snap_distance_m:.0f}m). No routable network access.",
            )

        origin_node = orig_snap.osm_node_id
        dest_node = dest_snap.osm_node_id

        if origin_node == dest_node:
            return WalkingRouteResult(
                found=True,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[],
                snap_origin_distance_m=orig_snap.snap_distance_m,
                snap_destination_distance_m=dest_snap.snap_distance_m,
                dataset_id=self.dataset_id,
                attribution=OSM_LICENSE,
            )

        # A* heuristic: Haversine distance from node n to the destination.
        # NetworkX calls heuristic(node, target) — both args must be accepted.
        def heuristic(n: str, _target: str) -> float:
            if n not in self.node_coords:
                return 0.0
            n_lat, n_lon = self.node_coords[n]
            d_lat, d_lon = self.node_coords.get(dest_node, (destination_lat, destination_lon))
            return haversine_m(n_lat, n_lon, d_lat, d_lon)

        try:
            node_path = nx.astar_path(
                self.graph,
                origin_node,
                dest_node,
                heuristic=heuristic,
                weight="distance_m",
            )
        except nx.NetworkXNoPath:
            return WalkingRouteResult(
                found=False,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[],
                snap_origin_distance_m=orig_snap.snap_distance_m,
                snap_destination_distance_m=dest_snap.snap_distance_m,
                dataset_id=self.dataset_id,
                error="No connected path exists in this network between origin and destination.",
            )
        except nx.NodeNotFound as exc:
            return WalkingRouteResult(
                found=False,
                origin_lat=origin_lat, origin_lon=origin_lon,
                destination_lat=destination_lat, destination_lon=destination_lon,
                total_distance_m=None, total_duration_secs=None, total_duration_min=None,
                legs=[],
                snap_origin_distance_m=orig_snap.snap_distance_m,
                snap_destination_distance_m=dest_snap.snap_distance_m,
                dataset_id=self.dataset_id,
                error=f"Node not found in graph: {exc}",
            )

        # Build leg list
        legs: List[WalkingLeg] = []
        total_distance_m = 0.0

        for i in range(len(node_path) - 1):
            u, v = node_path[i], node_path[i + 1]
            edge_data = self.graph.edges[u, v]
            u_lat, u_lon = self.node_coords[u]
            v_lat, v_lon = self.node_coords[v]
            dist = edge_data["distance_m"]
            dur = dist / speed
            total_distance_m += dist
            legs.append(WalkingLeg(
                from_node_id=u, to_node_id=v,
                from_lat=u_lat, from_lon=u_lon,
                to_lat=v_lat, to_lon=v_lon,
                distance_m=round(dist, 2),
                duration_secs=round(dur, 1),
                highway_tag=edge_data.get("highway_tag"),
                geometry_json=edge_data.get("geometry_json"),
            ))

        total_duration_secs = total_distance_m / speed
        return WalkingRouteResult(
            found=True,
            origin_lat=origin_lat, origin_lon=origin_lon,
            destination_lat=destination_lat, destination_lon=destination_lon,
            total_distance_m=round(total_distance_m, 2),
            total_duration_secs=round(total_duration_secs, 1),
            total_duration_min=round(total_duration_secs / 60.0, 1),
            legs=legs,
            snap_origin_distance_m=orig_snap.snap_distance_m,
            snap_destination_distance_m=dest_snap.snap_distance_m,
            dataset_id=self.dataset_id,
            attribution=OSM_LICENSE,
        )


# ---------------------------------------------------------------------------
# Active graph registry
# ---------------------------------------------------------------------------

class WalkingGraphRegistry:
    """
    Manages in-memory WalkingGraph instances per dataset.
    One active dataset is designated for production routing.
    """

    def __init__(self):
        self._graphs: Dict[str, WalkingGraph] = {}
        self._active_dataset_id: Optional[str] = None

    def get_or_load(
        self,
        dataset_id: str,
        walking_speed_mps: float = DEFAULT_WALKING_SPEED_MPS,
    ) -> WalkingGraph:
        if dataset_id not in self._graphs:
            g = WalkingGraph(dataset_id, walking_speed_mps)
            g.load()
            self._graphs[dataset_id] = g
        return self._graphs[dataset_id]

    def reload(self, dataset_id: str) -> None:
        if dataset_id in self._graphs:
            self._graphs[dataset_id].reload()
        else:
            g = WalkingGraph(dataset_id)
            g.load()
            self._graphs[dataset_id] = g
        self._active_dataset_id = dataset_id

    def get_active(self) -> Optional[WalkingGraph]:
        """Returns the currently active routing graph."""
        if self._active_dataset_id and self._active_dataset_id in self._graphs:
            return self._graphs[self._active_dataset_id]
        # Try to auto-detect from DB
        db = SessionLocal()
        try:
            ds = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.is_active.is_(True)
            ).order_by(WalkingDatasetDB.imported_at.desc()).first()
            if ds:
                return self.get_or_load(ds.dataset_id)
        finally:
            db.close()
        return None

    def set_active(self, dataset_id: str) -> None:
        self._active_dataset_id = dataset_id
        self.get_or_load(dataset_id)

    def stats(self) -> Dict[str, Any]:
        active = self.get_active()
        return {
            "loaded_datasets": list(self._graphs.keys()),
            "active_dataset_id": self._active_dataset_id,
            "graph_loaded": active.is_loaded() if active else False,
            "total_nodes": active._total_nodes if active else 0,
            "total_edges": active._total_edges if active else 0,
        }


# Module-level singleton registry
walking_registry = WalkingGraphRegistry()
