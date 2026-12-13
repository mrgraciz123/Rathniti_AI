"""
Automated Security & Audit Tests for Rathniti AI.
Task 3: Pre-Partnership Technical & Security Verification.

Verifies:
1. Admin API key enforcement on credentials configuration.
2. Webhook signature verification (HMAC-SHA256).
3. Rejection of unmapped vehicles attempting live authorized telemetry.
4. Rate limiting on telemetry ingestion (429 Too Many Requests).
5. Data classification of mappings as DEMONSTRATION_DATA.
6. Secret redaction in API responses.
"""

import os
import hmac
import hashlib
import json
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_admin_key_missing_configuration_fails_closed(monkeypatch):
    """Verify administrative endpoints fail closed (503) when ADMIN_API_KEY is unset."""
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    res_no_hdr = client.post("/api/chalo/credentials", json={"client_id": "test"})
    assert res_no_hdr.status_code == 503
    assert "not configured" in res_no_hdr.json()["detail"].lower()

    res_with_hdr = client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "anything"},
        json={"client_id": "test"},
    )
    assert res_with_hdr.status_code == 503


def test_admin_key_authorization(monkeypatch):
    """1. Test admin authorization check when ADMIN_API_KEY is configured."""
    monkeypatch.setenv("ADMIN_API_KEY", "super_secret_admin_key_999")

    # Call without X-Admin-Key -> 401 Unauthorized
    res_no_auth = client.post("/api/chalo/credentials", json={
        "client_id": "test_client",
        "api_key": "test_key",
    })
    assert res_no_auth.status_code == 401
    assert "Valid X-Admin-Key header required" in res_no_auth.json()["detail"]

    # Call with invalid key -> 401 Unauthorized
    res_bad_auth = client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "wrong_key"},
        json={"client_id": "test_client", "api_key": "test_key"},
    )
    assert res_bad_auth.status_code == 401

    # Call with valid key -> 200 OK
    res_ok = client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "super_secret_admin_key_999"},
        json={"client_id": "test_client", "api_key": "test_key"},
    )
    assert res_ok.status_code == 200
    assert res_ok.json()["status"] == "success"

    # Reset
    client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "super_secret_admin_key_999"},
        json={"client_id": None, "api_key": None},
    )


def test_webhook_signature_verification(monkeypatch):
    """2. Test HMAC-SHA256 signature verification when CHALO_WEBHOOK_SECRET is active."""
    secret = "test_webhook_shared_secret_key"
    monkeypatch.setenv("TEST_CHALO_WEBHOOK_SECRET", secret)

    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "CHALO-UP32-101",
        "route_code": "101",
        "latitude": 26.8530,
        "longitude": 80.9450,
        "speed_kmph": 20.0,
        "timestamp": now_iso,
        "source_id": "test-chalo-provider",
        "record_identifier": "test-chalo-signature-event",
    }
    raw_body = json.dumps(payload).encode("utf-8")

    # Missing signature -> 401 Unauthorized
    res_missing = client.post("/api/chalo/telemetry", content=raw_body, headers={"Content-Type": "application/json"})
    assert res_missing.status_code == 401
    assert "authentication failed" in res_missing.json()["detail"]

    # Invalid signature -> 401 Unauthorized
    res_bad = client.post(
        "/api/chalo/telemetry",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Provider-Signature": "sha256=invalid_hex_string"},
    )
    assert res_bad.status_code == 401
    assert "authentication failed" in res_bad.json()["detail"]

    # Valid HMAC-SHA256 signature -> 200 OK
    computed_mac = hmac.new(secret.encode("utf-8"), msg=raw_body, digestmod=hashlib.sha256).hexdigest()
    res_valid = client.post(
        "/api/chalo/telemetry",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Provider-Signature": f"sha256={computed_mac}"},
    )
    assert res_valid.status_code == 200
    assert res_valid.json()["status"] == "ACCEPTED"


def test_rejection_of_unmapped_live_vehicles():
    """3. Test that unmapped vehicles attempting AUTHORIZED_LIVE telemetry are rejected."""
    now_iso = datetime.now(timezone.utc).isoformat()
    unmapped_payload = {
        "vehicle_id": "UNAUTHORIZED_GHOST_BUS_999",
        "route_id": "LCTSL-101",
        "latitude": 26.8500,
        "longitude": 80.9450,
        "speed_kmph": 25.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "UNVERIFIED_GATEWAY",
        "source_id": "test-unknown-provider",
        "record_identifier": "test-unknown-vehicle-event",
    }
    res = client.post("/api/gps/telemetry", json=unmapped_payload,
                      headers={"X-Provider-API-Key": "test-only-unknown-api-key"})
    assert res.status_code == 403
    assert "not in authorized fleet mapping registry" in res.json()["detail"]


def test_rate_limiting_enforcement():
    """4. Test rate limiting: rapid calls triggering 429 Too Many Requests."""
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-102",
        "route_id": "LCTSL-101",
        "latitude": 26.8420,
        "longitude": 80.9330,
        "speed_kmph": 15.0,
        "timestamp": now_iso,
        "source_id": "test-lctsl-provider",
        "record_identifier": f"rate-limit-{now_iso.replace('+', '')}",
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "CHALO_AUTHORIZED_AVL",
    }

    # Simulate hitting rate limit by calling more than 120 times for this key
    from backend.security import _RATE_LIMIT_BUCKETS
    import time
    # Artificially fill the bucket with 120 recent timestamps
    _RATE_LIMIT_BUCKETS["test-lctsl-provider:UP-32-LCT-102"] = [time.time()] * 120

    res = client.post("/api/gps/telemetry", json=payload,
                      headers={"X-Provider-API-Key": "test-only-lctsl-api-key"})
    assert res.status_code == 429
    assert "Rate limit exceeded" in res.json()["detail"]

    # Clear bucket after test
    _RATE_LIMIT_BUCKETS["test-lctsl-provider:UP-32-LCT-102"] = []


def test_vehicle_mappings_data_classification():
    """5. Test that vehicle mappings are explicitly classified as DEMONSTRATION_DATA."""
    res = client.get("/api/chalo/mappings")
    assert res.status_code == 200
    mappings = res.json()["mappings"]
    assert len(mappings) >= 5
    for m in mappings:
        assert m["data_classification"] == "DEMONSTRATION_DATA"
        # Verify synthetic registration flag is present
        assert "UP-32-LN-" in m["registration_number"]


def test_secret_redaction_in_api_responses(monkeypatch):
    """6. Test that raw secrets and keys are never leaked in response payloads."""
    monkeypatch.setenv("ADMIN_API_KEY", "super_secret_admin_key_999")
    cred_res = client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "super_secret_admin_key_999"},
        json={
            "client_id": "partner_client_id_public",
            "client_secret": "ultra_secret_client_password_xyz",
            "api_key": "secret_api_key_bearer_12345",
        },
    )
    assert cred_res.status_code == 200
    res_str = json.dumps(cred_res.json())
    assert "ultra_secret_client_password_xyz" not in res_str
    assert "secret_api_key_bearer_12345" not in res_str

    # Reset
    client.post(
        "/api/chalo/credentials",
        headers={"X-Admin-Key": "super_secret_admin_key_999"},
        json={"client_id": None, "api_key": None},
    )
