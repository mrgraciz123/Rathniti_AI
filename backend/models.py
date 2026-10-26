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
    data_source: Literal["SIMULATED"] = Field(
        default="SIMULATED",
        description="Explicit source label indicating this is synthetic data"
    )
    last_updated: str = Field(..., description="ISO 8601 timestamp of last simulated update")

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
