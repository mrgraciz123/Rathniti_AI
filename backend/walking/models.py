"""
M3 Walking Network — SQLAlchemy ORM models and Pydantic schemas.

Three new tables:
  walking_datasets   — dataset registry (provenance, attribution, licence)
  walking_nodes      — OSM nodes used in the pedestrian graph
  walking_edges      — Directed pedestrian edges connecting nodes

These tables are completely independent of the existing M1/M2 transit tables
and the existing simulated fleet tables.  No foreign-key cross-dependencies.
"""

import math
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import Column, String, Float, Integer, Boolean, Text, Index
from backend.database import Base, get_current_iso_time
from backend.walking.constants import WalkingEdgeDirection, WalkingDataProvenance, EARTH_RADIUS_M


# ---------------------------------------------------------------------------
# SQLAlchemy ORM
# ---------------------------------------------------------------------------

class WalkingDatasetDB(Base):
    """Registry record for an imported walking graph dataset."""
    __tablename__ = "walking_datasets"

    dataset_id = Column(String, primary_key=True)
    source_name = Column(String, nullable=False)         # e.g. "OpenStreetMap Lucknow Extract"
    source_type = Column(String, default=WalkingDataProvenance.OSM_DERIVED.value, nullable=False)
    attribution = Column(String, nullable=False)         # OSM licence / attribution string
    coverage_min_lat = Column(Float, nullable=True)
    coverage_max_lat = Column(Float, nullable=True)
    coverage_min_lon = Column(Float, nullable=True)
    coverage_max_lon = Column(Float, nullable=True)
    osm_timestamp = Column(String, nullable=True)        # ISO 8601 timestamp from OSM file header
    imported_at = Column(String, default=get_current_iso_time, nullable=False)
    total_nodes = Column(Integer, default=0, nullable=False)
    total_edges = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)


class WalkingNodeDB(Base):
    """
    OSM node used in the pedestrian routing graph.
    Primary key is a compound (dataset_id, osm_node_id) so multiple extracts
    can coexist without key collision.
    """
    __tablename__ = "walking_nodes"

    dataset_id = Column(String, primary_key=True, index=True)
    osm_node_id = Column(String, primary_key=True)       # OSM node ID as string (can be large int)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    # Optional accessibility tags preserved from OSM
    is_crossing = Column(Boolean, default=False, nullable=False)
    is_barrier = Column(Boolean, default=False, nullable=False)
    wheelchair = Column(String, nullable=True)            # "yes", "no", "limited"
    surface = Column(String, nullable=True)

    __table_args__ = (
        Index("ix_wn_lat_lon", "latitude", "longitude"),
    )


class WalkingEdgeDB(Base):
    """
    Directed pedestrian edge between two OSM nodes.
    Both FORWARD and BACKWARD edges are stored for bidirectional ways.
    One-way pedestrian paths store only the permitted direction edge.
    """
    __tablename__ = "walking_edges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, nullable=False, index=True)
    osm_way_id = Column(String, nullable=False, index=True)    # Source OSM way ID
    from_node_id = Column(String, nullable=False, index=True)
    to_node_id = Column(String, nullable=False, index=True)
    distance_m = Column(Float, nullable=False)                 # Haversine chord length in metres
    duration_secs = Column(Float, nullable=False)              # At default walking speed
    direction = Column(String, default=WalkingEdgeDirection.BIDIRECTIONAL.value, nullable=False)
    highway_tag = Column(String, nullable=True)                # OSM highway= value
    surface_tag = Column(String, nullable=True)                # OSM surface= value
    access_tag = Column(String, nullable=True)                 # OSM access= / foot= value
    # GeoJSON LineString of the segment geometry (may differ from straight line through nodes)
    geometry_json = Column(Text, nullable=True)
    source_type = Column(String, default=WalkingDataProvenance.OSM_DERIVED.value, nullable=False)

    __table_args__ = (
        Index("ix_we_from", "dataset_id", "from_node_id"),
        Index("ix_we_to", "dataset_id", "to_node_id"),
    )


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class WalkingDatasetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    source_name: str
    source_type: str = WalkingDataProvenance.OSM_DERIVED.value
    attribution: str
    coverage_min_lat: Optional[float] = None
    coverage_max_lat: Optional[float] = None
    coverage_min_lon: Optional[float] = None
    coverage_max_lon: Optional[float] = None
    osm_timestamp: Optional[str] = None
    imported_at: str
    total_nodes: int = 0
    total_edges: int = 0
    is_active: bool = True
    notes: Optional[str] = None


class WalkingNodeSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    osm_node_id: str
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    is_crossing: bool = False
    is_barrier: bool = False
    wheelchair: Optional[str] = None
    surface: Optional[str] = None


class WalkingEdgeSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    osm_way_id: str
    from_node_id: str
    to_node_id: str
    distance_m: float
    duration_secs: float
    direction: str = WalkingEdgeDirection.BIDIRECTIONAL.value
    highway_tag: Optional[str] = None
    surface_tag: Optional[str] = None
    access_tag: Optional[str] = None
    geometry_json: Optional[str] = None
    source_type: str = WalkingDataProvenance.OSM_DERIVED.value


class NearestNodeResult(BaseModel):
    """Returned by the snapping function when finding the nearest graph node."""
    dataset_id: str
    osm_node_id: str
    latitude: float
    longitude: float
    snap_distance_m: float
    snapped: bool  # False if beyond max_snap_distance_m


class WalkingLeg(BaseModel):
    """A single segment in a pedestrian route."""
    from_node_id: str
    to_node_id: str
    from_lat: float
    from_lon: float
    to_lat: float
    to_lon: float
    distance_m: float
    duration_secs: float
    highway_tag: Optional[str] = None
    geometry_json: Optional[str] = None


class WalkingRouteResult(BaseModel):
    """Full pedestrian route between two coordinates."""
    found: bool
    origin_lat: float
    origin_lon: float
    destination_lat: float
    destination_lon: float
    total_distance_m: Optional[float] = None
    total_duration_secs: Optional[float] = None
    total_duration_min: Optional[float] = None
    legs: List[WalkingLeg]
    snap_origin_distance_m: float
    snap_destination_distance_m: float
    dataset_id: str
    source_type: str = WalkingDataProvenance.OSM_DERIVED.value
    attribution: str = ""
    availability: str = "UNKNOWN"
    freshness: str = "UNKNOWN"
    verification_status: str = "SOURCE_SCHEMA_VALIDATED"
    data_quality_status: str = "VALID"
    error: Optional[str] = None


class WalkingRouteRequest(BaseModel):
    """Incoming pedestrian route planning request."""
    origin_lat: float = Field(ge=-90.0, le=90.0)
    origin_lon: float = Field(ge=-180.0, le=180.0)
    destination_lat: float = Field(ge=-90.0, le=90.0)
    destination_lon: float = Field(ge=-180.0, le=180.0)
    dataset_id: Optional[str] = None           # Defaults to active dataset
    walking_speed_mps: float = Field(default=1.2, gt=0.0, le=3.0)
    max_snap_distance_m: float = Field(default=500.0, gt=0.0, le=2000.0)


class RoadRouteRequest(BaseModel):
    dataset_id: str
    origin_lat: float = Field(ge=-90.0, le=90.0)
    origin_lon: float = Field(ge=-180.0, le=180.0)
    destination_lat: float = Field(ge=-90.0, le=90.0)
    destination_lon: float = Field(ge=-180.0, le=180.0)
    max_snap_distance_m: float = Field(default=500.0, gt=0.0, le=2000.0)


class RoadRouteLeg(BaseModel):
    from_node_id: str
    to_node_id: str
    from_lat: float
    from_lon: float
    to_lat: float
    to_lon: float
    distance_m: float
    highway_tag: Optional[str] = None
    geometry_json: Optional[str] = None


class RoadRouteResponse(BaseModel):
    found: bool
    origin_lat: float
    origin_lon: float
    destination_lat: float
    destination_lon: float
    total_distance_m: Optional[float] = None
    legs: List[RoadRouteLeg]
    snap_origin_distance_m: float
    snap_destination_distance_m: float
    dataset_id: str
    source_type: str = WalkingDataProvenance.OSM_DERIVED.value
    attribution: str
    source_url: str
    dataset_timestamp: Optional[str] = None
    availability: str = "UNKNOWN"
    freshness: str = "UNKNOWN"
    verification_status: str = "SOURCE_SCHEMA_VALIDATED"
    data_quality_status: str = "VALID"
    error: Optional[str] = None


class WalkingDataStatusResponse(BaseModel):
    datasets: List[WalkingDatasetSchema]
    total_nodes: int
    total_edges: int
    active_dataset_id: Optional[str]
    production_eligible: bool
