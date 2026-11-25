"""Security and lifecycle tests use isolated synthetic providers only."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac

import pytest

from backend.provider_registry import (
    AuthenticationMethod,
    Provider,
    ProviderAuthError,
    ProviderRegistry,
    ProviderState,
)


@pytest.fixture
def authorized_api_provider(monkeypatch):
    monkeypatch.setenv("TEST_REGISTRY_KEY", "fixture-secret")
    provider = Provider(
        provider_id="fixture-provider", provider_name="Test Fixture Provider", provider_type="test",
        supported_data_types=["gps"],
        geographic_coverage={"min_lat": 26.6, "max_lat": 27.2, "min_lon": 80.7, "max_lon": 81.3},
        authentication_method=AuthenticationMethod.API_KEY.value, state=ProviderState.AUTHORIZED,
        credential_env="TEST_REGISTRY_KEY",
    )
    return ProviderRegistry([provider]), provider


def test_unknown_and_unauthorized_providers_rejected(authorized_api_provider):
    registry, provider = authorized_api_provider
    with pytest.raises(ProviderAuthError) as unknown:
        registry.authenticate("not-registered", credential="fixture-secret", body=b"{}", data_type="gps")
    assert unknown.value.status_code == 401
    provider.state = ProviderState.PENDING_AUTHORIZATION
    with pytest.raises(ProviderAuthError) as pending:
        registry.authenticate(provider.provider_id, credential="fixture-secret", body=b"{}", data_type="gps")
    assert pending.value.status_code == 403


def test_registered_authorized_provider_authenticates_and_public_view_has_no_secret(authorized_api_provider):
    registry, provider = authorized_api_provider
    authenticated = registry.authenticate(provider.provider_id, credential="fixture-secret", body=b"{}", data_type="gps")
    assert authenticated is provider
    public = registry.list_public()[0]
    assert public["authorization_status"] == "AUTHORIZED"
    assert "fixture-secret" not in repr(public)
    assert "credential_env" not in public


def test_provider_ingestion_and_lifecycle_audit_events_are_durable(authorized_api_provider):
    registry, provider = authorized_api_provider
    registry.ensure_new_event(provider.provider_id, "audit-event-1")
    registry.accept_event(provider.provider_id, "audit-event-1")
    registry.set_state(provider.provider_id, ProviderState.SUSPENDED)
    history = registry.event_history(provider.provider_id)
    assert {event["event_type"] for event in history} >= {"INGESTION_ACCEPTED", "PROVIDER_STATE_CHANGED"}
    assert all("fixture-secret" not in str(event) for event in history)


def test_source_identifier_alone_does_not_authenticate(authorized_api_provider):
    registry, provider = authorized_api_provider
    with pytest.raises(ProviderAuthError) as exc:
        registry.authenticate(provider.provider_id, credential=None, body=b"{}", data_type="gps")
    assert exc.value.status_code == 401


def test_source_identifier_alone_does_not_authenticate(authorized_api_provider):
    registry, provider = authorized_api_provider
    with pytest.raises(ProviderAuthError) as exc:
        registry.authenticate(provider.provider_id, credential=None, body=b"{}", data_type="gps")
    assert exc.value.status_code == 401


def test_invalid_api_key_expired_credential_and_replay_rejected(authorized_api_provider, monkeypatch):
    registry, provider = authorized_api_provider
    with pytest.raises(ProviderAuthError):
        registry.authenticate(provider.provider_id, credential="wrong", body=b"{}", data_type="gps")
    provider.credential_expires_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    with pytest.raises(ProviderAuthError):
        registry.authenticate(provider.provider_id, credential="fixture-secret", body=b"{}", data_type="gps")
    provider.credential_expires_at = None
    registry.ensure_new_event(provider.provider_id, "event-1")
    registry.accept_event(provider.provider_id, "event-1")
    with pytest.raises(ProviderAuthError) as replay:
        registry.ensure_new_event(provider.provider_id, "event-1")
    assert replay.value.status_code == 409


def test_signed_payload_tampering_and_mtls(authorized_api_provider, monkeypatch):
    registry, _ = authorized_api_provider
    monkeypatch.setenv("TEST_HMAC", "webhook-secret")
    provider = Provider(
        provider_id="signed-provider", provider_name="Signed Test", provider_type="test",
        supported_data_types=["gps"], geographic_coverage={"min_lat": -90, "max_lat": 90, "min_lon": -180, "max_lon": 180},
        authentication_method=AuthenticationMethod.SIGNED_WEBHOOK.value,
        state=ProviderState.AUTHORIZED, credential_env="TEST_HMAC",
    )
    registry = ProviderRegistry([provider])
    payload = b'{"event":"one"}'
    sig = hmac.new(b"webhook-secret", payload, hashlib.sha256).hexdigest()
    registry.authenticate("signed-provider", credential=f"sha256={sig}", body=payload, data_type="gps")
    with pytest.raises(ProviderAuthError):
        registry.authenticate("signed-provider", credential=f"sha256={sig}", body=b'{"event":"two"}', data_type="gps")

    mtls = Provider(**{**provider.__dict__, "provider_id": "mtls-provider", "authentication_method": "MTLS"})
    registry = ProviderRegistry([mtls])
    registry.authenticate("mtls-provider", credential=None, body=payload, mtls_peer=True, data_type="gps")
    with pytest.raises(ProviderAuthError):
        registry.authenticate("mtls-provider", credential=None, body=payload, mtls_peer=False, data_type="gps")


@pytest.mark.parametrize("state", [ProviderState.SUSPENDED, ProviderState.DISABLED, ProviderState.REVOKED])
def test_suspended_disabled_and_revoked_sources_are_denied(authorized_api_provider, state):
    registry, provider = authorized_api_provider
    registry.set_state(provider.provider_id, state)
    with pytest.raises(ProviderAuthError):
        registry.authenticate(provider.provider_id, credential="fixture-secret", body=b"{}", data_type="gps")


def test_coverage_violation_rejected(authorized_api_provider):
    registry, provider = authorized_api_provider
    with pytest.raises(ProviderAuthError) as exc:
        registry.check_coverage(provider, 28.0, 81.0)
    assert exc.value.status_code == 422


def test_replay_ledger_and_revocation_survive_registry_restart(authorized_api_provider, tmp_path):
    _, original = authorized_api_provider
    db_file = tmp_path / "provider-state.sqlite"
    first = ProviderRegistry([original], state_store=str(db_file))
    first.ensure_new_event(original.provider_id, "restart-event")
    first.accept_event(original.provider_id, "restart-event")
    first.set_state(original.provider_id, ProviderState.REVOKED)

    restarted = ProviderRegistry([Provider(**original.__dict__)], state_store=str(db_file))
    assert restarted.get(original.provider_id).state == ProviderState.REVOKED
    with pytest.raises(ProviderAuthError):
        restarted.ensure_new_event(original.provider_id, "restart-event")
