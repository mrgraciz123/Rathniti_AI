"""Shared data availability states and validation helpers."""

from datetime import datetime, timezone
from enum import StrEnum
import math
from typing import Any


class Availability(StrEnum):
    LIVE = "LIVE"
    DELAYED = "DELAYED"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"
    UNKNOWN = "UNKNOWN"


class ProviderDataError(ValueError):
    """Provider data could not be safely associated with a known vehicle."""

    def __init__(self, message: str, availability: Availability = Availability.UNKNOWN):
        super().__init__(message)
        self.availability = availability


def assess_availability(
    *,
    configured: bool,
    connected: bool,
    verified: bool,
    observed_at: str | None,
    live_after_seconds: int,
    stale_after_seconds: int,
    now: datetime | None = None,
) -> Availability:
    """Classify genuine source data without turning missing or bad data into LIVE."""
    if not configured or not connected:
        return Availability.UNAVAILABLE
    if not verified or not observed_at:
        return Availability.UNKNOWN
    try:
        observed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        if observed.tzinfo is None:
            return Availability.UNKNOWN
        age = ((now or datetime.now(timezone.utc)) - observed).total_seconds()
    except (TypeError, ValueError):
        return Availability.UNKNOWN
    if age < 0 or live_after_seconds < 0 or stale_after_seconds < live_after_seconds:
        return Availability.UNKNOWN
    if age <= live_after_seconds:
        return Availability.LIVE
    if age <= stale_after_seconds:
        return Availability.DELAYED
    return Availability.STALE


def validate_vehicle_position(
    payload: dict[str, Any], known_vehicle_ids: set[str]
) -> None:
    """Reject malformed provider records and records for unmapped vehicles."""
    vehicle_id = payload.get("vehicle_id")
    if not isinstance(vehicle_id, str) or not vehicle_id.strip():
        raise ProviderDataError("Provider response has no valid vehicle_id.")
    if vehicle_id not in known_vehicle_ids:
        raise ProviderDataError("Provider response references an unknown vehicle.")
    for name, low, high in (("latitude", -90.0, 90.0), ("longitude", -180.0, 180.0)):
        value = payload.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ProviderDataError(f"Provider response has invalid {name}.")
        if not math.isfinite(value) or not low <= value <= high:
            raise ProviderDataError(f"Provider response has out-of-range {name}.")
    timestamp = payload.get("recorded_at")
    if not isinstance(timestamp, str):
        raise ProviderDataError("Provider response has no observation timestamp.")
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ProviderDataError("Provider response has an invalid timestamp.") from exc
    if parsed.tzinfo is None:
        raise ProviderDataError("Provider timestamp must include a timezone.")
    accuracy = payload.get("accuracy_meters")
    if accuracy is not None and (
        isinstance(accuracy, bool)
        or not isinstance(accuracy, (int, float))
        or not math.isfinite(accuracy)
        or accuracy < 0
    ):
        raise ProviderDataError("Provider response has invalid GPS accuracy.")
