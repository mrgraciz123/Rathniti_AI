"""Synthetic records here are test-only; no provider adapter is implied."""

from datetime import datetime, timedelta, timezone

import pytest

from backend.data_availability import Availability
from backend.provenance import (
    ProvenanceMetadata,
    classify_freshness,
    freshness_threshold,
    validate_source_id,
)
from fastapi.testclient import TestClient
from backend.main import app


NOW = datetime(2026, 11, 23, 12, tzinfo=timezone.utc)


def stamp(age_seconds: int) -> str:
    return (NOW - timedelta(seconds=age_seconds)).isoformat()


def classify(age_seconds: int, data_type="gps"):
    return classify_freshness(
        stamp(age_seconds), provider_name="test-provider", data_type=data_type,
        connected=True, verified=True, provider_known=True, now=NOW,
    )


def test_genuine_fresh_record_and_delayed_and_stale_states():
    assert classify(10) == Availability.LIVE
    assert classify(60) == Availability.DELAYED
    assert classify(121) == Availability.STALE


def test_static_and_historical_thresholds_differ_from_gps():
    assert freshness_threshold(None, "static_schedule") != freshness_threshold(None, "gps")
    assert classify(60, "static_schedule") == Availability.LIVE
    assert classify(60, "historical") == Availability.LIVE


def test_missing_and_future_timestamps_are_unknown():
    assert classify_freshness(None, provider_name="test-provider", data_type="gps", verified=True) == Availability.UNKNOWN
    future = (NOW + timedelta(seconds=1)).isoformat()
    assert classify_freshness(future, provider_name="test-provider", data_type="gps", verified=True, now=NOW) == Availability.UNKNOWN


def test_unknown_provider_or_unverified_record_is_not_live():
    assert classify_freshness(stamp(1), provider_name=None, data_type="gps", verified=False, now=NOW) == Availability.UNKNOWN
    assert classify_freshness(stamp(1), provider_name="unregistered", data_type="gps", verified=True, provider_known=False, now=NOW) == Availability.UNKNOWN


def test_disconnected_provider_is_unavailable():
    assert classify_freshness(stamp(1), provider_name="test-provider", data_type="gps", connected=False, verified=True, provider_known=True, now=NOW) == Availability.UNAVAILABLE


def test_source_ids_are_validated_without_synthesizing_missing_values():
    validate_source_id("provider:feed-1")
    with pytest.raises(ValueError):
        validate_source_id(None)
    with pytest.raises(ValueError):
        validate_source_id("bad source id")


def test_metadata_preserves_absent_values_as_absent():
    metadata = ProvenanceMetadata().as_dict()
    assert metadata["source_id"] is None
    assert metadata["recorded_at"] is None
    assert metadata["verification_status"] == "UNKNOWN"
    assert metadata["freshness"] == "UNKNOWN"


def test_gps_api_rejects_missing_provider_identity_and_future_timestamp():
    client = TestClient(app)
    payload = {
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 26.852,
        "longitude": 80.946,
        "speed_kmph": 20,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "UNREGISTERED_TEST_SOURCE",
    }
    headers = {"X-Provider-API-Key": "test-only-gps-api-key"}
    assert client.post("/api/gps/telemetry", json=payload, headers=headers).status_code == 401
    payload["source_id"] = "test-provider"
    payload.update(source_id="test-provider", record_identifier="test-future-event")
    payload["timestamp"] = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
    response = client.post("/api/gps/telemetry", json=payload, headers=headers)
    assert response.status_code == 422
    assert "future" in response.json()["detail"]


def test_ordinary_operational_response_has_unknown_by_default_provenance_contract():
    response = TestClient(app).get("/api/routes")
    body = response.json()
    assert body["availability"] == "UNKNOWN"
    assert "data" in body
    assert body["source_metadata"] is None
    assert body["recorded_at"] is None
    assert body["received_at"] is None
    assert body["verification_status"] == "UNKNOWN"
    assert body["freshness_status"] == "UNKNOWN"
    assert body["data_quality_status"] == "UNKNOWN"
