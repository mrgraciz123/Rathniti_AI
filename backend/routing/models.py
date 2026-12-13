"""Pydantic models for Trajectory Prediction, Multimodal RAPTOR Routing, and Opportunistic Engine."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


ProvenanceLabel = Literal[
    "OFFICIAL_STATIC",
    "AUTHORIZED_LIVE",
    "MANUAL_VERIFIED",
    "SIMULATED",
    "UNVERIFIED",
    "UNAVAILABLE",
]

AvailabilityState = Literal[
    "AVAILABLE",
    "LIMITED_CAPACITY",
    "DELAYED",
    "UNAVAILABLE",
    "UNKNOWN",
]

LegMode = Literal["BUS", "METRO", "WALK"]


# =============================================================================
# MODULE A — PREDICTIVE BUS TRAJECTORY MODELS
# =============================================================================

class PredictedStopArrival(BaseModel):
    vehicle_id: str
    route_id: str
    stop_id: str
    stop_name: str
    stop_sequence: int
    latitude: float
    longitude: float
    predicted_arrival: Optional[str] = None
    eta_minutes: Optional[float] = None
    estimated_delay_seconds: Optional[int] = None
    confidence: Optional[float] = None
    prediction_method: str
    provenance: ProvenanceLabel
    generated_at: str


class VehicleTrajectoryResponse(BaseModel):
    vehicle_id: str
    route_id: str
    status: str
    latitude: float
    longitude: float
    speed_kmph: float
    direction: str
    predicted_route_stops: list[PredictedStopArrival]
    confidence: Optional[float] = None
    provenance: ProvenanceLabel
    generated_at: str
    valid_until: str
    availability: str
    message: Optional[str] = None


# =============================================================================
# MODULES B & C — MULTIMODAL & OPPORTUNISTIC JOURNEY MODELS
# =============================================================================

class JourneyStopRef(BaseModel):
    stop_id: str
    stop_name: str
    latitude: float
    longitude: float


class JourneyLeg(BaseModel):
    mode: LegMode
    route_id: Optional[str] = None
    route_name: Optional[str] = None
    trip_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    boarding_stop: JourneyStopRef
    alighting_stop: JourneyStopRef
    departure_time: str
    arrival_time: str
    expected_duration_minutes: float
    distance_meters: float = 0.0
    availability: AvailabilityState = "UNKNOWN"
    estimated_delay_seconds: int = 0
    provenance: ProvenanceLabel = "UNAVAILABLE"
    is_approximate_geometry: bool = False
    path_coords: list[list[float]] = Field(default_factory=list)


class JourneyCandidate(BaseModel):
    journey_id: str
    origin: str
    destination: str
    departure_time: str
    estimated_arrival_time: str
    total_duration_minutes: float
    walking_duration_minutes: float
    waiting_duration_minutes: float
    transit_duration_minutes: float
    walking_distance_meters: float
    transfer_count: int
    transport_legs: list[JourneyLeg]
    boarding_stops: list[JourneyStopRef]
    alighting_stops: list[JourneyStopRef]
    interchange_points: list[JourneyStopRef]
    availability: AvailabilityState
    feasibility_status: Literal["FEASIBLE", "INFEASIBLE", "UNAVAILABLE"]
    provenance: ProvenanceLabel
    score: float = 0.0
    is_alternative_boarding: bool = False
    alternative_boarding_note: Optional[str] = None
    explanations: list[str] = Field(default_factory=list)
    sustainability: Optional[dict] = None


class JourneyPreferences(BaseModel):
    max_walking_distance_m: float = Field(default=800.0, ge=50.0, le=5000.0)
    max_transfers: int = Field(default=2, ge=0, le=4)
    prefer_fewer_transfers: bool = False
    prefer_shorter_duration: bool = True
    accessibility_required: bool = False
    allowed_modes: list[LegMode] = Field(default_factory=lambda: ["BUS", "METRO", "WALK"])


class ScoringWeights(BaseModel):
    """Normalized multi-criteria scoring weights (higher score = worse cost)."""
    duration_weight: float = 0.40
    waiting_weight: float = 0.20
    walking_weight: float = 0.15
    transfer_weight: float = 0.15
    reliability_weight: float = 0.10


class RecommendJourneyRequest(BaseModel):
    origin: Optional[str] = None
    destination: Optional[str] = None
    origin_lat: Optional[float] = None
    origin_lon: Optional[float] = None
    destination_lat: Optional[float] = None
    destination_lon: Optional[float] = None
    departure_time: Optional[str] = None  # HH:MM or HH:MM:SS (defaults to 08:00 for deterministic demo)
    preferences: JourneyPreferences = Field(default_factory=JourneyPreferences)
    weights: Optional[ScoringWeights] = None
    scenario: Literal[
        "normal",
        "bus_delay",
        "missed_transfer",
        "alternative_boarding",
        "service_disruption",
        "high_demand",
    ] = "normal"


class RecommendJourneyResponse(BaseModel):
    journey_id: Optional[str] = None
    availability: AvailabilityState
    provenance: ProvenanceLabel
    walking_graph_imported: bool = False
    recommended_journey: Optional[JourneyCandidate] = None
    alternatives: list[JourneyCandidate] = Field(default_factory=list)
    rejected_count: int = 0
    missing_dependencies: list[str] = Field(default_factory=list)
    demand_context: Optional[dict] = None
    message: str


class RecalculateJourneyRequest(BaseModel):
    journey_id: str
    origin: Optional[str] = None
    destination: Optional[str] = None
    origin_lat: Optional[float] = None
    origin_lon: Optional[float] = None
    destination_lat: Optional[float] = None
    destination_lon: Optional[float] = None
    departure_time: Optional[str] = None
    preferences: Optional[JourneyPreferences] = None
    scenario: Literal[
        "normal",
        "bus_delay",
        "missed_transfer",
        "alternative_boarding",
        "service_disruption",
        "high_demand",
    ] = "normal"
    stability_threshold: float = Field(default=0.08, ge=0.0, le=1.0)


class RecalculateJourneyResponse(BaseModel):
    journey_id: str
    recalculated: bool
    recommendation_changed: bool
    reason_code: str = "UNKNOWN_REASON"
    reason: str
    original_journey: Optional[JourneyCandidate] = None
    previous_journey: Optional[JourneyCandidate] = None
    recommended_journey: Optional[JourneyCandidate] = None
    alternatives: list[JourneyCandidate] = Field(default_factory=list)
    provenance: ProvenanceLabel
    availability: AvailabilityState
