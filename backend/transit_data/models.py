"""
Canonical Pydantic Schemas and SQLAlchemy ORM Models for Transit Data.
Lucknow Transport Data Exchange (LTDE) — Standardized GTFS Static & Realtime Foundations.
Architecture Reference: Delhi OTD + Delhi Transport Stack + Ahmedabad Multimodal Transport.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import Column, String, Float, Integer, Boolean, ForeignKey, Text, Index, UniqueConstraint
from backend.database import Base, get_current_iso_time
from backend.transit_data.constants import (
    TransportMode,
    LocationType,
    TransferType,
    DataProvenance,
    WheelchairAccessibility,
)


# ============================================================================
# SQLAlchemy ORM Models (Composite Keys scoped by dataset_id)
# ============================================================================

class TransitAgencyDB(Base):
    """Normalized TransportAgency model compliant with GTFS agency.txt."""
    __tablename__ = "transit_agencies"

    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    agency_id = Column(String, primary_key=True)
    agency_name = Column(String, nullable=False)
    agency_url = Column(String, nullable=False)
    agency_type = Column(String, default="BUS", nullable=False)  # BUS, METRO, RAIL
    agency_timezone = Column(String, default="Asia/Kolkata", nullable=False)
    agency_lang = Column(String, default="en", nullable=False)
    agency_phone = Column(String, nullable=True)
    agency_fare_url = Column(String, nullable=True)
    source_type = Column(String, default=DataProvenance.OFFICIAL_STATIC.value, nullable=False)


class TransitStopDB(Base):
    """Normalized TransitStop model compliant with GTFS stops.txt."""
    __tablename__ = "transit_stops"

    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    stop_id = Column(String, primary_key=True)
    agency_id = Column(String, nullable=False, index=True)
    stop_code = Column(String, nullable=True)
    stop_name = Column(String, nullable=False, index=True)
    stop_desc = Column(String, nullable=True)
    latitude = Column(Float, nullable=False)   # GTFS stop_lat
    longitude = Column(Float, nullable=False)  # GTFS stop_lon
    zone_id = Column(String, nullable=True)
    stop_url = Column(String, nullable=True)
    stop_type = Column(Integer, default=LocationType.STOP.value, nullable=False)  # GTFS location_type
    parent_station = Column(String, nullable=True, index=True)
    wheelchair_boarding = Column(Integer, default=WheelchairAccessibility.NO_INFO.value, nullable=False)
    platform_code = Column(String, nullable=True)
    verification_status = Column(String, default="VERIFIED", nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    source_type = Column(String, default=DataProvenance.OFFICIAL_STATIC.value, nullable=False)

    @property
    def stop_lat(self) -> float:
        return self.latitude

    @property
    def stop_lon(self) -> float:
        return self.longitude

    @property
    def location_type(self) -> int:
        return self.stop_type


class TransitRouteDB(Base):
    """Normalized TransitRoute model compliant with GTFS routes.txt."""
    __tablename__ = "transit_routes"

    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    route_id = Column(String, primary_key=True)
    agency_id = Column(String, nullable=False, index=True)
    route_short_name = Column(String, nullable=False, index=True)
    route_name = Column(String, nullable=False)  # GTFS route_long_name
    route_desc = Column(String, nullable=True)
    transport_mode = Column(Integer, default=TransportMode.BUS.value, nullable=False)  # GTFS route_type
    route_url = Column(String, nullable=True)
    route_color = Column(String, default="#3b82f6", nullable=False)
    route_text_color = Column(String, default="#ffffff", nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    source_type = Column(String, default=DataProvenance.OFFICIAL_STATIC.value, nullable=False)

    @property
    def route_long_name(self) -> str:
        return self.route_name

    @property
    def route_type(self) -> int:
        return self.transport_mode


class ServiceCalendarDB(Base):
    """Normalized ServiceCalendar model compliant with GTFS calendar.txt."""
    __tablename__ = "transit_calendars"

    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    service_id = Column(String, primary_key=True)
    monday = Column(Integer, default=1, nullable=False)
    tuesday = Column(Integer, default=1, nullable=False)
    wednesday = Column(Integer, default=1, nullable=False)
    thursday = Column(Integer, default=1, nullable=False)
    friday = Column(Integer, default=1, nullable=False)
    saturday = Column(Integer, default=1, nullable=False)
    sunday = Column(Integer, default=1, nullable=False)
    start_date = Column(String, nullable=False)  # YYYYMMDD
    end_date = Column(String, nullable=False)    # YYYYMMDD


class ServiceCalendarDateDB(Base):
    """Normalized ServiceCalendarDate model compliant with GTFS calendar_dates.txt."""
    __tablename__ = "transit_calendar_dates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, default="DEFAULT", nullable=False, index=True)
    service_id = Column(String, index=True, nullable=False)
    date = Column(String, nullable=False)  # YYYYMMDD
    exception_type = Column(Integer, nullable=False)  # 1 = service added, 2 = service removed


class TransitTripDB(Base):
    """Normalized TransitTrip model compliant with GTFS trips.txt."""
    __tablename__ = "transit_trips"

    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    trip_id = Column(String, primary_key=True)
    route_id = Column(String, nullable=False, index=True)
    service_id = Column(String, nullable=False, index=True)
    trip_headsign = Column(String, nullable=True)
    trip_short_name = Column(String, nullable=True)
    direction_id = Column(Integer, default=0, nullable=False)  # 0 or 1
    block_id = Column(String, nullable=True)
    shape_id = Column(String, nullable=True)
    wheelchair_accessible = Column(Integer, default=WheelchairAccessibility.NO_INFO.value, nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    source_type = Column(String, default=DataProvenance.OFFICIAL_STATIC.value, nullable=False)


class TransitStopTimeDB(Base):
    """Normalized StopTime model compliant with GTFS stop_times.txt."""
    __tablename__ = "transit_stop_times"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, default="DEFAULT", nullable=False, index=True)
    trip_id = Column(String, nullable=False, index=True)
    stop_id = Column(String, nullable=False, index=True)
    stop_sequence = Column(Integer, nullable=False)
    arrival_time_secs = Column(Integer, nullable=False)     # Seconds past service midnight (>86400 preserved)
    departure_time_secs = Column(Integer, nullable=False)   # Seconds past service midnight
    arrival_time = Column(String, nullable=False)           # GTFS arrival_time string (e.g. "06:15:00" or "24:15:00")
    departure_time = Column(String, nullable=False)         # GTFS departure_time string
    stop_headsign = Column(String, nullable=True)
    pickup_type = Column(Integer, default=0, nullable=False)
    drop_off_type = Column(Integer, default=0, nullable=False)
    shape_dist_traveled = Column(Float, nullable=True)
    timepoint = Column(Integer, default=1, nullable=False)

    @property
    def arrival_time_str(self) -> str:
        return self.arrival_time

    @property
    def departure_time_str(self) -> str:
        return self.departure_time


class TransitTransferDB(Base):
    """Normalized TransferLink model compliant with GTFS transfers.txt for inter-station transfers."""
    __tablename__ = "transit_transfers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, default="DEFAULT", nullable=False, index=True)
    from_stop_id = Column(String, nullable=False, index=True)
    to_stop_id = Column(String, nullable=False, index=True)
    transfer_type = Column(Integer, default=TransferType.MIN_TIME.value, nullable=False)
    minimum_transfer_time = Column(Integer, default=120, nullable=False)  # in seconds
    walking_distance_m = Column(Float, default=100.0, nullable=False)

    @property
    def min_transfer_time(self) -> int:
        return self.minimum_transfer_time


class TransitShapeDB(Base):
    """Normalized shape trajectory model compliant with GTFS shapes.txt."""
    __tablename__ = "transit_shapes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String, default="DEFAULT", nullable=False, index=True)
    shape_id = Column(String, index=True, nullable=False)
    shape_pt_lat = Column(Float, nullable=False)
    shape_pt_lon = Column(Float, nullable=False)
    shape_pt_sequence = Column(Integer, nullable=False)
    shape_dist_traveled = Column(Float, nullable=True)


class VehiclePositionDB(Base):
    """Normalized VehiclePosition model for real-time AVL & GTFS-Realtime readiness."""
    __tablename__ = "transit_vehicle_positions"

    vehicle_id = Column(String, primary_key=True, index=True)
    dataset_id = Column(String, primary_key=True, default="DEFAULT", index=True)
    trip_id = Column(String, nullable=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    bearing = Column(Float, nullable=True)
    speed = Column(Float, default=0.0, nullable=False)
    observed_at = Column(String, default=get_current_iso_time, nullable=False)
    source_type = Column(String, default=DataProvenance.AUTHORIZED_LIVE.value, nullable=False)


class TransitDatasetDB(Base):
    """Normalized TransitDataset registry managing dataset provenance and isolation."""
    __tablename__ = "transit_datasets"

    dataset_id = Column(String, primary_key=True)
    agency_id = Column(String, nullable=False)
    dataset_name = Column(String, nullable=False)
    source_name = Column(String, nullable=False)
    source_type = Column(String, default=DataProvenance.OFFICIAL_STATIC.value, nullable=False)
    imported_at = Column(String, default=get_current_iso_time, nullable=False)
    valid_from = Column(String, nullable=True)
    valid_until = Column(String, nullable=True)
    verification_status = Column(String, default="VERIFIED", nullable=False)  # VERIFIED, PROVISIONAL, UNVERIFIED, DEMO_ONLY
    is_simulated = Column(Boolean, default=False, nullable=False)
    version = Column(String, default="1.0.0", nullable=False)
    total_routes = Column(Integer, default=0, nullable=False)
    total_stops = Column(Integer, default=0, nullable=False)
    total_trips = Column(Integer, default=0, nullable=False)


class DatasetImportLogDB(Base):
    """Audit log of dataset imports with granular stats, warnings, and error messages."""
    __tablename__ = "dataset_import_logs"

    import_id = Column(String, primary_key=True)
    dataset_id = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False)  # SUCCESS, WARNING, FAILED
    started_at = Column(String, default=get_current_iso_time, nullable=False)
    completed_at = Column(String, default=get_current_iso_time, nullable=False)
    records_imported = Column(Integer, default=0, nullable=False)
    records_rejected = Column(Integer, default=0, nullable=False)
    summary_json = Column(Text, default="{}", nullable=False)


# ============================================================================
# Pydantic Schemas for API Serialization & Validation
# ============================================================================

class AgencySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    agency_id: str
    agency_name: str
    agency_url: str
    agency_type: str = "BUS"
    agency_timezone: str = "Asia/Kolkata"
    agency_lang: str = "en"
    agency_phone: Optional[str] = None
    agency_fare_url: Optional[str] = None
    source_type: str = DataProvenance.OFFICIAL_STATIC.value


class StopSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    stop_id: str
    agency_id: str
    stop_code: Optional[str] = None
    stop_name: str
    stop_desc: Optional[str] = None
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    zone_id: Optional[str] = None
    stop_type: int = LocationType.STOP.value
    parent_station: Optional[str] = None
    wheelchair_boarding: int = WheelchairAccessibility.NO_INFO.value
    platform_code: Optional[str] = None
    verification_status: str = "VERIFIED"
    is_simulated: bool = False
    source_type: str = DataProvenance.OFFICIAL_STATIC.value


class RouteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    route_id: str
    agency_id: str
    route_short_name: str
    route_name: str
    route_desc: Optional[str] = None
    transport_mode: int = TransportMode.BUS.value
    route_url: Optional[str] = None
    route_color: str = "#3b82f6"
    route_text_color: str = "#ffffff"
    is_simulated: bool = False
    source_type: str = DataProvenance.OFFICIAL_STATIC.value


class CalendarSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    service_id: str
    monday: int = 1
    tuesday: int = 1
    wednesday: int = 1
    thursday: int = 1
    friday: int = 1
    saturday: int = 1
    sunday: int = 1
    start_date: str
    end_date: str


class CalendarDateSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    service_id: str
    date: str
    exception_type: int


class TripSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    trip_id: str
    route_id: str
    service_id: str
    trip_headsign: Optional[str] = None
    trip_short_name: Optional[str] = None
    direction_id: int = 0
    block_id: Optional[str] = None
    shape_id: Optional[str] = None
    wheelchair_accessible: int = WheelchairAccessibility.NO_INFO.value
    is_simulated: bool = False
    source_type: str = DataProvenance.OFFICIAL_STATIC.value


class StopTimeSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    trip_id: str
    stop_id: str
    stop_sequence: int
    arrival_time_secs: int
    departure_time_secs: int
    arrival_time: str
    departure_time: str
    stop_headsign: Optional[str] = None
    pickup_type: int = 0
    drop_off_type: int = 0
    shape_dist_traveled: Optional[float] = None
    timepoint: int = 1


class TransferLinkSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    from_stop_id: str
    to_stop_id: str
    transfer_type: int = TransferType.MIN_TIME.value
    minimum_transfer_time: int = 120
    walking_distance_m: float = 100.0


class ShapePointSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    shape_id: str
    shape_pt_lat: float
    shape_pt_lon: float
    shape_pt_sequence: int
    shape_dist_traveled: Optional[float] = None


class VehiclePositionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str = "DEFAULT"
    vehicle_id: str
    trip_id: Optional[str] = None
    latitude: float
    longitude: float
    bearing: Optional[float] = None
    speed: float = 0.0
    observed_at: str
    source_type: str = DataProvenance.AUTHORIZED_LIVE.value


class TransitDatasetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    agency_id: str
    dataset_name: str
    source_name: str
    source_type: str = DataProvenance.OFFICIAL_STATIC.value
    imported_at: str
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    verification_status: str = "VERIFIED"
    is_simulated: bool = False
    version: str = "1.0.0"
    total_routes: int = 0
    total_stops: int = 0
    total_trips: int = 0


class DatasetImportLogSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    import_id: str
    dataset_id: str
    status: str
    started_at: str
    completed_at: str
    records_imported: int
    records_rejected: int
    summary_json: str
