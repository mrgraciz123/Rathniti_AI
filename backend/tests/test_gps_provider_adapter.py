"""Contract checks using isolated synthetic values only."""

import pytest

from backend.gps_provider_adapter import (
    NormalizedGPSEvent,
    ProviderAdapterError,
    RequestTimeoutPolicy,
    RetryPolicy,
    VehicleMapping,
    require_authenticated_provider,
    require_vehicle_mapping,
)


def event(**updates):
    values = {
        "provider_id": "test-provider",
        "event_id": "test-event-1",
        "external_vehicle_id": "test-bus-1",
        "latitude": 26.84,
        "longitude": 80.94,
        "provider_recorded_at": "2026-01-01T10:00:00+05:30",
        "accuracy_meters": 4.0,
        "speed_kmph": 12.0,
        "external_route_id": "test-route-1",
    }
    values.update(updates)
    return NormalizedGPSEvent(**values)


def test_provider_event_contract_preserves_input_and_optional_values():
    item = event(accuracy_meters=None, speed_kmph=None, external_route_id=None)
    assert item.provider_recorded_at == "2026-01-01T10:00:00+05:30"
    assert item.accuracy_meters is None
    assert item.speed_kmph is None
    assert item.external_route_id is None


@pytest.mark.parametrize("changes,code", [
    ({"provider_recorded_at": ""}, "MISSING_PROVIDER_RECORDED_AT"),
    ({"provider_recorded_at": "2026-01-01T10:00:00"}, "TIMEZONE_REQUIRED"),
    ({"latitude": 95.0}, "INVALID_LATITUDE"),
    ({"longitude": float("nan")}, "INVALID_LONGITUDE"),
    ({"accuracy_meters": -1}, "INVALID_ACCURACY"),
])
def test_invalid_provider_events_are_rejected(changes, code):
    with pytest.raises(ProviderAdapterError, match=code):
        event(**changes)


def test_vehicle_mapping_never_falls_back_to_provider_vehicle_id():
    class MissingMapping:
        def resolve(self, provider_id, external_vehicle_id):
            return None

    with pytest.raises(ProviderAdapterError, match="UNKNOWN_VEHICLE_IDENTIFIER"):
        require_vehicle_mapping(event(), MissingMapping())


def test_vehicle_mapping_must_match_provider_and_external_identity():
    class IncorrectMapping:
        def resolve(self, provider_id, external_vehicle_id):
            return VehicleMapping("different-provider", external_vehicle_id, "internal-1", "route-1")

    with pytest.raises(ProviderAdapterError, match="MAPPING_IDENTITY_MISMATCH"):
        require_vehicle_mapping(event(), IncorrectMapping())


def test_event_cannot_claim_a_different_provider_than_the_authenticated_adapter():
    from backend.provider_registry import Provider, ProviderState

    authenticated = Provider(
        provider_id="authorized-provider", provider_name="Test", provider_type="AVL",
        supported_data_types=["gps"],
        geographic_coverage={"min_lat": 26, "max_lat": 27, "min_lon": 80, "max_lon": 81},
        authentication_method="API_KEY", state=ProviderState.AUTHORIZED, credential_env="TEST_ONLY",
    )
    with pytest.raises(ProviderAdapterError, match="AUTHENTICATED_PROVIDER_ID_MISMATCH"):
        require_authenticated_provider(event(), authenticated)


def test_retry_requires_documented_event_idempotency():
    with pytest.raises(ValueError, match="idempotency"):
        RetryPolicy(max_attempts=2)
    assert RetryPolicy(max_attempts=2, event_idempotency_guaranteed=True).max_attempts == 2
    with pytest.raises(ValueError, match="positive"):
        RequestTimeoutPolicy(connect_seconds=0, read_seconds=5)
