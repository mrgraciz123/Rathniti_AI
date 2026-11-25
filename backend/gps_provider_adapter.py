"""Provider-neutral contracts for a future, authorized GPS/AVL integration.

This module deliberately contains interfaces and validation only. It does not
open network connections, authenticate a real provider, or supply defaults.
"""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Mapping, Protocol

from backend.provider_registry import Provider, ProviderRegistry


class ProviderAdapterError(Exception):
    """Safe, classified provider error; do not put secrets or payloads in detail."""

    def __init__(self, code: str, *, retryable: bool = False):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class InboundGPSRequest:
    """Transport input. `mtls_peer` must come from the trusted TLS server scope."""

    headers: Mapping[str, str]
    body: bytes
    mtls_peer: bool = False


@dataclass(frozen=True)
class NormalizedGPSEvent:
    """Provider-supplied values after parsing; absent facts remain absent."""

    provider_id: str
    event_id: str
    external_vehicle_id: str
    latitude: float
    longitude: float
    provider_recorded_at: str
    accuracy_meters: float | None = None
    speed_kmph: float | None = None
    external_route_id: str | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("provider_id", self.provider_id),
            ("event_id", self.event_id),
            ("external_vehicle_id", self.external_vehicle_id),
            ("provider_recorded_at", self.provider_recorded_at),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ProviderAdapterError(f"MISSING_{name.upper()}")
        if isinstance(self.latitude, bool) or not isinstance(self.latitude, (int, float)) or not isfinite(self.latitude) or not -90 <= self.latitude <= 90:
            raise ProviderAdapterError("INVALID_LATITUDE")
        if isinstance(self.longitude, bool) or not isinstance(self.longitude, (int, float)) or not isfinite(self.longitude) or not -180 <= self.longitude <= 180:
            raise ProviderAdapterError("INVALID_LONGITUDE")
        if self.accuracy_meters is not None and (
            isinstance(self.accuracy_meters, bool) or not isinstance(self.accuracy_meters, (int, float))
            or not isfinite(self.accuracy_meters) or self.accuracy_meters < 0
        ):
            raise ProviderAdapterError("INVALID_ACCURACY")
        if self.speed_kmph is not None and (
            isinstance(self.speed_kmph, bool) or not isinstance(self.speed_kmph, (int, float))
            or not isfinite(self.speed_kmph) or self.speed_kmph < 0
        ):
            raise ProviderAdapterError("INVALID_SPEED")
        try:
            parsed = datetime.fromisoformat(self.provider_recorded_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ProviderAdapterError("INVALID_PROVIDER_TIMESTAMP") from exc
        if parsed.tzinfo is None:
            raise ProviderAdapterError("TIMEZONE_REQUIRED")


@dataclass(frozen=True)
class VehicleMapping:
    provider_id: str
    external_vehicle_id: str
    internal_vehicle_id: str
    internal_route_id: str


class VehicleIdentifierMapper(Protocol):
    """Maps identifiers from an owner-supplied fleet registry; never guesses."""

    def resolve(self, provider_id: str, external_vehicle_id: str) -> VehicleMapping | None: ...


def require_vehicle_mapping(
    event: NormalizedGPSEvent, mapper: VehicleIdentifierMapper
) -> VehicleMapping:
    mapping = mapper.resolve(event.provider_id, event.external_vehicle_id)
    if mapping is None:
        raise ProviderAdapterError("UNKNOWN_VEHICLE_IDENTIFIER")
    if mapping.provider_id != event.provider_id or mapping.external_vehicle_id != event.external_vehicle_id:
        raise ProviderAdapterError("VEHICLE_MAPPING_IDENTITY_MISMATCH")
    if not mapping.internal_vehicle_id or not mapping.internal_route_id:
        raise ProviderAdapterError("INCOMPLETE_VEHICLE_MAPPING")
    return mapping


def require_authenticated_provider(event: NormalizedGPSEvent, provider: Provider) -> None:
    """Reject payload identity that does not match the authenticated adapter identity."""
    if event.provider_id != provider.provider_id:
        raise ProviderAdapterError("AUTHENTICATED_PROVIDER_ID_MISMATCH")


@dataclass(frozen=True)
class ProviderHealth:
    status: str
    checked_at: str | None = None
    last_success_at: str | None = None
    last_failure_at: str | None = None
    error_code: str | None = None


class GPSProviderAdapter(Protocol):
    """Contract for an adapter built only from a provider's approved specification.

    Implementations must use ProviderRegistry for trust decisions, parse exact
    provider payloads into NormalizedGPSEvent, and expose redacted health only.
    They must not guess endpoints, identifiers, timestamps, or payload fields.
    """

    provider_id: str

    def authenticate(self, request: InboundGPSRequest, registry: ProviderRegistry) -> Provider: ...

    def parse_event(
        self, request: InboundGPSRequest, authenticated_provider: Provider
    ) -> NormalizedGPSEvent: ...

    def health(self) -> ProviderHealth: ...


@dataclass(frozen=True)
class RetryPolicy:
    """Safe defaults: no automatic retries until provider idempotency is proven."""

    max_attempts: int = 1
    retryable_status_codes: tuple[int, ...] = ()
    event_idempotency_guaranteed: bool = False

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        if self.max_attempts > 1 and not self.event_idempotency_guaranteed:
            raise ValueError("Retries require documented provider event idempotency")


@dataclass(frozen=True)
class RequestTimeoutPolicy:
    connect_seconds: float
    read_seconds: float

    def __post_init__(self) -> None:
        if (
            not isfinite(self.connect_seconds) or not isfinite(self.read_seconds)
            or self.connect_seconds <= 0 or self.read_seconds <= 0
        ):
            raise ValueError("Provider request timeouts must be positive")
