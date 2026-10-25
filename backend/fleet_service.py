"""
Fleet management service and in-memory simulated dataset.
Provides five clearly labeled simulated vehicles for Milestone 2.
"""

from datetime import datetime, timezone
from backend.models import Vehicle, FleetResponse


def get_current_iso_time() -> str:
    """Helper returning current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


# Five simulated vehicles with representative coordinates and operational statuses
INITIAL_SIMULATED_FLEET: list[dict] = [
    {
        "vehicle_id": "RTH-101",
        "route_id": "ROUTE-101",
        "status": "IN_TRANSIT",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "speed_kmph": 34.5,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-102",
        "route_id": "ROUTE-101",
        "status": "STOPPED",
        "latitude": 28.5672,
        "longitude": 77.2100,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-103",
        "route_id": "ROUTE-204",
        "status": "IN_TRANSIT",
        "latitude": 28.5494,
        "longitude": 77.2001,
        "speed_kmph": 42.0,
        "capacity": 50,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-104",
        "route_id": "ROUTE-308",
        "status": "IDLE",
        "latitude": 28.5562,
        "longitude": 77.1000,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-105",
        "route_id": "ROUTE-308",
        "status": "IN_TRANSIT",
        "latitude": 28.6315,
        "longitude": 77.2167,
        "speed_kmph": 28.0,
        "capacity": 40,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
]


class FleetService:
    """Manages simulated vehicle state."""

    def __init__(self):
        # Validate each item through the Vehicle Pydantic model
        self._vehicles: list[Vehicle] = [
            Vehicle(**data) for data in INITIAL_SIMULATED_FLEET
        ]

    def list_vehicles(self) -> FleetResponse:
        """Returns all simulated vehicles with metadata envelope."""
        return FleetResponse(
            total=len(self._vehicles),
            data_source="SIMULATED",
            vehicles=self._vehicles,
        )


fleet_service = FleetService()
