"""
Data models and validation for Rathniti AI fleet management.
Milestone 2: Simulated Fleet & Coordinate/Speed Validation.
"""

import math
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class Vehicle(BaseModel):
    """
    Vehicle representation in Rathniti AI.
    All sample vehicles in this prototype are explicitly marked as SIMULATED.
    """
    vehicle_id: str = Field(..., description="Stable identifier, e.g., RTH-101")
    route_id: str = Field(..., description="Assigned demo route identifier, e.g., ROUTE-LKO-101")
    status: Literal["IN_TRANSIT", "STOPPED", "IDLE", "MAINTENANCE"] = Field(
        default="IN_TRANSIT",
        description="Current operational status (simulated)"
    )
    latitude: float = Field(..., description="GPS Latitude in degrees (-90.0 to 90.0)")
    longitude: float = Field(..., description="GPS Longitude in degrees (-180.0 to 180.0)")
    speed_kmph: float = Field(..., description="Vehicle speed in km/h (0.0 to 150.0)")
    capacity: int = Field(default=45, description="Vehicle passenger capacity")
    data_source: Literal["SIMULATED", "REAL", "AUTHORIZED_LIVE", "OFFICIAL_STATIC"] = Field(
        default="SIMULATED",
        description="Explicit source label indicating this is synthetic data"
    )
    last_updated: str = Field(..., description="ISO 8601 timestamp of last simulated update")

    # Source-Aware Provenance (Phase 2)
    source_type: Literal["OFFICIAL_STATIC", "AUTHORIZED_LIVE", "MANUAL_VERIFIED", "SIMULATED"] = Field(
        default="SIMULATED",
        description="Source classification"
    )
    source_name: str = Field(
        default="SYNTHETIC_PROTOTYPE_TICKER",
        description="Originating feed or dataset identifier"
    )
    fetched_at: str | None = Field(default=None, description="Timestamp when Rathniti ingested the record")
    observed_at: str | None = Field(default=None, description="Actual physical observation timestamp")
    data_quality: Literal["VERIFIED", "PROVISIONAL", "ESTIMATED", "DEGRADED"] = Field(
        default="ESTIMATED",
        description="Quality and freshness grade"
    )
    is_simulated: bool = Field(
        default=True,
        description="Explicit flag: True if synthetic, False if empirical real data"
    )
    provenance: dict | None = None

    @field_validator("latitude", mode="before")
    @classmethod
    def validate_latitude(cls, v: object) -> float:
        if isinstance(v, bool):
            raise ValueError("Latitude cannot be a boolean")
        try:
            val = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            raise ValueError("Latitude must be a valid numerical value")
        if not math.isfinite(val):
            raise ValueError("Latitude must be a finite numerical value")
        if not (-90.0 <= val <= 90.0):
            raise ValueError(f"Latitude {val} must be between -90.0 and 90.0 degrees")
        return val

    @field_validator("longitude", mode="before")
    @classmethod
    def validate_longitude(cls, v: object) -> float:
        if isinstance(v, bool):
            raise ValueError("Longitude cannot be a boolean")
        try:
            val = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            raise ValueError("Longitude must be a valid numerical value")
        if not math.isfinite(val):
            raise ValueError("Longitude must be a finite numerical value")
        if not (-180.0 <= val <= 180.0):
            raise ValueError(f"Longitude {val} must be between -180.0 and 180.0 degrees")
        return val

    @field_validator("speed_kmph", mode="before")
    @classmethod
    def validate_speed(cls, v: object) -> float:
        if isinstance(v, bool):
            raise ValueError("Speed cannot be a boolean")
        try:
            val = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            raise ValueError("Speed must be a valid numerical value")
        if not math.isfinite(val):
            raise ValueError("Speed must be a finite numerical value")
        if val < 0.0 or val > 150.0:
            raise ValueError(f"Speed {val} km/h must be non-negative and <= 150.0 km/h")
        return val




class FleetResponse(BaseModel):
    """API response envelope for GET /vehicles."""
    total: int
    data_source: Literal["SIMULATED"] = "SIMULATED"
    vehicles: list[Vehicle]


class VehicleCreateUpdate(BaseModel):
    """Schema for creating or updating a vehicle."""
    route_id: str
    status: Literal["IN_TRANSIT", "STOPPED", "IDLE", "MAINTENANCE"] = "IN_TRANSIT"
    latitude: float
    longitude: float
    speed_kmph: float
    capacity: int = 45


class Stop(BaseModel):
    stop_id: str
    route_id: str
    name: str
    sequence: int
    latitude: float
    longitude: float
    source_type: Literal["OFFICIAL_STATIC", "AUTHORIZED_LIVE", "MANUAL_VERIFIED", "SIMULATED"] = "SIMULATED"
    source_name: str = "RATHNITI_STOP_SPEC"
    is_simulated: bool = True


class Route(BaseModel):
    route_id: str
    name: str
    origin: str
    destination: str
    distance_km: float
    base_cycle_time_min: int
    color: str
    depot_name: str = "Gomti Nagar Depot"
    operating_hours: str = "06:15 - 20:00"
    scheduled_frequency_min: int = 9
    source_type: Literal["OFFICIAL_STATIC", "AUTHORIZED_LIVE", "MANUAL_VERIFIED", "SIMULATED"] = "SIMULATED"
    source_name: str = "RATHNITI_CORRIDOR_SPEC"
    is_simulated: bool = True
    stops: list[Stop] = []


class RouteListResponse(BaseModel):
    total: int
    data_source: str = "SIMULATED"
    routes: list[Route]


# ================= REAL GPS / AVL TELEMETRY SCHEMAS =================

class GPSLocationPayload(BaseModel):
    """Payload for real GPS/AVL vehicle telemetry ingestion (Phase 4)."""
    vehicle_id: str = Field(..., description="Unique vehicle registration or fleet ID, e.g., UP-32-LCT-101")
    route_id: str = Field(..., description="Mapped route ID, e.g., LCTSL-101")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    speed_kmph: float = Field(..., description="Current speed in km/h")
    timestamp: str = Field(..., description="ISO 8601 GPS observation timestamp")
    source_type: Literal["AUTHORIZED_LIVE", "MANUAL_VERIFIED", "SIMULATED"] = Field(
        default="AUTHORIZED_LIVE",
        description="Source classification"
    )
    source_name: str = Field(default="CHALO_AUTHORIZED_AVL", description="Name of authorized provider, e.g., CHALO_AUTHORIZED_AVL or LCTSL_AVL_GATEWAY")
    driver_consent_verified: bool = Field(default=True, description="Flag confirming authorization for telemetry ingestion")
    device_id: str | None = Field(default=None, description="Hardware or mobile app identifier")
    source_id: str | None = Field(default=None, description="Registered provider source identifier; never inferred")
    record_identifier: str | None = Field(default=None, description="Stable provider event identifier; never generated")
    accuracy_meters: float | None = Field(default=None, ge=0, description="Provider-reported horizontal accuracy, when supplied")


class GPSLocationResponse(BaseModel):
    status: str
    vehicle_id: str
    route_id: str
    mapped_stop_id: str | None
    is_stale: bool
    data_quality: Literal["VERIFIED", "PROVISIONAL", "ESTIMATED", "DEGRADED", "DUPLICATE", "OUT_OF_ORDER"]
    source_type: str
    message: str
    provenance: dict | None = None


# ================= REAL ETA ENGINE SCHEMAS =================

class ETAResponse(BaseModel):
    """Real ETA prediction based on physical telemetry and timetables (Phase 5)."""
    route_id: str
    stop_id: str
    stop_name: str
    vehicle_id: str | None = None
    eta_minutes: int | None = None
    eta_display: str
    confidence_score: float = Field(..., description="0.0 to 1.0 confidence rating")
    data_freshness_seconds: int | None = None
    source_of_information: str
    is_live_tracking: bool
    is_stale: bool
    observed_at: str | None = None
    data_source: str = "OFFICIAL_STATIC"


# ================= TIMETABLE SCHEMAS =================

class TimetableEntry(BaseModel):
    departure_time: str
    direction: str
    origin: str
    destination: str
    frequency_min: int


class RouteTimetableResponse(BaseModel):
    route_id: str
    route_name: str
    operating_hours: str
    frequency_min: int
    depot: str
    source_type: str
    source_name: str
    is_simulated: bool
    entries: list[TimetableEntry]


# ================= REAL PASSENGER DEMAND SURVEY SCHEMAS =================

class DemandSurveyPayload(BaseModel):
    """Privacy-conscious passenger count survey record without PII (Phase 6)."""
    route_id: str
    stop_id: str
    time_window: str = Field(..., description="e.g. 08:00-09:00")
    boardings_count: int
    alightings_count: int
    survey_method: Literal["MANUAL_TALLY", "TICKETING_RECORDS", "APC"] = "MANUAL_TALLY"
    source_name: str = Field(default="LCTSL_CONDUCTOR_SURVEY")



class RouteDemand(BaseModel):
    route_id: str
    hourly_passenger_demand: int
    is_peak: bool
    underutilized: bool
    overcrowded: bool
    data_source: Literal["SIMULATED"] = "SIMULATED"
    last_updated: str


class DemandResponse(BaseModel):
    total_hourly_demand: int
    routes_demand: list[RouteDemand]
    data_source: Literal["SIMULATED"] = "SIMULATED"


class AllocationPlan(BaseModel):
    route_id: str
    assigned_vehicle_ids: list[str]
    current_headway_min: float
    optimized_headway_min: float
    passenger_demand: int
    unallocated_demand: int
    expected_utilization_pct: float
    estimated_waiting_time_min: float


class DemandForecastInput(BaseModel):
    """Explicit ML demand forecast input contract for FleetOptimizer."""
    route_id: str
    horizon_min: int
    predicted_demand: float
    generated_at: str
    source_provenance: str


class OptimizationResult(BaseModel):
    before_avg_waiting_time_min: float
    after_avg_waiting_time_min: float
    improvement_pct: float
    total_emissions_saved_kg: float
    allocations: list[AllocationPlan]
    explanations: list[str]
    current_allocation: dict[str, list[str]] = Field(default_factory=dict)
    recommended_allocation: dict[str, list[str]] = Field(default_factory=dict)
    constraints: list[str] = Field(default_factory=list)
    objective_value: float = 0.0
    optimization_status: str = "FEASIBLE"
    demand_forecast_used: bool = False
    data_source: Literal["SIMULATED"] = "SIMULATED"
    timestamp: str


class ChaloStatus(BaseModel):
    provider: Literal["MOCK", "OFFICIAL_API"]
    status: str
    message: str
    data_source: Literal["SIMULATED", "CHALO_PARTNER_FEED"]
    auth_configured: bool
    last_sync: str
    vehicles_synced: int


# ================= PASSENGER SCHEMAS =================

class NearbyStop(BaseModel):
    stop_id: str
    name: str
    route_id: str
    distance_m: int
    walking_time_min: int
    latitude: float
    longitude: float


class NearbyBus(BaseModel):
    vehicle_id: str
    route_id: str
    route_name: str
    status: str
    speed_kmph: float
    distance_m: int
    eta_min: int
    occupancy: Literal["LOW", "MODERATE", "HIGH"]


class NearbyResponse(BaseModel):
    user_lat: float
    user_lon: float
    nearby_stops: list[NearbyStop]
    nearby_buses: list[NearbyBus]
    data_source: Literal["SIMULATED"] = "SIMULATED"


class JourneyLeg(BaseModel):
    route_id: str
    route_name: str
    from_stop: str
    to_stop: str
    stops_count: int
    duration_min: int
    color: str


class JourneyOption(BaseModel):
    journey_id: str
    origin: str
    destination: str
    total_duration_min: int
    transfers: int
    legs: list[JourneyLeg]
    walking_distance_m: int
    fare_inr: int
    crowd_level: Literal["LOW", "MODERATE", "HIGH"]
    badge: str | None = None


class JourneyPlanResponse(BaseModel):
    origin: str
    destination: str
    options: list[JourneyOption]
    data_source: str = "UNKNOWN"
    availability: Literal["LIVE", "DELAYED", "STALE", "UNAVAILABLE", "UNKNOWN"] = "UNKNOWN"
    freshness: Literal["LIVE", "DELAYED", "STALE", "UNAVAILABLE", "UNKNOWN"] = "UNKNOWN"
    source_name: str | None = None
    last_updated: str | None = None
    message: str | None = None


class UpcomingStopETA(BaseModel):
    stop_id: str
    name: str
    sequence: int
    eta_min: int


class BusDetailResponse(BaseModel):
    vehicle_id: str
    route_id: str
    route_name: str
    status: str
    speed_kmph: float
    latitude: float
    longitude: float
    capacity: int
    current_occupancy: int
    available_seats: int
    crowd_level: Literal["LOW", "MODERATE", "HIGH"]
    next_stop: str
    next_stop_eta_min: int
    upcoming_stops: list[UpcomingStopETA]
    alternative_recommendation: str | None = None
    data_source: Literal["SIMULATED"] = "SIMULATED"


class OccupancyInfo(BaseModel):
    vehicle_id: str
    route_id: str
    capacity: int
    occupied_seats: int
    available_seats: int
    occupancy_pct: float
    crowd_level: Literal["LOW", "MODERATE", "HIGH"]
    alternative_bus_id: str | None = None


class OccupancyResponse(BaseModel):
    vehicles: list[OccupancyInfo]
    data_source: Literal["SIMULATED"] = "SIMULATED"


class ServiceAlert(BaseModel):
    alert_id: str
    title: str
    description: str
    severity: Literal["INFO", "WARNING", "SUCCESS"]
    corridor: str
    timestamp: str


class AlertsResponse(BaseModel):
    alerts: list[ServiceAlert]
    data_source: Literal["SIMULATED"] = "SIMULATED"


# ================= CHALO INTEGRATION READINESS V2 SCHEMAS =================

class ChaloCredentials(BaseModel):
    """
    Enterprise credentials configuration.
    URLs default to empty/configurable placeholders. Never hardcode unverified vendor URLs as facts.
    """
    client_id: str | None = None
    client_secret: str | None = None
    api_key: str | None = None
    token_url: str = Field(
        default="",
        description="Configurable OAuth token URL. Left empty until officially provided by Chalo Mobility."
    )
    base_url: str = Field(
        default="",
        description="Configurable partner API base URL. Left empty until officially provided by Chalo Mobility."
    )
    auth_mode: Literal["API_KEY", "OAUTH2"] = "OAUTH2"


class ChaloTelemetryPacket(BaseModel):
    vehicle_id: str
    route_code: str
    latitude: float
    longitude: float
    speed_kmph: float = 0.0
    heading: float | None = None
    timestamp: str
    trip_id: str | None = None
    source_id: str | None = None
    record_identifier: str | None = None


class ChaloVehicleMapping(BaseModel):
    external_vehicle_id: str
    internal_vehicle_id: str
    registration_number: str | None = None
    assigned_route_id: str
    depot_name: str
    status: str
    data_classification: Literal["DEMONSTRATION_DATA", "AUTHORIZED_PILOT", "PRODUCTION"] = Field(
        default="DEMONSTRATION_DATA",
        description="Explicit classification: DEMONSTRATION_DATA until actual physical bus is provisioned"
    )


class ChaloHealthReport(BaseModel):
    provider: str
    connection_state: Literal["DISCONNECTED", "AUTH_REQUIRED", "CONNECTING", "LIVE_ACTIVE", "DEGRADED_STALE", "RATE_LIMITED", "ERROR"]
    auth_configured: bool
    base_url: str
    last_sync: str
    vehicles_tracked: int
    telemetry_rate_per_min: float
    consecutive_failures: int
    error_message: str | None = None
    pilot_route_id: str = "LCTSL-101"
    source_type: str


# ================= ETA ACCURACY & VALIDATION SCHEMAS =================

class ETAObservationCreate(BaseModel):
    route_id: str
    stop_id: str
    vehicle_id: str
    predicted_eta_minutes: float
    actual_arrival_minutes: float
    prediction_timestamp: str
    observed_arrival_timestamp: str
    calculation_basis: str = "LIVE_GPS_CORRIDOR_SPEED"
    telemetry_age_seconds: int = 0
    confidence_score: float = 0.90
    source_type: str = "AUTHORIZED_LIVE"


class ETAQualityReport(BaseModel):
    total_observations: int
    mean_absolute_error_minutes: float
    median_absolute_error_minutes: float
    prediction_coverage_pct: float
    average_telemetry_freshness_seconds: float
    confidence_calibration: dict[str, float]
    insufficient_data: bool
    accuracy_status: str
    data_source: str
    note: str


