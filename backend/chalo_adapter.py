"""
Chalo Integration Adapter for Rathniti AI.
Provides a clean, modular abstraction layer for passenger-facing transit data.

Safety & Compliance Rules:
- Zero scraping or reverse-engineering of private APIs.
- Explicit labeling: MOCK / SIMULATED vs AUTHORIZED LIVE FEEDS.
- Production-ready interface ready for enterprise API keys when officially partnered.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Literal
from backend.models import ChaloStatus, Vehicle


def get_current_iso_time() -> str:
    return datetime.now(timezone.utc).isoformat()


class ChaloConnector(ABC):
    """Abstract interface for Chalo transit data providers."""

    @abstractmethod
    def get_status(self) -> ChaloStatus:
        """Returns connector operational and authorization status."""
        pass

    @abstractmethod
    def fetch_vehicles(self) -> list[dict]:
        """Fetches normalized vehicle telemetry records."""
        pass


class MockChaloConnector(ChaloConnector):
    """
    Simulated Chalo partner transit feed for Lucknow corridors.
    Provides realistic normalized GTFS-RT style synthetic telemetry.
    """

    def __init__(self):
        self._last_sync = get_current_iso_time()

    def get_status(self) -> ChaloStatus:
        return ChaloStatus(
            provider="MOCK",
            status="SIMULATED_DEMO_READY",
            message="Operating in synthetic Chalo Partner Feed mode for Lucknow urban corridors.",
            data_source="SIMULATED",
            auth_configured=True,
            last_sync=self._last_sync,
            vehicles_synced=5,
        )

    def fetch_vehicles(self) -> list[dict]:
        self._last_sync = get_current_iso_time()
        return [
            {
                "vehicle_id": "RTH-101",
                "route_id": "ROUTE-LKO-101",
                "status": "IN_TRANSIT",
                "latitude": 26.8324,
                "longitude": 80.9220,
                "speed_kmph": 32.5,
                "capacity": 45,
                "data_source": "SIMULATED",
                "last_updated": self._last_sync,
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
                "last_updated": self._last_sync,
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
                "last_updated": self._last_sync,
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
                "last_updated": self._last_sync,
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
                "last_updated": self._last_sync,
            },
        ]


class OfficialChaloConnector(ChaloConnector):
    """
    Official Chalo API client placeholder for enterprise partner integration.
    Strictly gates live data until official partner credentials are provided.
    """

    def __init__(self, api_key: str | None = None, client_id: str | None = None, base_url: str | None = None):
        self.api_key = api_key
        self.client_id = client_id
        self.base_url = base_url or "https://partner-api.chalo.com/v1"
        self._last_sync = "Never"

    def is_configured(self) -> bool:
        return bool(self.api_key and self.client_id)

    def get_status(self) -> ChaloStatus:
        configured = self.is_configured()
        return ChaloStatus(
            provider="OFFICIAL_API",
            status="AUTH_REQUIRED" if not configured else "STANDBY",
            message=(
                "Official enterprise API credentials not configured. "
                "Supply CHALO_API_KEY and CHALO_CLIENT_ID to connect to authorized live feeds."
                if not configured
                else "Authorized enterprise connection configured."
            ),
            data_source="CHALO_PARTNER_FEED" if configured else "SIMULATED",
            auth_configured=configured,
            last_sync=self._last_sync,
            vehicles_synced=0,
        )

    def fetch_vehicles(self) -> list[dict]:
        if not self.is_configured():
            raise PermissionError("Cannot fetch live Chalo telemetry without authorized enterprise credentials.")
        # Future live integration hook (when partner API contract is active)
        return []


class ChaloAdapterService:
    """Manages active connector provider and normalizes transit data."""

    def __init__(self):
        self.mock_connector = MockChaloConnector()
        self.official_connector = OfficialChaloConnector()
        self.active_provider: Literal["MOCK", "OFFICIAL_API"] = "MOCK"

    def set_provider(self, provider: Literal["MOCK", "OFFICIAL_API"]):
        self.active_provider = provider

    def get_connector(self) -> ChaloConnector:
        if self.active_provider == "OFFICIAL_API":
            return self.official_connector
        return self.mock_connector

    def get_status(self) -> ChaloStatus:
        return self.get_connector().get_status()

    def sync_vehicles(self) -> list[Vehicle]:
        raw = self.get_connector().fetch_vehicles()
        return [Vehicle(**item) for item in raw]


chalo_adapter = ChaloAdapterService()
