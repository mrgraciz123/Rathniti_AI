"""Canonical provenance, freshness policies, and non-migrating history interfaces."""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json
import os
import re
from typing import Any

from backend.data_availability import Availability


class VerificationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    REJECTED = "REJECTED"
    UNKNOWN = "UNKNOWN"


class DataQualityStatus(StrEnum):
    VALID = "VALID"
    DEGRADED = "DEGRADED"
    INVALID = "INVALID"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ProvenanceMetadata:
    """Fields remain None when the upstream source did not provide them."""

    source_id: str | None = None
    source_type: str | None = None
    provider_name: str | None = None
    recorded_at: str | None = None
    received_at: str | None = None
    processed_at: str | None = None
    verification_status: str = VerificationStatus.UNKNOWN.value
    data_quality_status: str = DataQualityStatus.UNKNOWN.value
    geographic_coverage: str | None = None
    record_identifier: str | None = None
    freshness: str = Availability.UNKNOWN.value

    def as_dict(self) -> dict[str, Any]:
        return {key: value for key, value in self.__dict__.items()}


@dataclass(frozen=True)
class FreshnessThreshold:
    live_seconds: int
    delayed_seconds: int


DEFAULT_THRESHOLDS: dict[str, FreshnessThreshold] = {
    "gps": FreshnessThreshold(30, 120),
    "static_schedule": FreshnessThreshold(30 * 86400, 90 * 86400),
    "historical": FreshnessThreshold(365 * 86400, 5 * 365 * 86400),
    "weather_model": FreshnessThreshold(3600, 3 * 3600),
    "default": FreshnessThreshold(60, 300),
}


def freshness_threshold(provider_name: str | None, data_type: str) -> FreshnessThreshold:
    """Read optional JSON overrides keyed as `provider:data_type` or `*:data_type`."""
    configured = os.getenv("RATHNITI_FRESHNESS_THRESHOLDS")
    if configured:
        try:
            policies = json.loads(configured)
            for key in (f"{provider_name or '*'}:{data_type}", f"*:{data_type}"):
                if key in policies:
                    item = policies[key]
                    live, delayed = int(item["live_seconds"]), int(item["delayed_seconds"])
                    if live < 0 or delayed < live:
                        raise ValueError
                    return FreshnessThreshold(live, delayed)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid RATHNITI_FRESHNESS_THRESHOLDS configuration.") from exc
    return DEFAULT_THRESHOLDS.get(data_type, DEFAULT_THRESHOLDS["default"])


def classify_freshness(
    recorded_at: str | None,
    *,
    provider_name: str | None,
    data_type: str,
    connected: bool = True,
    verified: bool = False,
    provider_known: bool = False,
    now: datetime | None = None,
) -> Availability:
    if not connected:
        return Availability.UNAVAILABLE
    if not recorded_at or not verified or not provider_known or not provider_name:
        return Availability.UNKNOWN
    try:
        stamp = datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            return Availability.UNKNOWN
        age = ((now or datetime.now(timezone.utc)) - stamp).total_seconds()
    except (ValueError, TypeError, AttributeError):
        return Availability.UNKNOWN
    if age < 0:
        return Availability.UNKNOWN
    threshold = freshness_threshold(provider_name, data_type)
    if age <= threshold.live_seconds:
        return Availability.LIVE
    if age <= threshold.delayed_seconds:
        return Availability.DELAYED
    return Availability.STALE


_SOURCE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def validate_source_id(source_id: str | None) -> None:
    if not source_id or not _SOURCE_ID.fullmatch(source_id):
        raise ValueError("A valid provider source_id is required.")


@dataclass(frozen=True)
class HistoricalRecord:
    """Storage boundary: adapters persist source and ingestion timestamps separately."""

    record_type: str
    record_identifier: str
    metadata: ProvenanceMetadata
    payload: dict[str, Any]


class HistoricalDataStore:
    """Interface for append-only history; SQLite schema changes await migration plan."""

    def append(self, record: HistoricalRecord) -> None:
        raise NotImplementedError("A versioned migration is required before durable canonical history storage.")

    def read(self, record_type: str, *, limit: int = 100) -> list[HistoricalRecord]:
        raise NotImplementedError("A versioned migration is required before durable canonical history storage.")
