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
# Plausible demo locations within Lucknow, Uttar Pradesh (Charbagh, Hazratganj, Gomti Nagar, Alambagh, Munshi Pulia)
# Clearly labeled SIMULATED: synthetic demo records only, no live transit feeds.
INITIAL_SIMULATED_FLEET: list[dict] = [
    {
        "vehicle_id": "RTH-101",
        "route_id": "ROUTE-LKO-101",
        "status": "IN_TRANSIT",
        "latitude": 26.8324,
        "longitude": 80.9220,
        "speed_kmph": 32.5,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-102",
        "route_id": "ROUTE-LKO-101",
        "status": "STOPPED",
        "latitude": 26.8530,
        "longitude": 80.9450,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-103",
        "route_id": "ROUTE-LKO-204",
        "status": "IN_TRANSIT",
        "latitude": 26.8500,
        "longitude": 81.0000,
        "speed_kmph": 38.0,
        "capacity": 50,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-104",
        "route_id": "ROUTE-LKO-308",
        "status": "IDLE",
        "latitude": 26.8150,
        "longitude": 80.9000,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-105",
        "route_id": "ROUTE-LKO-308",
        "status": "IN_TRANSIT",
        "latitude": 26.8850,
        "longitude": 80.9950,
        "speed_kmph": 27.5,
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
