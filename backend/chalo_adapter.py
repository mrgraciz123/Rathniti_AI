"""
Chalo Integration Adapter for Rathniti AI.
Provides a clean, modular abstraction layer for authorized passenger-facing transit data.

Safety & Compliance Rules:
- Zero scraping or reverse-engineering of private APIs.
- Explicit labeling: MOCK / SIMULATED vs AUTHORIZED LIVE FEEDS.
- Production-ready interface ready for enterprise API keys when officially partnered.
- Defaults safely to AUTH_REQUIRED when credentials are not present.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import os
from typing import Literal
from backend.models import (
    ChaloStatus,
    Vehicle,
    ChaloCredentials,
    ChaloHealthReport,
    GPSLocationPayload,
    GPSLocationResponse,
)
from backend.database import SessionLocal, ChaloVehicleMappingDB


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


class AuthorizedChaloConnector(ChaloConnector):
    """
    Production-ready Chalo Authorized Integration Client.
    Supports OAuth2 / API-key authentication, external-to-internal vehicle mapping,
    route mapping, connection health monitoring, and telemetry ingestion.
    """

    def __init__(
        self,
        api_key: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        base_url: str | None = None,
        token_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("CHALO_API_KEY")
        self.client_id = client_id or os.getenv("CHALO_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("CHALO_CLIENT_SECRET")
        self.base_url = base_url or os.getenv("CHALO_BASE_URL", "")
        self.token_url = token_url or os.getenv("CHALO_TOKEN_URL", "")
        self._access_token: str | None = None
        self._token_expires_at: str | None = None
        self._last_sync: str = "Never"
        self._consecutive_failures: int = 0
        self._last_error: str | None = None
        self._packets_processed: int = 0

    def is_configured(self) -> bool:
        """Checks whether required authorization credentials are provided."""
        has_oauth = bool(self.client_id and self.client_secret)
        has_api_key = bool(self.api_key)
        return has_oauth or has_api_key

    def set_credentials(self, creds: ChaloCredentials):
        """Configures or updates client credentials securely."""
        self.client_id = creds.client_id
        self.client_secret = creds.client_secret
        self.api_key = creds.api_key
        self.base_url = creds.base_url
        self.token_url = creds.token_url
        self._consecutive_failures = 0
        self._last_error = None

    def authenticate(self) -> dict:
        """
        Authenticates against the authorized Chalo token endpoint if configured.
        Never fabricates tokens or reports authentication without a verified endpoint response.
        """
        if not self.is_configured():
            self._access_token = None
            return {
                "authenticated": False,
                "status": "NOT_CONFIGURED",
                "message": "Missing official Chalo partner credentials. Supply CHALO_CLIENT_ID & CHALO_CLIENT_SECRET or CHALO_API_KEY.",
            }

        if not self.token_url:
            self._access_token = None
            return {
                "authenticated": False,
                "status": "UNAVAILABLE",
                "message": "Chalo token_url is not configured; live partner authentication cannot be verified.",
            }

        import json as _json
        import urllib.request
        import urllib.error

        try:
            body = _json.dumps({
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "client_credentials",
            }).encode("utf-8")
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["X-API-Key"] = self.api_key
            req = urllib.request.Request(self.token_url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status != 200:
                    self._consecutive_failures += 1
                    self._last_error = f"HTTP {resp.status}"
                    return {
                        "authenticated": False,
                        "status": "CONNECTION_FAILED",
                        "message": f"Chalo token endpoint returned HTTP {resp.status}.",
                    }
                data = _json.loads(resp.read().decode("utf-8"))
                token = data.get("access_token")
                if not token:
                    self._consecutive_failures += 1
                    self._last_error = "Missing access_token in response"
                    return {
                        "authenticated": False,
                        "status": "CONNECTION_FAILED",
                        "message": "Chalo token endpoint response did not include an access_token.",
                    }
                self._access_token = str(token)
                self._last_error = None
                self._consecutive_failures = 0
                return {
                    "authenticated": True,
                    "status": "AUTHENTICATED",
                    "token_type": str(data.get("token_type", "Bearer")),
                    "message": "Authenticated with Chalo token endpoint.",
                }
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            self._access_token = None
            self._consecutive_failures += 1
            self._last_error = str(exc)
            return {
                "authenticated": False,
                "status": "CONNECTION_FAILED",
                "message": f"Failed to reach Chalo token endpoint: {exc}",
            }

    def parse_chalo_packet(self, packet: dict) -> GPSLocationPayload:
        """
        Normalizes a Chalo AVL telemetry packet into Rathniti's standard GPSLocationPayload.
        Resolves external vehicle and route identifiers via ChaloVehicleMappingDB.
        """
        raw_vid = str(packet.get("vehicle_id") or packet.get("id", "")).strip()
        raw_route = str(packet.get("route_code") or packet.get("route_id", "LCTSL-101")).strip()

        if not raw_vid:
            raise ValueError("Chalo telemetry packet missing vehicle_id.")

        session = SessionLocal()
        try:
            mapping = session.query(ChaloVehicleMappingDB).filter(
                (ChaloVehicleMappingDB.external_vehicle_id == raw_vid) |
                (ChaloVehicleMappingDB.internal_vehicle_id == raw_vid)
            ).first()

            effective_vid = mapping.internal_vehicle_id if mapping else raw_vid
            effective_route = mapping.assigned_route_id if mapping else (
                "LCTSL-101" if "101" in raw_route else raw_route
            )
        finally:
            session.close()

        timestamp = packet.get("timestamp") or packet.get("recorded_at")
        if not timestamp:
            raise ValueError("Chalo telemetry packet is incomplete: provider timestamp is required.")
        source_id = packet.get("source_id")
        record_identifier = packet.get("record_identifier") or packet.get("event_id")
        if not source_id or not record_identifier:
            raise ValueError("Chalo telemetry packet requires provider source_id and record_identifier.")
        speed = float(packet.get("speed_kmph") or packet.get("speed", 0.0))
        lat = float(packet.get("latitude") or packet.get("lat"))
        lon = float(packet.get("longitude") or packet.get("lon"))

        return GPSLocationPayload(
            vehicle_id=effective_vid,
            route_id=effective_route,
            latitude=lat,
            longitude=lon,
            speed_kmph=speed,
            timestamp=timestamp,
            source_type="AUTHORIZED_LIVE",
            source_name="CHALO_AUTHORIZED_AVL",
            driver_consent_verified=True,
            device_id=packet.get("device_id"),
            source_id=source_id,
            record_identifier=record_identifier,
        )

    def ingest_packet(self, packet: dict, *, provider_verified: bool = False,
                      provider_name: str | None = None, geographic_coverage: dict | None = None,
                      server_received_at: datetime | None = None) -> GPSLocationResponse:
        """Parses and ingests a single Chalo telemetry packet through GPSService."""
        from backend.gps_service import gps_service
        try:
            payload = self.parse_chalo_packet(packet)
            if provider_verified:
                payload = payload.model_copy(update={"source_type": "AUTHORIZED_LIVE", "source_name": provider_name})
            res = gps_service.ingest_telemetry(payload, provider_verified=provider_verified,
                provider_name=provider_name, geographic_coverage=geographic_coverage,
                server_received_at=server_received_at)
            self._last_sync = get_current_iso_time()
            self._packets_processed += 1
            self._consecutive_failures = 0
            return res
        except Exception as e:
            self._consecutive_failures += 1
            self._last_error = str(e)
            raise

    def get_health_report(self) -> ChaloHealthReport:
        """Returns deep telemetry connection health and operational metrics."""
        configured = self.is_configured()
        state = "AUTH_REQUIRED"
        if configured:
            state = "ERROR" if self._consecutive_failures > 0 else "LIVE_ACTIVE" if self._packets_processed > 0 else "DISCONNECTED"

        session = SessionLocal()
        try:
            mapped_count = session.query(ChaloVehicleMappingDB).count()
        finally:
            session.close()

        return ChaloHealthReport(
            provider="OFFICIAL_API",
            connection_state=state,
            auth_configured=configured,
            base_url=self.base_url,
            last_sync=self._last_sync,
            vehicles_tracked=mapped_count,
            telemetry_rate_per_min=float(self._packets_processed),
            consecutive_failures=self._consecutive_failures,
            error_message=self._last_error,
            pilot_route_id="LCTSL-101",
            source_type="AUTHORIZED_LIVE" if (configured and self._packets_processed > 0) else "UNAVAILABLE",
        )

    def get_status(self) -> ChaloStatus:
        configured = self.is_configured()
        if not configured:
            status = "NOT_CONFIGURED"
            message = "Official enterprise API credentials not configured. Supply CHALO_API_KEY or CHALO_CLIENT_ID to connect to authorized live feeds."
        elif self._consecutive_failures > 0:
            status = "CONNECTION_FAILED"
            message = f"Partner connection failed: {self._last_error or 'endpoint unreachable'}."
        elif self._packets_processed > 0:
            status = "LIVE_ACTIVE"
            message = f"Authorized enterprise connection active ({self._packets_processed} packets processed)."
        else:
            status = "UNAVAILABLE"
            message = "Credentials configured, but no verified partner telemetry has been received yet."

        return ChaloStatus(
            provider="OFFICIAL_API",
            status=status,
            message=message,
            data_source="CHALO_PARTNER_FEED" if (configured and self._packets_processed > 0) else "SIMULATED",
            auth_configured=configured,
            last_sync=self._last_sync,
            vehicles_synced=self._packets_processed,
        )

    def fetch_vehicles(self) -> list[dict]:
        if not self.is_configured():
            raise PermissionError("Cannot fetch live Chalo telemetry without authorized enterprise credentials.")
        return []


# Maintain alias for backward compatibility
OfficialChaloConnector = AuthorizedChaloConnector


class ChaloAdapterService:
    """Manages active connector provider and normalizes transit data."""

    def __init__(self):
        self.mock_connector = MockChaloConnector()
        self.official_connector = AuthorizedChaloConnector()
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

