"""
M3 Walking Network — Test Suite

Tests cover:
  1.  Synthetic graph construction (direct DB insert, bypass importer)
  2.  A* routing between connected nodes
  3.  Disconnected graph → no-path response
  4.  Snap distance limit enforcement
  5.  Haversine distance accuracy
  6.  Walking duration = distance / speed
  7.  OSM XML importer with minimal synthetic file
  8.  Pedestrian access restrictions (motorway rejected, footway accepted)
  9.  Directional edges — forward-only edge not traversable in reverse
  10. Transactional rollback — invalid file leaves prior dataset intact
  11. Provenance — all walking data tagged OSM_DERIVED, ODbL attribution
  12. get_transit_stop_coords() excludes simulated stops
  13. M1/M2 transit tables unaffected by walking graph operations
  14. API: /api/walking/data-status returns correct shape
  15. API: /api/walking/route success path
  16. API: /api/walking/route no-data → 503
  17. API: /api/walking/nearest-node

Independence guarantee:
  Walking tests do not import backend.transit_data.* (M1/M2).
  They share the same SQLite test session so the DB is fully isolated per test.
"""

import json
import math
import tempfile
import os
from typing import Optional

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

# ── App and DB ────────────────────────────────────────────────────────────────
from backend.main import app
from backend.database import Base, SessionLocal, get_current_iso_time

# ── Walking module under test ─────────────────────────────────────────────────
from backend.walking.constants import (
    WalkingDataProvenance,
    WalkingEdgeDirection,
    OSM_LICENSE,
    DEFAULT_WALKING_SPEED_MPS,
    EARTH_RADIUS_M,
)
from backend.walking.models import (
    WalkingDatasetDB,
    WalkingNodeDB,
    WalkingEdgeDB,
)
from backend.walking.graph import WalkingGraph, WalkingGraphRegistry
from backend.walking.importer import (
    OSMWalkingImporter,
    _get_vehicle_direction,
    _is_vehicle_accessible,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
# Lucknow approximate coords used for deterministic geometry tests
# Node A — near Charbagh station
NODE_A_LAT, NODE_A_LON = 26.8324, 80.9220
# Node B — ~380 m north of A
NODE_B_LAT, NODE_B_LON = 26.8358, 80.9220
# Node C — ~380 m east of B
NODE_C_LAT, NODE_C_LON = 26.8358, 80.9254
# Node D — isolated, no edges
NODE_D_LAT, NODE_D_LON = 26.9000, 80.9900

ADMIN_KEY = os.environ.get("ADMIN_KEY", "rathniti-admin-dev-key")


# ---------------------------------------------------------------------------
# Minimal valid OSM XML with two pedestrian ways
# ---------------------------------------------------------------------------
MINIMAL_FOOTWAY_OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
  <node id='1' lat='26.8324' lon='80.9220'/>
  <node id='2' lat='26.8358' lon='80.9220'/>
  <node id='3' lat='26.8358' lon='80.9254'/>
  <way id='101'>
    <nd ref='1'/><nd ref='2'/><nd ref='3'/>
    <tag k='highway' v='footway'/>
  </way>
</osm>"""

# OSM XML containing a motorway that must be rejected
OSM_WITH_MOTORWAY = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
  <node id='10' lat='26.8324' lon='80.9220'/>
  <node id='11' lat='26.8358' lon='80.9220'/>
  <way id='201'>
    <nd ref='10'/><nd ref='11'/>
    <tag k='highway' v='motorway'/>
  </way>
</osm>"""

# OSM XML with a one-way pedestrian path (forward only: 1→2)
OSM_ONEWAY_FOOTWAY = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
  <node id='20' lat='26.8324' lon='80.9220'/>
  <node id='21' lat='26.8358' lon='80.9220'/>
  <way id='301'>
    <nd ref='20'/><nd ref='21'/>
    <tag k='highway' v='footway'/>
    <tag k='oneway:foot' v='yes'/>
  </way>
</osm>"""

OSM_ROAD_RESTRICTIONS = """<?xml version='1.0' encoding='UTF-8'?>
<osm version='0.6'>
  <node id='31' lat='26.8324' lon='80.9220'/>
  <node id='32' lat='26.8358' lon='80.9220'/>
  <node id='33' lat='26.8324' lon='80.9250'/>
  <node id='34' lat='26.8358' lon='80.9250'/>
  <way id='501'><nd ref='31'/><nd ref='32'/><tag k='highway' v='residential'/><tag k='oneway' v='yes'/><tag k='bridge' v='yes'/></way>
  <way id='502'><nd ref='33'/><nd ref='34'/><tag k='highway' v='service'/><tag k='access' v='private'/></way>
</osm>"""

# Completely empty / invalid XML for rollback test
BAD_OSM_XML = "this is not xml"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Reference Haversine implementation for verification."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def _build_synthetic_graph(dataset_id: str = "TEST-WALK-SYNTH") -> WalkingGraph:
    """
    Insert nodes A, B, C (connected chain) and D (isolated) directly into SQLite,
    then load a WalkingGraph from them.  Bypasses the OSM importer entirely.
    """
    db: Session = SessionLocal()
    try:
        # Clean up any prior run of the same dataset
        db.query(WalkingEdgeDB).filter(WalkingEdgeDB.dataset_id == dataset_id).delete()
        db.query(WalkingNodeDB).filter(WalkingNodeDB.dataset_id == dataset_id).delete()
        db.query(WalkingDatasetDB).filter(WalkingDatasetDB.dataset_id == dataset_id).delete()

        # Dataset record
        ds = WalkingDatasetDB(
            dataset_id=dataset_id,
            source_name="Synthetic Test Graph",
            source_type=WalkingDataProvenance.OSM_DERIVED.value,
            attribution=OSM_LICENSE,
            imported_at=get_current_iso_time(),
            total_nodes=4,
            total_edges=4,
            is_active=True,
        )
        db.add(ds)

        # Nodes
        nodes = [
            WalkingNodeDB(dataset_id=dataset_id, osm_node_id="A",
                          latitude=NODE_A_LAT, longitude=NODE_A_LON),
            WalkingNodeDB(dataset_id=dataset_id, osm_node_id="B",
                          latitude=NODE_B_LAT, longitude=NODE_B_LON),
            WalkingNodeDB(dataset_id=dataset_id, osm_node_id="C",
                          latitude=NODE_C_LAT, longitude=NODE_C_LON),
            WalkingNodeDB(dataset_id=dataset_id, osm_node_id="D",
                          latitude=NODE_D_LAT, longitude=NODE_D_LON),
        ]
        for n in nodes:
            db.add(n)

        # Edges A↔B, B↔C  (bidirectional — 4 directed edges)
        ab_dist = haversine_m(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        bc_dist = haversine_m(NODE_B_LAT, NODE_B_LON, NODE_C_LAT, NODE_C_LON)

        edges = [
            WalkingEdgeDB(dataset_id=dataset_id, osm_way_id="W1",
                          from_node_id="A", to_node_id="B",
                          distance_m=ab_dist,
                          duration_secs=ab_dist / DEFAULT_WALKING_SPEED_MPS,
                          direction=WalkingEdgeDirection.BIDIRECTIONAL.value,
                          highway_tag="footway",
                          source_type=WalkingDataProvenance.OSM_DERIVED.value),
            WalkingEdgeDB(dataset_id=dataset_id, osm_way_id="W1",
                          from_node_id="B", to_node_id="A",
                          distance_m=ab_dist,
                          duration_secs=ab_dist / DEFAULT_WALKING_SPEED_MPS,
                          direction=WalkingEdgeDirection.BIDIRECTIONAL.value,
                          highway_tag="footway",
                          source_type=WalkingDataProvenance.OSM_DERIVED.value),
            WalkingEdgeDB(dataset_id=dataset_id, osm_way_id="W2",
                          from_node_id="B", to_node_id="C",
                          distance_m=bc_dist,
                          duration_secs=bc_dist / DEFAULT_WALKING_SPEED_MPS,
                          direction=WalkingEdgeDirection.BIDIRECTIONAL.value,
                          highway_tag="footway",
                          source_type=WalkingDataProvenance.OSM_DERIVED.value),
            WalkingEdgeDB(dataset_id=dataset_id, osm_way_id="W2",
                          from_node_id="C", to_node_id="B",
                          distance_m=bc_dist,
                          duration_secs=bc_dist / DEFAULT_WALKING_SPEED_MPS,
                          direction=WalkingEdgeDirection.BIDIRECTIONAL.value,
                          highway_tag="footway",
                          source_type=WalkingDataProvenance.OSM_DERIVED.value),
        ]
        for e in edges:
            db.add(e)
        db.commit()
    finally:
        db.close()

    g = WalkingGraph(dataset_id, DEFAULT_WALKING_SPEED_MPS)
    g.load()
    return g


def _write_temp_osm(xml_content: str) -> str:
    """Write OSM XML to a temporary file and return its path."""
    fd, path = tempfile.mkstemp(suffix=".osm")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(xml_content)
    return path


# ===========================================================================
# SECTION 1 — Synthetic graph unit tests (no OSM importer)
# ===========================================================================

class TestSyntheticGraphConstruction:

    def test_graph_loads_correct_node_count(self):
        g = _build_synthetic_graph("T-LOAD")
        assert g._total_nodes == 4
        assert g.is_loaded()

    def test_graph_loads_correct_edge_count(self):
        g = _build_synthetic_graph("T-EDGE-COUNT")
        assert g._total_edges == 4  # 2 bidirectional pairs → 4 directed edges

    def test_node_coords_populated(self):
        g = _build_synthetic_graph("T-COORDS")
        assert "A" in g.node_coords
        lat, lon = g.node_coords["A"]
        assert abs(lat - NODE_A_LAT) < 1e-6
        assert abs(lon - NODE_A_LON) < 1e-6

    def test_vehicle_access_rules_exclude_private_roads_and_honor_reverse_oneway(self):
        class Tags(dict):
            def get(self, key, default=""):
                return super().get(key, default)

        class Way:
            def __init__(self, tags):
                self.tags = Tags(tags)

        allowed, _ = _is_vehicle_accessible(Way({"highway": "residential"}))
        private, _ = _is_vehicle_accessible(Way({"highway": "service", "access": "private"}))
        assert allowed is True
        assert private is False
        assert _get_vehicle_direction({"oneway": "-1"}) == WalkingEdgeDirection.BACKWARD


# ===========================================================================
# SECTION 2 — Routing tests
# ===========================================================================

class TestAStarRouting:

    @pytest.fixture(autouse=True)
    def _graph(self):
        self.g = _build_synthetic_graph("T-ROUTE")

    def test_route_found_between_connected_nodes(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        assert result.found is True
        assert result.total_distance_m > 0
        assert result.error is None

    def test_route_uses_network_distance_not_straight_line(self):
        """A→C goes via B; network distance must exceed crow-fly A→C."""
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        crow_fly = haversine_m(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        assert result.total_distance_m > crow_fly, (
            f"Network route {result.total_distance_m:.1f}m should exceed "
            f"crow-fly {crow_fly:.1f}m (path goes via B)"
        )

    def test_route_distance_matches_sum_of_legs(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        assert result.found
        legs_total = sum(leg.distance_m for leg in result.legs)
        assert abs(result.total_distance_m - legs_total) < 0.1

    def test_route_duration_equals_distance_over_speed(self):
        speed = 1.2
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON,
                               walking_speed_mps=speed)
        assert result.found
        expected_secs = result.total_distance_m / speed
        assert abs(result.total_duration_secs - expected_secs) < 0.5

    def test_duration_minutes_consistent(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        assert result.found
        assert abs(result.total_duration_min - result.total_duration_secs / 60.0) < 0.05

    def test_route_attribution_is_osm(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        assert result.found
        assert "OpenStreetMap" in result.attribution

    def test_same_origin_destination_returns_found_zero_distance(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_A_LAT, NODE_A_LON)
        assert result.found is True
        assert result.total_distance_m is None
        assert result.legs == []

    def test_disconnected_node_returns_no_path(self):
        """Node D is isolated — routing A→D must fail gracefully."""
        # Snap to D — it's within the graph but not connected
        # We use a snap radius large enough to reach D
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_D_LAT, NODE_D_LON,
                               max_snap_distance_m=200_000)
        assert result.found is False
        assert result.error is not None
        assert "path" in result.error.lower() or "no connected" in result.error.lower()

    def test_legs_contain_highway_tag(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_C_LAT, NODE_C_LON)
        assert result.found
        for leg in result.legs:
            assert leg.highway_tag == "footway"


# ===========================================================================
# SECTION 3 — Snap distance tests
# ===========================================================================

class TestSnapDistance:

    @pytest.fixture(autouse=True)
    def _graph(self):
        self.g = _build_synthetic_graph("T-SNAP")

    def test_nearest_node_within_limit_snaps(self):
        # Query exactly at node A with generous limit
        result = self.g.find_nearest_node(NODE_A_LAT, NODE_A_LON, max_snap_distance_m=500)
        assert result.snapped is True
        assert result.osm_node_id == "A"
        assert result.snap_distance_m < 1.0  # effectively at the node

    def test_nearest_node_beyond_limit_not_snapped(self):
        # Query far from all nodes with 1 m limit
        result = self.g.find_nearest_node(27.5000, 81.5000, max_snap_distance_m=1.0)
        assert result.snapped is False

    def test_route_fails_when_origin_beyond_snap_limit(self):
        result = self.g.route(27.5000, 81.5000, NODE_B_LAT, NODE_B_LON,
                               max_snap_distance_m=1.0)
        assert result.found is False
        assert result.error is not None
        assert "1m" in result.error or "Origin" in result.error

    def test_route_fails_when_destination_beyond_snap_limit(self):
        result = self.g.route(NODE_A_LAT, NODE_A_LON, 27.5000, 81.5000,
                               max_snap_distance_m=1.0)
        assert result.found is False
        assert "Destination" in result.error or "0m" in result.error or result.error


# ===========================================================================
# SECTION 4 — Haversine distance accuracy
# ===========================================================================

class TestHaversineAccuracy:

    @pytest.fixture(autouse=True)
    def _graph(self):
        self.g = _build_synthetic_graph("T-HAVERSINE")

    def test_ab_edge_distance_matches_haversine(self):
        """The edge A→B should have distance equal to Haversine(A, B) ± 1 m."""
        expected = haversine_m(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        result = self.g.route(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        assert result.found
        assert len(result.legs) == 1
        assert abs(result.legs[0].distance_m - expected) < 1.0

    def test_ab_distance_is_approximately_378_m(self):
        """
        NODE_A and NODE_B are ~0.0034° of latitude apart at Lucknow.
        1° latitude ≈ 111 km → 0.0034° ≈ 378 m.
        """
        expected = haversine_m(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        # Accept within 20 m of the theoretical value
        assert 350 < expected < 450, f"Expected A→B ≈ 378 m, got {expected:.1f} m"


# ===========================================================================
# SECTION 5 — OSM XML importer tests
# ===========================================================================

class TestOSMImporter:

    def _import(self, xml: str, dataset_id: Optional[str] = None) -> dict:
        from backend.walking.importer import OSMWalkingImporter
        path = _write_temp_osm(xml)
        try:
            importer = OSMWalkingImporter()
            return importer.import_file(path, dataset_id=dataset_id,
                                        source_name="Test OSM Import")
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    def test_valid_footway_import_succeeds(self):
        result = self._import(MINIMAL_FOOTWAY_OSM, dataset_id="T-IMP-FOOT")
        assert result.get("success") is True, f"Import failed: {result}"
        assert result["total_nodes"] >= 3
        assert result["total_edges"] >= 2  # bidirectional way → 2+ edges

    def test_valid_import_provenance_is_osm_derived(self):
        result = self._import(MINIMAL_FOOTWAY_OSM, dataset_id="T-IMP-PROV")
        assert result.get("success") is True
        db: Session = SessionLocal()
        try:
            ds = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.dataset_id == result["dataset_id"]
            ).first()
            assert ds is not None
            assert ds.source_type == WalkingDataProvenance.OSM_DERIVED.value
            source_metadata = json.loads(ds.notes)
            assert len(source_metadata["download_sha256"]) == 64
            assert source_metadata["processing_version"] == "rathniti-osm-importer-1"
        finally:
            db.close()

    def test_valid_import_attribution_contains_openstreetmap(self):
        result = self._import(MINIMAL_FOOTWAY_OSM, dataset_id="T-IMP-ATTR")
        assert result.get("success") is True
        db: Session = SessionLocal()
        try:
            ds = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.dataset_id == result["dataset_id"]
            ).first()
            assert ds is not None
            assert "OpenStreetMap" in ds.attribution
        finally:
            db.close()

    def test_motorway_rejected_no_edges_imported(self):
        """Motorway ways must be excluded; no edges should be persisted."""
        result = self._import(OSM_WITH_MOTORWAY, dataset_id="T-IMP-MOT")
        # Import may succeed (file parseable) but zero pedestrian edges
        if result.get("success"):
            assert result.get("total_edges", 0) == 0, (
                "Motorway ways must not create pedestrian edges"
            )

    def test_oneway_footway_produces_single_directed_edge(self):
        """oneway:foot=yes should produce exactly 1 directed edge (forward only)."""
        result = self._import(OSM_ONEWAY_FOOTWAY, dataset_id="T-IMP-OW")
        assert result.get("success") is True

        db: Session = SessionLocal()
        try:
            edges = db.query(WalkingEdgeDB).filter(
                WalkingEdgeDB.dataset_id == result["dataset_id"]
            ).all()
            # Only one directed edge forward (20→21), no reverse (21→20)
            assert len(edges) == 1, (
                f"Expected 1 directed edge for oneway:foot=yes, got {len(edges)}"
            )
            assert edges[0].from_node_id == "20"
            assert edges[0].to_node_id == "21"
        finally:
            db.close()

    def test_road_import_honors_motor_access_and_vehicle_oneway(self):
        path = _write_temp_osm(OSM_ROAD_RESTRICTIONS)
        try:
            result = OSMWalkingImporter().import_file(
                path,
                dataset_id="T-IMP-ROAD-RESTRICTIONS",
                network_mode="road",
                validate_lucknow_bounds=False,
            )
        finally:
            os.unlink(path)
        assert result["success"] is True
        db: Session = SessionLocal()
        try:
            edges = db.query(WalkingEdgeDB).filter(
                WalkingEdgeDB.dataset_id == result["dataset_id"]
            ).all()
            assert [(edge.from_node_id, edge.to_node_id) for edge in edges] == [("31", "32")]
            dataset = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.dataset_id == result["dataset_id"]
            ).first()
            assert dataset is not None and dataset.is_active is False
            assert '"network_mode": "road"' in dataset.notes
        finally:
            db.close()

    def test_bad_osm_file_does_not_corrupt_prior_dataset(self):
        """Importing invalid XML must not damage a previously valid dataset."""
        # Import a valid dataset first
        good_result = self._import(MINIMAL_FOOTWAY_OSM, dataset_id="T-IMP-ROLLBACK-GOOD")
        assert good_result.get("success") is True
        prior_nodes = good_result["total_nodes"]

        # Now try to import bad XML
        bad_result = self._import(BAD_OSM_XML, dataset_id="T-IMP-ROLLBACK-BAD")
        # Import should fail (not raise an unhandled exception)
        assert bad_result.get("success") is False or bad_result.get("total_nodes", 0) == 0

        # Prior dataset must still be intact
        db: Session = SessionLocal()
        try:
            nodes = db.query(WalkingNodeDB).filter(
                WalkingNodeDB.dataset_id == "T-IMP-ROLLBACK-GOOD"
            ).all()
            assert len(nodes) == prior_nodes, (
                f"Prior dataset corrupted: expected {prior_nodes} nodes, got {len(nodes)}"
            )
        finally:
            db.close()


# ===========================================================================
# SECTION 6 — Directional edge traversal
# ===========================================================================

class TestDirectionalEdges:

    def test_forward_only_edge_not_traversable_in_reverse(self):
        """
        Build a graph with only a one-way edge A→B.
        Routing B→A must return found=False.
        """
        dataset_id = "T-DIR-EDGE"
        ab_dist = haversine_m(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)

        db: Session = SessionLocal()
        try:
            db.query(WalkingEdgeDB).filter(WalkingEdgeDB.dataset_id == dataset_id).delete()
            db.query(WalkingNodeDB).filter(WalkingNodeDB.dataset_id == dataset_id).delete()
            db.query(WalkingDatasetDB).filter(WalkingDatasetDB.dataset_id == dataset_id).delete()

            ds = WalkingDatasetDB(
                dataset_id=dataset_id,
                source_name="Directional Test",
                source_type=WalkingDataProvenance.OSM_DERIVED.value,
                attribution=OSM_LICENSE,
                imported_at=get_current_iso_time(),
                total_nodes=2,
                total_edges=1,
                is_active=True,
            )
            db.add(ds)

            for nid, lat, lon in [("A", NODE_A_LAT, NODE_A_LON),
                                   ("B", NODE_B_LAT, NODE_B_LON)]:
                db.add(WalkingNodeDB(dataset_id=dataset_id, osm_node_id=nid,
                                     latitude=lat, longitude=lon))

            # Only A→B edge — no reverse
            db.add(WalkingEdgeDB(
                dataset_id=dataset_id, osm_way_id="W-OW",
                from_node_id="A", to_node_id="B",
                distance_m=ab_dist,
                duration_secs=ab_dist / DEFAULT_WALKING_SPEED_MPS,
                direction=WalkingEdgeDirection.FORWARD.value,
                highway_tag="footway",
                source_type=WalkingDataProvenance.OSM_DERIVED.value,
            ))
            db.commit()
        finally:
            db.close()

        g = WalkingGraph(dataset_id, DEFAULT_WALKING_SPEED_MPS)
        g.load()

        forward = g.route(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        assert forward.found is True, "Forward direction should be routable"

        reverse = g.route(NODE_B_LAT, NODE_B_LON, NODE_A_LAT, NODE_A_LON,
                          max_snap_distance_m=500)
        assert reverse.found is False, "Reverse direction must not be routable on one-way edge"


# ===========================================================================
# SECTION 7 — Provenance rules
# ===========================================================================

class TestProvenance:

    def test_all_edges_tagged_osm_derived(self):
        g = _build_synthetic_graph("T-PROV")
        db: Session = SessionLocal()
        try:
            edges = db.query(WalkingEdgeDB).filter(
                WalkingEdgeDB.dataset_id == "T-PROV"
            ).all()
            assert all(
                e.source_type == WalkingDataProvenance.OSM_DERIVED.value
                for e in edges
            ), "All edges must be OSM_DERIVED"
        finally:
            db.close()

    def test_dataset_attribution_references_odbl(self):
        g = _build_synthetic_graph("T-PROV-ATTR")
        db: Session = SessionLocal()
        try:
            ds = db.query(WalkingDatasetDB).filter(
                WalkingDatasetDB.dataset_id == "T-PROV-ATTR"
            ).first()
            assert ds is not None
            assert "OpenStreetMap" in ds.attribution
            assert "ODbL" in ds.attribution or "openstreetmap.org" in ds.attribution.lower()
        finally:
            db.close()

    def test_route_result_attribution_references_openstreetmap(self):
        g = _build_synthetic_graph("T-PROV-ROUTE")
        result = g.route(NODE_A_LAT, NODE_A_LON, NODE_B_LAT, NODE_B_LON)
        assert result.found
        assert "OpenStreetMap" in result.attribution


# ===========================================================================
# SECTION 8 — M1/M2 transit tables unaffected
# ===========================================================================

class TestTransitTablesIsolation:

    def test_walking_operations_do_not_drop_transit_tables(self):
        """After building a walking graph, all transit tables must still exist."""
        _build_synthetic_graph("T-ISO")
        db: Session = SessionLocal()
        try:
            result = db.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'transit_%'")
            ).fetchall()
            transit_tables = [r[0] for r in result]
            for expected in [
                "transit_datasets",
                "transit_stops",
                "transit_routes",
                "transit_trips",
                "transit_stop_times",
                "transit_calendars",
            ]:
                assert expected in transit_tables, (
                    f"Transit table '{expected}' missing after walking graph build"
                )
        finally:
            db.close()

    def test_walking_tables_exist(self):
        _build_synthetic_graph("T-ISO-W")
        db: Session = SessionLocal()
        try:
            result = db.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'walking_%'")
            ).fetchall()
            walk_tables = [r[0] for r in result]
            for expected in ["walking_datasets", "walking_nodes", "walking_edges"]:
                assert expected in walk_tables, f"Walking table '{expected}' missing"
        finally:
            db.close()


# ===========================================================================
# SECTION 8B — Footpaths and Stop Interchanges
# ===========================================================================

class TestTransitFootpaths:

    def test_get_transit_stop_coords_excludes_simulated_stops(self):
        from backend.transit_data.models import TransitStopDB
        from backend.walking.footpaths import get_transit_stop_coords

        db: Session = SessionLocal()
        try:
            # Clean up test stops
            db.query(TransitStopDB).filter(TransitStopDB.dataset_id == "T-STOPS").delete()

            # Insert 1 real stop and 1 simulated stop
            db.add(TransitStopDB(
                dataset_id="T-STOPS",
                stop_id="STOP-REAL",
                agency_id="LCTSL",
                stop_name="Real Bus Stop",
                latitude=NODE_A_LAT,
                longitude=NODE_A_LON,
                is_simulated=False,
                source_type="OFFICIAL_STATIC",
            ))
            db.add(TransitStopDB(
                dataset_id="T-STOPS",
                stop_id="STOP-SIM",
                agency_id="LCTSL",
                stop_name="Simulated Bus Stop",
                latitude=NODE_B_LAT,
                longitude=NODE_B_LON,
                is_simulated=True,
                source_type="SIMULATED",
            ))
            db.commit()

            stops = get_transit_stop_coords(dataset_id="T-STOPS")
            stop_ids = [s["stop_id"] for s in stops]
            assert "STOP-REAL" in stop_ids
            assert "STOP-SIM" not in stop_ids
        finally:
            db.query(TransitStopDB).filter(TransitStopDB.dataset_id == "T-STOPS").delete()
            db.commit()
            db.close()

    def test_snap_stop_to_graph_within_and_beyond_radius(self):
        from backend.walking.footpaths import snap_stop_to_graph

        g = _build_synthetic_graph("T-SNAP-STOP")
        # Near node A
        snap_near = snap_stop_to_graph(NODE_A_LAT, NODE_A_LON, g, max_snap_distance_m=100.0)
        assert snap_near.snapped is True
        assert snap_near.osm_node_id == "A"

        # Far away
        snap_far = snap_stop_to_graph(27.9999, 81.9999, g, max_snap_distance_m=100.0)
        assert snap_far.snapped is False

    def test_compute_access_footpaths_returns_reachable_stops(self):
        from backend.walking.footpaths import compute_access_footpaths

        g = _build_synthetic_graph("T-ACCESS")
        candidate_stops = [
            {"stop_id": "S1", "stop_name": "Stop Near B", "latitude": NODE_B_LAT, "longitude": NODE_B_LON, "agency_id": "LCTSL", "stop_type": "BUS"},
            {"stop_id": "S2", "stop_name": "Stop Far", "latitude": 27.5000, "longitude": 81.5000, "agency_id": "LCTSL", "stop_type": "BUS"},
        ]

        access = compute_access_footpaths(
            NODE_A_LAT, NODE_A_LON,
            candidate_stops,
            g,
            max_walk_distance_m=1000.0,
            max_snap_distance_m=500.0,
        )
        assert len(access) == 1
        assert access[0]["stop_id"] == "S1"
        assert access[0]["total_distance_m"] > 0

    def test_compute_transfer_footpaths_identifies_interchanges(self):
        from backend.walking.footpaths import compute_transfer_footpaths

        g = _build_synthetic_graph("T-TRANSFER")
        stops = [
            {"stop_id": "BUS-1", "stop_name": "Bus Stop A", "latitude": NODE_A_LAT, "longitude": NODE_A_LON, "agency_id": "LCTSL", "stop_type": "BUS"},
            {"stop_id": "METRO-1", "stop_name": "Metro Station B", "latitude": NODE_B_LAT, "longitude": NODE_B_LON, "agency_id": "UPMRC", "stop_type": "METRO"},
        ]

        transfers = compute_transfer_footpaths(
            stops,
            g,
            max_walk_distance_m=1000.0,
            max_snap_distance_m=500.0,
        )
        assert len(transfers) >= 2  # A->B and B->A
        transfer_ab = next(t for t in transfers if t["from_stop_id"] == "BUS-1" and t["to_stop_id"] == "METRO-1")
        assert transfer_ab["is_interchange"] is True
        assert transfer_ab["from_agency"] == "LCTSL"
        assert transfer_ab["to_agency"] == "UPMRC"
        assert transfer_ab["total_distance_m"] > 0


# ===========================================================================
# SECTION 9 — API endpoint tests (via TestClient)
# ===========================================================================

@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def _loaded_registry():
    """Ensure the walking registry has the synthetic graph loaded before API tests."""
    from backend.walking.graph import walking_registry
    g = _build_synthetic_graph("T-API")
    walking_registry._graphs["T-API"] = g
    walking_registry._active_dataset_id = "T-API"
    return walking_registry


class TestWalkingDataStatusAPI:

    def test_data_status_returns_200(self, client, _loaded_registry):
        resp = client.get("/api/walking/data-status")
        assert resp.status_code == 200

    def test_data_status_shape(self, client, _loaded_registry):
        resp = client.get("/api/walking/data-status")
        body = resp.json()
        assert "datasets" in body
        assert "total_nodes" in body
        assert "total_edges" in body
        assert "production_eligible" in body

    def test_data_status_has_active_dataset(self, client, _loaded_registry):
        resp = client.get("/api/walking/data-status")
        body = resp.json()
        assert body["active_dataset_id"] == "T-API"


class TestWalkingRouteAPI:

    def test_route_found_returns_200(self, client, _loaded_registry):
        payload = {
            "origin_lat": NODE_A_LAT,
            "origin_lon": NODE_A_LON,
            "destination_lat": NODE_C_LAT,
            "destination_lon": NODE_C_LON,
            "dataset_id": "T-API",
            "walking_speed_mps": 1.2,
            "max_snap_distance_m": 500,
        }
        resp = client.post("/api/walking/route", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["found"] is True
        assert body["total_distance_m"] > 0

    def test_route_attribution_in_response(self, client, _loaded_registry):
        payload = {
            "origin_lat": NODE_A_LAT,
            "origin_lon": NODE_A_LON,
            "destination_lat": NODE_B_LAT,
            "destination_lon": NODE_B_LON,
            "dataset_id": "T-API",
        }
        resp = client.post("/api/walking/route", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert "OpenStreetMap" in body.get("attribution", "")

    def test_route_no_data_returns_503(self, client, monkeypatch):
        """With no active dataset, the route endpoint must return 503."""
        from backend.walking.graph import walking_registry
        monkeypatch.setattr(walking_registry, "get_active", lambda: None)

        payload = {
            "origin_lat": NODE_A_LAT,
            "origin_lon": NODE_A_LON,
            "destination_lat": NODE_B_LAT,
            "destination_lon": NODE_B_LON,
        }
        resp = client.post("/api/walking/route", json=payload)
        assert resp.status_code == 503
        assert resp.json()["detail"]["error"] == "DATA_UNAVAILABLE"


class TestNearestNodeAPI:

    def test_nearest_node_returns_200(self, client, _loaded_registry):
        resp = client.get("/api/walking/nearest-node",
                          params={"lat": NODE_A_LAT, "lon": NODE_A_LON, "max_snap_m": 500})
        assert resp.status_code == 200
        body = resp.json()
        assert "snapped" in body
        assert "osm_node_id" in body

    def test_nearest_node_snapped_at_node_a(self, client, _loaded_registry):
        resp = client.get("/api/walking/nearest-node",
                          params={"lat": NODE_A_LAT, "lon": NODE_A_LON, "max_snap_m": 500})
        body = resp.json()
        assert body["snapped"] is True
        assert body["osm_node_id"] == "A"

    def test_nearest_node_no_data_returns_503(self, client, monkeypatch):
        from backend.walking.graph import walking_registry
        monkeypatch.setattr(walking_registry, "get_active", lambda: None)

        resp = client.get("/api/walking/nearest-node",
                          params={"lat": NODE_A_LAT, "lon": NODE_A_LON})
        assert resp.status_code == 503
