"""
M3 Walking Network — OSM PBF and OSM XML ingestion with transactional integrity.

Supported formats:
  • OSM PBF (.osm.pbf) — recommended for large extracts
  • OSM XML (.osm or .osm.xml) — supported by osmium

Pedestrian filter:
  Only highway= tags that allow foot access are imported.
  Explicit foot=no / access=no tags are excluded.
  One-way=yes for pedestrians produces only a FORWARD edge.
  Reverse one-way (oneway=-1) produces only a BACKWARD edge.

Attribution requirement:
  All imported data is tagged OSM_DERIVED and the ODbL 1.0 attribution
  string is preserved in the WalkingDatasetDB record.
"""

import json
import hashlib
import math
import re
import uuid
from pathlib import Path
from typing import Optional, Dict, List, Tuple, Any
from datetime import datetime, timezone

import osmium

from backend.database import SessionLocal, get_current_iso_time
from backend.walking.constants import (
    EARTH_RADIUS_M,
    WalkingEdgeDirection,
    WalkingDataProvenance,
    OSM_PEDESTRIAN_HIGHWAY_TAGS,
    OSM_NON_PEDESTRIAN_HIGHWAY_TAGS,
    DEFAULT_WALKING_SPEED_MPS,
    OSM_LICENSE,
    LUCKNOW_BOUNDS,
)
from backend.walking.models import (
    WalkingDatasetDB,
    WalkingNodeDB,
    WalkingEdgeDB,
)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Returns the great-circle distance in metres between two WGS-84 coordinates.
    """
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _is_pedestrian_accessible(way: osmium.osm.Way) -> Tuple[bool, str]:
    """
    Returns (accessible, reason) for an OSM way.
    Checks highway tag, foot tag, and access tag in combination.
    """
    tags = way.tags
    highway = tags.get("highway", "")

    # Explicitly non-pedestrian roads
    if highway in OSM_NON_PEDESTRIAN_HIGHWAY_TAGS:
        return False, f"highway={highway} is not pedestrian-accessible"

    # Foot or access explicitly prohibited
    foot = tags.get("foot", "")
    access = tags.get("access", "")
    if foot in ("no", "private"):
        return False, f"foot={foot}"
    if access in ("no", "private") and foot not in ("yes", "designated", "permissive"):
        return False, f"access={access} with no foot override"

    # Must be a highway= way (or footway/path)
    if not highway:
        return False, "no highway tag"

    # Pedestrian highways
    if highway in OSM_PEDESTRIAN_HIGHWAY_TAGS:
        return True, "ok"

    # For cycleways — only if foot is explicitly permitted
    if highway == "cycleway":
        if foot in ("yes", "designated", "permissive"):
            return True, "cycleway with foot=yes"
        return False, "cycleway without foot permission"

    # Motorway/trunk links without foot override
    if "link" in highway and highway not in OSM_PEDESTRIAN_HIGHWAY_TAGS:
        if foot in ("yes", "designated", "permissive"):
            return True, f"{highway} with foot=yes"
        return False, f"{highway} without foot override"

    return False, f"unrecognised highway={highway}"


def _get_direction(way: osmium.osm.Way) -> WalkingEdgeDirection:
    """
    Returns the permitted direction(s) of pedestrian travel along a way.
    Most pedestrian ways are bidirectional even if the road has oneway=yes,
    unless oneway:foot=yes explicitly restricts pedestrians.
    """
    tags = way.tags
    oneway_foot = tags.get("oneway:foot", "")
    oneway = tags.get("oneway", "")

    if oneway_foot == "yes":
        return WalkingEdgeDirection.FORWARD
    if oneway_foot == "-1":
        return WalkingEdgeDirection.BACKWARD
    if oneway_foot in ("no", ""):
        # Vehicle oneway does NOT restrict pedestrians unless oneway:foot is set
        return WalkingEdgeDirection.BIDIRECTIONAL
    return WalkingEdgeDirection.BIDIRECTIONAL


def _is_vehicle_accessible(way: osmium.osm.Way) -> Tuple[bool, str]:
    """Conservatively include public motor roads and honor explicit vehicle bans."""
    tags = way.tags
    highway = tags.get("highway", "")
    if not highway or highway in {
        "footway", "path", "pedestrian", "steps", "cycleway", "bridleway",
        "corridor", "construction", "proposed", "raceway", "busway", "bus_guideway",
    }:
        return False, "not a routable public motor-road class"

    for key in ("motor_vehicle", "motorcar", "vehicle", "access"):
        value = tags.get(key, "").lower()
        if value in {"no", "private", "agricultural", "forestry"}:
            return False, f"{key}={value}"

    return True, "ok"


def _get_vehicle_direction(tags: Dict[str, str]) -> WalkingEdgeDirection:
    """Interpret vehicle one-way restrictions; pedestrian direction is separate."""
    oneway = tags.get("oneway", "").lower()
    if not oneway and tags.get("junction") == "roundabout":
        oneway = "yes"
    if oneway in {"yes", "1", "true"}:
        return WalkingEdgeDirection.FORWARD
    if oneway in {"-1", "reverse"}:
        return WalkingEdgeDirection.BACKWARD
    return WalkingEdgeDirection.BIDIRECTIONAL


class _WayFilterHandler(osmium.SimpleHandler):
    """
    First pass: collect IDs of nodes needed by pedestrian ways.
    """

    def __init__(self, network_mode: str = "walking"):
        super().__init__()
        self.network_mode = network_mode
        self.needed_node_ids: set = set()
        self.way_data: List[Dict[str, Any]] = []  # [{way_id, node_refs, tags}, ...]

    def way(self, w: osmium.osm.Way):
        ok, _ = (
            _is_vehicle_accessible(w)
            if self.network_mode == "road"
            else _is_pedestrian_accessible(w)
        )
        if not ok:
            return
        try:
            refs = [n.ref for n in w.nodes]
        except Exception:
            return
        if len(refs) < 2:
            return
        tags = {t.k: t.v for t in w.tags}
        self.way_data.append({
            "way_id": str(w.id),
            "node_refs": refs,
            "tags": tags,
        })
        for ref in refs:
            self.needed_node_ids.add(ref)


class _NodeFilterHandler(osmium.SimpleHandler):
    """
    Second pass: collect location and accessibility tags for required nodes.
    """

    def __init__(self, needed_ids: set):
        super().__init__()
        self.needed_ids = needed_ids
        self.nodes: Dict[int, Dict[str, Any]] = {}  # {osm_id: {lat, lon, tags}}

    def node(self, n: osmium.osm.Node):
        if n.id not in self.needed_ids:
            return
        tags = {t.k: t.v for t in n.tags}
        self.nodes[n.id] = {
            "lat": float(n.location.lat),
            "lon": float(n.location.lon),
            "tags": tags,
        }


class OSMWalkingImporter:
    """
    Imports pedestrian ways from an OSM PBF or OSM XML file into the walking graph tables.
    Uses two-pass parsing via osmium (nodes are needed before ways in PBF/XML).
    Import is fully transactional: a failed import leaves the previous graph intact.
    """

    def __init__(self, walking_speed_mps: float = DEFAULT_WALKING_SPEED_MPS):
        self.walking_speed_mps = walking_speed_mps

    def import_file(
        self,
        file_path: str | Path,
        dataset_id: Optional[str] = None,
        source_name: str = "OpenStreetMap Extract",
        notes: Optional[str] = None,
        validate_lucknow_bounds: bool = True,
        network_mode: str = "walking",
        source_url: Optional[str] = None,
        download_date: Optional[str] = None,
        processing_version: str = "rathniti-osm-importer-1",
        crs: str = "EPSG:4326",
    ) -> Dict[str, Any]:
        """
        Parses, validates, and transactionally imports a pedestrian walking graph from an OSM file.

        Returns a summary dict with keys:
            success (bool), dataset_id, total_nodes, total_edges,
            rejected_ways, errors (list), warnings (list), attribution
        """
        file_path = Path(file_path)
        if not file_path.exists():
            return {
                "success": False,
                "errors": [f"File not found: {file_path}"],
                "warnings": [],
            }

        dataset_id = dataset_id or f"WALK-{uuid.uuid4().hex[:10].upper()}"
        import_id = f"WIMP-{uuid.uuid4().hex[:8].upper()}"
        started_at = get_current_iso_time()
        errors: List[str] = []
        warnings: List[str] = []

        # ---- Phase 1: Parse OSM file (two passes) ----
        try:
            if network_mode not in {"walking", "road"}:
                raise ValueError("network_mode must be 'walking' or 'road'.")
            way_handler = _WayFilterHandler(network_mode)
            way_handler.apply_file(str(file_path), locations=False)

            if not way_handler.way_data:
                return {
                    "success": False,
                    "errors": [f"No {network_mode}-accessible ways found in OSM file."],
                    "warnings": warnings,
                    "dataset_id": dataset_id,
                }

            node_handler = _NodeFilterHandler(way_handler.needed_node_ids)
            # locations=True required to resolve node coordinates
            node_handler.apply_file(str(file_path), locations=True)

        except Exception as exc:
            return {
                "success": False,
                "errors": [f"OSM parsing failed: {exc}"],
                "warnings": warnings,
                "dataset_id": dataset_id,
            }

        node_lookup = node_handler.nodes
        missing_nodes = way_handler.needed_node_ids - set(node_lookup.keys())
        if missing_nodes:
            warnings.append(
                f"{len(missing_nodes)} node(s) referenced by ways but not found in extract "
                f"(ways crossing the extract boundary will be incomplete)."
            )

        # ---- Phase 2: Build edge list ----
        all_nodes: Dict[str, Dict] = {}  # {str(osm_id): {...}}
        all_edges: List[Dict] = []
        rejected_ways = 0

        for way in way_handler.way_data:
            way_id = way["way_id"]
            tags = way["tags"]
            refs = way["node_refs"]

            # Resolve consecutive node pairs into edges
            prev_ref = None
            for ref in refs:
                data = node_lookup.get(ref)
                if data is None:
                    continue  # node outside extract
                s_id = str(ref)
                if s_id not in all_nodes:
                    # Bounds check
                    lat, lon = data["lat"], data["lon"]
                    if validate_lucknow_bounds:
                        in_bounds = (
                            LUCKNOW_BOUNDS["min_lat"] <= lat <= LUCKNOW_BOUNDS["max_lat"]
                            and LUCKNOW_BOUNDS["min_lon"] <= lon <= LUCKNOW_BOUNDS["max_lon"]
                        )
                        if not in_bounds:
                            warnings.append(
                                f"Node {s_id} ({lat},{lon}) is outside Lucknow bounds — skipped."
                            )
                            prev_ref = None
                            continue
                    all_nodes[s_id] = {
                        "osm_node_id": s_id,
                        "lat": lat,
                        "lon": lon,
                        "node_tags": data["tags"],
                    }

                if prev_ref is not None and str(prev_ref) in all_nodes:
                    p = all_nodes[str(prev_ref)]
                    c = all_nodes[s_id]
                    dist = haversine_m(p["lat"], p["lon"], c["lat"], c["lon"])
                    if dist < 0.01:
                        prev_ref = ref
                        continue  # skip zero-length segments
                    dur = dist / self.walking_speed_mps
                    direction = (
                        _get_vehicle_direction(tags)
                        if network_mode == "road"
                        else _get_direction(type("W", (), {"tags": tags})())
                    )
                    edge_from, edge_to = str(prev_ref), s_id
                    if direction == WalkingEdgeDirection.BACKWARD:
                        edge_from, edge_to = edge_to, edge_from

                    # Build geometry as 2-point GeoJSON LineString
                    geom = json.dumps({
                        "type": "LineString",
                        "coordinates": [
                            [all_nodes[edge_from]["lon"], all_nodes[edge_from]["lat"]],
                            [all_nodes[edge_to]["lon"], all_nodes[edge_to]["lat"]],
                        ],
                    })

                    all_edges.append({
                        "osm_way_id": way_id,
                        "from_node_id": edge_from,
                        "to_node_id": edge_to,
                        "distance_m": dist,
                        "duration_secs": dur,
                        "direction": direction.value,
                        "highway_tag": tags.get("highway"),
                        "surface_tag": tags.get("surface"),
                        "access_tag": (
                            tags.get("motor_vehicle") or tags.get("motorcar")
                            or tags.get("vehicle") or tags.get("foot") or tags.get("access")
                        ),
                        "geometry_json": geom,
                    })

                    # Add a reverse edge only when the selected mode permits it.
                    if direction == WalkingEdgeDirection.BIDIRECTIONAL:
                        geom_rev = json.dumps({
                            "type": "LineString",
                            "coordinates": [
                                [all_nodes[edge_to]["lon"], all_nodes[edge_to]["lat"]],
                                [all_nodes[edge_from]["lon"], all_nodes[edge_from]["lat"]],
                            ],
                        })
                        all_edges.append({
                            "osm_way_id": way_id,
                            "from_node_id": edge_to,
                            "to_node_id": edge_from,
                            "distance_m": dist,
                            "duration_secs": dur,
                            "direction": WalkingEdgeDirection.BACKWARD.value,
                            "highway_tag": tags.get("highway"),
                            "surface_tag": tags.get("surface"),
                            "access_tag": tags.get("foot") or tags.get("access"),
                            "geometry_json": geom_rev,
                        })

                prev_ref = ref

        if not all_nodes:
            return {
                "success": False,
                "errors": ["No valid pedestrian nodes found within bounds after filtering."],
                "warnings": warnings,
                "dataset_id": dataset_id,
            }

        # ---- Phase 3: Transactional DB insertion ----
        db = SessionLocal()
        try:
            # Atomically remove prior data for this dataset_id
            db.query(WalkingEdgeDB).filter(WalkingEdgeDB.dataset_id == dataset_id).delete()
            db.query(WalkingNodeDB).filter(WalkingNodeDB.dataset_id == dataset_id).delete()
            db.query(WalkingDatasetDB).filter(WalkingDatasetDB.dataset_id == dataset_id).delete()

            # Insert nodes
            for s_id, nd in all_nodes.items():
                n_tags = nd["node_tags"]
                db.add(WalkingNodeDB(
                    dataset_id=dataset_id,
                    osm_node_id=s_id,
                    latitude=nd["lat"],
                    longitude=nd["lon"],
                    is_crossing=("crossing" in n_tags),
                    is_barrier=("barrier" in n_tags),
                    wheelchair=n_tags.get("wheelchair"),
                    surface=n_tags.get("surface"),
                ))

            # Insert edges
            for ed in all_edges:
                db.add(WalkingEdgeDB(
                    dataset_id=dataset_id,
                    source_type=WalkingDataProvenance.OSM_DERIVED.value,
                    **ed,
                ))

            # Insert dataset record
            lats = [nd["lat"] for nd in all_nodes.values()]
            lons = [nd["lon"] for nd in all_nodes.values()]
            header = file_path.read_bytes()[:2048].decode("utf-8", errors="ignore")
            timestamp_match = re.search(r'<meta[^>]+osm_base="([^"]+)"', header)
            osm_timestamp = timestamp_match.group(1) if timestamp_match else None
            source_metadata = {
                "source_url": source_url,
                "download_date": download_date,
                "download_sha256": _sha256_file(file_path),
                "download_size_bytes": file_path.stat().st_size,
                "dataset_timestamp": osm_timestamp,
                "geographic_coverage": {
                    "min_lat": min(lats), "max_lat": max(lats),
                    "min_lon": min(lons), "max_lon": max(lons),
                    "crs": crs,
                },
                "license": OSM_LICENSE,
                "processing_version": processing_version,
                "network_mode": network_mode,
                "source_notes": notes,
            }
            db.add(WalkingDatasetDB(
                dataset_id=dataset_id,
                source_name=source_name,
                source_type=WalkingDataProvenance.OSM_DERIVED.value,
                attribution=OSM_LICENSE,
                coverage_min_lat=min(lats),
                coverage_max_lat=max(lats),
                coverage_min_lon=min(lons),
                coverage_max_lon=max(lons),
                osm_timestamp=osm_timestamp,
                imported_at=get_current_iso_time(),
                total_nodes=len(all_nodes),
                total_edges=len(all_edges),
                is_active=(network_mode == "walking"),
                notes=json.dumps(source_metadata, sort_keys=True),
            ))

            db.commit()

        except Exception as exc:
            db.rollback()
            return {
                "success": False,
                "errors": [f"Database insertion failed: {exc}"],
                "warnings": warnings,
                "dataset_id": dataset_id,
                "rejected_ways": rejected_ways,
            }
        finally:
            db.close()

        return {
            "success": True,
            "dataset_id": dataset_id,
            "total_nodes": len(all_nodes),
            "total_edges": len(all_edges),
            "rejected_ways": rejected_ways,
            "errors": errors,
            "warnings": warnings,
            "attribution": OSM_LICENSE,
        }
