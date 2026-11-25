"""
M3 Walking Network — Constants and provenance definitions.
"""

from enum import Enum

# Lucknow metropolitan bounding box (matches LTDE constants)
LUCKNOW_BOUNDS = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
}

# Default pedestrian speed (m/s).  Average comfortable walking speed.
DEFAULT_WALKING_SPEED_MPS = 1.2   # 4.3 km/h

# Maximum snapping distance: reject nearest-node results farther than this.
DEFAULT_MAX_SNAP_DISTANCE_M = 500.0

# Maximum walking leg distance for a single access/egress/transfer leg.
DEFAULT_MAX_WALK_DISTANCE_M = 1500.0

# Earth's mean radius in metres for Haversine distance.
EARTH_RADIUS_M = 6_371_000.0


class WalkingEdgeDirection(str, Enum):
    """Permitted travel directions along a walking edge."""
    BIDIRECTIONAL = "BIDIRECTIONAL"
    FORWARD = "FORWARD"       # from_node -> to_node only
    BACKWARD = "BACKWARD"     # to_node -> from_node only


class WalkingDataProvenance(str, Enum):
    """
    Provenance tags specific to walking graph data.
    OSM-derived data is 'OSM_DERIVED', not 'MANUAL_VERIFIED' or 'OFFICIAL_STATIC'.
    """
    OSM_DERIVED = "OSM_DERIVED"          # Derived from OpenStreetMap under ODbL
    MANUAL_SURVEY = "MANUAL_SURVEY"      # Ground-surveyed by a person; highest confidence
    SIMULATED = "SIMULATED"              # Synthetic/test graph — never used in production routing

    @staticmethod
    def production_eligible() -> set:
        return {WalkingDataProvenance.OSM_DERIVED.value, WalkingDataProvenance.MANUAL_SURVEY.value}


# OSM highway values permitted for pedestrian routing
# Reference: https://wiki.openstreetmap.org/wiki/Key:highway
OSM_PEDESTRIAN_HIGHWAY_TAGS = {
    "footway",
    "path",
    "pedestrian",
    "steps",
    "living_street",
    "residential",
    "service",
    "unclassified",
    "tertiary",
    "secondary",
    "primary",
    "trunk",
    "cycleway",   # only where foot=yes or foot=designated
    "bridleway",
}

# Highway tags that are NEVER pedestrian accessible (road only or access=no)
OSM_NON_PEDESTRIAN_HIGHWAY_TAGS = {
    "motorway",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
    "busway",
    "bus_guideway",
    "construction",
    "proposed",
    "raceway",
    "rest_area",
    "corridor",   # indoor corridors — out of scope
}

OSM_LICENSE = "OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright"
