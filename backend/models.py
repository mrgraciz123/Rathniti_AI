"""
Data models and validation for Rathniti AI fleet management.
Milestone 2: Simulated Fleet & Coordinate/Speed Validation.
"""

from typing import Literal
from pydantic import BaseModel, Field, field_validator


class Vehicle(BaseModel):
    """
    Vehicle representation in Rathniti AI.
    All sample vehicles in this prototype are explicitly marked as SIMULATED.
    """
    vehicle_id: str = Field(..., description="Stable identifier, e.g., RTH-101")
    route_id: str = Field(..., description="Assigned demo route identifier, e.g., ROUTE-101")
    status: Literal["IN_TRANSIT", "STOPPED", "IDLE", "MAINTENANCE"] = Field(
        default="IN_TRANSIT",
        description="Current operational status (simulated)"
    )
    latitude: float = Field(..., description="GPS Latitude in degrees (-90.0 to 90.0)")
    longitude: float = Field(..., description="GPS Longitude in degrees (-180.0 to 180.0)")
    speed_kmph: float = Field(..., description="Vehicle speed in km/h (0.0 to 150.0)")
    capacity: int = Field(default=45, description="Vehicle passenger capacity")
    data_source: Literal["SIMULATED"] = Field(
        default="SIMULATED",
        description="Explicit source label indicating this is synthetic data"
    )
    last_updated: str = Field(..., description="ISO 8601 timestamp of last simulated update")

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if not (-90.0 <= v <= 90.0):
            raise ValueError(f"Latitude {v} must be between -90.0 and 90.0 degrees")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if not (-180.0 <= v <= 180.0):
            raise ValueError(f"Longitude {v} must be between -180.0 and 180.0 degrees")
        return v

    @field_validator("speed_kmph")
    @classmethod
    def validate_speed(cls, v: float) -> float:
        if v < 0.0 or v > 150.0:
            raise ValueError(f"Speed {v} km/h must be non-negative and <= 150.0 km/h")
        return v


class FleetResponse(BaseModel):
    """API response envelope for GET /vehicles."""
    total: int
    data_source: Literal["SIMULATED"] = "SIMULATED"
    vehicles: list[Vehicle]
