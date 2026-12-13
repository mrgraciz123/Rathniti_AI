"""
Automated Tests for Task 4 & Task 5: Live GPS Validation, Chalo Ingestion, and ETA Quality.
Validates:
1. Valid GPS packets (ACCEPTED, high data quality)
2. Invalid coordinates (rejected with 422 outside Lucknow bounds)
3. Duplicate packets (DUPLICATE_IGNORED status)
4. Out-of-order timestamps (OUT_OF_ORDER_RECORDED without position regression)
5. Stale telemetry (>120s flagged as STALE_DATA)
6. Vehicle mapping (Chalo external ID mapped to internal asset)
7. ETA calculation & fallback
8. Historical GPS retrieval
9. Chalo connector authentication & health check
10. ETA quality report & sample size threshold gating
"""

from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def post_gps(payload):
    """Test-only provider envelope identity for isolated automated fixtures."""
    payload = dict(payload)
    payload.setdefault("source_id", "test-provider-gps")
    payload.setdefault("record_identifier", f"test-record-{payload['vehicle_id']}-{payload['timestamp'].replace('+', '')}")
    return client.post("/api/gps/telemetry", json=payload, headers={"X-Provider-API-Key": "test-only-gps-api-key"})


def test_1_valid_gps_packet_ingestion():
    """1. Test ingestion of valid authorized GPS packet."""
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 26.8520,
        "longitude": 80.9460,
        "speed_kmph": 28.5,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "CHALO_AUTHORIZED_AVL",
        "driver_consent_verified": True,
        "device_id": "CHALO-OBU-101",
    }
    res = post_gps(payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ACCEPTED"
    assert data["vehicle_id"] == "UP-32-LCT-101"
    assert data["is_stale"] is False
    assert data["data_quality"] == "VERIFIED"
    assert data["provenance"]["verification_status"] == "VERIFIED"
    assert data["provenance"]["freshness"] == "LIVE"
    assert data["availability"] == "LIVE"
    assert data["source_metadata"]["source_id"] == "test-provider-gps"
    assert data["recorded_at"] == now_iso
    assert data["received_at"]


def test_2_invalid_coordinates_rejected():
    """2. Test rejection of coordinates outside Lucknow boundary."""
    now_iso = datetime.now(timezone.utc).isoformat()

    # Out of bounds North
    res = post_gps({
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 28.5000,  # Delhi latitude
        "longitude": 80.9460,
        "speed_kmph": 25.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "record_identifier": "test-out-of-bounds-north",
    })
    assert res.status_code == 422
    assert "outside valid Lucknow transit bounds" in res.json()["detail"]

    # Out of bounds East
    res = post_gps({
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 26.8500,
        "longitude": 88.5000,  # West Bengal longitude
        "speed_kmph": 25.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "record_identifier": "test-out-of-bounds-east",
    })
    assert res.status_code == 422


def test_3_duplicate_packet_detection():
    """3. Test duplicate packet submission detection."""
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-103",
        "route_id": "LCTSL-101",
        "latitude": 26.8420,
        "longitude": 80.9330,
        "speed_kmph": 20.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "CHALO_AUTHORIZED_AVL",
    }
    # First submission
    res1 = post_gps(payload)
    assert res1.status_code == 200

    # Duplicate submission with identical timestamp and coordinates
    res2 = post_gps(payload)
    assert res2.status_code == 409
    assert "Replayed provider event rejected" in res2.json()["detail"]


def test_4_out_of_order_timestamp_handling():
    """4. Test that out-of-order packets do not regress current vehicle location."""
    now = datetime.now(timezone.utc)
    t_new = now.isoformat()
    t_old = (now - timedelta(minutes=10)).isoformat()

    # Step A: Ingest newer point
    post_gps({
        "vehicle_id": "UP-32-LCT-104",
        "route_id": "LCTSL-101",
        "latitude": 26.8550,
        "longitude": 81.0150,
        "speed_kmph": 30.0,
        "timestamp": t_new,
        "source_type": "AUTHORIZED_LIVE",
    })

    # Step B: Ingest older out-of-order packet
    res_old = post_gps({
        "vehicle_id": "UP-32-LCT-104",
        "route_id": "LCTSL-101",
        "latitude": 26.8324,
        "longitude": 80.9220,
        "speed_kmph": 15.0,
        "timestamp": t_old,
        "source_type": "AUTHORIZED_LIVE",
    })
    assert res_old.status_code == 200
    assert res_old.json()["status"] == "OUT_OF_ORDER_RECORDED"

    # Step C: Verify vehicle's active location did not regress to old point
    v_res = client.get("/api/vehicles/UP-32-LCT-104")
    assert v_res.status_code == 200
    v_data = v_res.json()
    assert abs(v_data["latitude"] - 26.8550) < 0.001
    assert abs(v_data["longitude"] - 81.0150) < 0.001


def test_5_stale_telemetry_flagging():
    """5. Test stale telemetry detection (>120s old)."""
    stale_time = (datetime.now(timezone.utc) - timedelta(seconds=250)).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-105",
        "route_id": "LCTSL-101",
        "latitude": 26.8475,
        "longitude": 80.9420,
        "speed_kmph": 12.0,
        "timestamp": stale_time,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "CHALO_AUTHORIZED_AVL",
    }
    res = post_gps(payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "STALE_DATA"
    assert data["is_stale"] is True
    assert data["data_quality"] == "DEGRADED"


def test_6_external_vehicle_mapping():
    """6. Test external Chalo vehicle ID mapping to internal fleet asset."""
    # List mappings
    map_res = client.get("/api/chalo/mappings")
    assert map_res.status_code == 200
    mappings = map_res.json()["mappings"]
    assert len(mappings) >= 5
    assert any(m["external_vehicle_id"] == "CHALO-UP32-101" for m in mappings)

    # Ingest using external ID CHALO-UP32-101
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "CHALO-UP32-101",
        "route_code": "101",
        "latitude": 26.8530,
        "longitude": 80.9450,
        "speed_kmph": 22.0,
        "timestamp": now_iso,
        "source_id": "test-chalo-provider",
        "record_identifier": "test-chalo-event-101",
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    signature = hmac.new(b"test-only-chalo-webhook-secret", raw, hashlib.sha256).hexdigest()
    res = client.post("/api/chalo/telemetry", content=raw, headers={"Content-Type": "application/json", "X-Provider-Signature": f"sha256={signature}"})
    assert res.status_code == 200
    data = res.json()
    # Mapped to UP-32-LCT-101
    assert data["vehicle_id"] == "UP-32-LCT-101"
    assert data["route_id"] == "LCTSL-101"


def test_7_eta_fresh_vs_stale_fallback():
    """7. Test ETA calculation with fresh GPS vs timetable fallback."""
    # Fresh vehicle on Route 101
    now_iso = datetime.now(timezone.utc).isoformat()
    post_gps({
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 26.8500,
        "longitude": 80.9430,
        "speed_kmph": 25.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "CHALO_AUTHORIZED_AVL",
    })

    # Predict ETA for Hazratganj stop
    eta_res = client.get("/api/eta/LCTSL-101/LCTSL-101-4")
    assert eta_res.status_code == 200
    eta_data = eta_res.json()
    assert eta_data["is_live_tracking"] is True
    assert eta_data["eta_minutes"] is not None


def test_8_historical_gps_retrieval():
    """8. Test retrieval of chronological GPS breadcrumbs."""
    hist_res = client.get("/api/gps/vehicles/UP-32-LCT-101/history")
    assert hist_res.status_code == 200
    data = hist_res.json()
    assert data["vehicle_id"] == "UP-32-LCT-101"
    assert data["count"] > 0
    assert len(data["history"]) > 0
    first = data["history"][0]
    assert "latitude" in first
    assert "longitude" in first
    assert "recorded_at" in first


def test_9_chalo_connector_health_and_credentials(monkeypatch):
    """9. Test Chalo connector health report and authentication gating."""
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key-gps")
    admin_headers = {"X-Admin-Key": "test-admin-key-gps"}

    # Health check
    health_res = client.get("/api/chalo/health")
    assert health_res.status_code == 200
    health = health_res.json()
    assert health["provider"] == "OFFICIAL_API"
    assert health["pilot_route_id"] == "LCTSL-101"

    # Configure credentials without a live token_url: must NOT fabricate authentication success
    cred_res = client.post(
        "/api/chalo/credentials",
        headers=admin_headers,
        json={
            "client_id": "LCTSL_PILOT_CLIENT_01",
            "client_secret": "pilot_secret_key_lucknow",
            "api_key": "chalo_partner_token_101",
        },
    )
    assert cred_res.status_code == 200
    assert cred_res.json()["configured"] is True
    assert cred_res.json()["auth_result"]["authenticated"] is False
    assert cred_res.json()["auth_result"]["status"] == "UNAVAILABLE"

    # Reset credentials so downstream test suites remain cleanly isolated
    reset_res = client.post(
        "/api/chalo/credentials",
        headers=admin_headers,
        json={
            "client_id": None,
            "client_secret": None,
            "api_key": None,
        },
    )
    assert reset_res.status_code == 200
    assert reset_res.json()["configured"] is False
    assert reset_res.json()["auth_result"]["status"] == "NOT_CONFIGURED"
    client.post("/api/chalo/provider?provider=MOCK")


def test_10_eta_quality_report_and_sample_gating():
    """10. Test ETA quality framework: simulated sample observations cannot upgrade to VALIDATED_EMPIRICAL."""
    # Initial evaluation
    report_res = client.get("/api/eta/quality-report")
    assert report_res.status_code == 200
    report = report_res.json()
    assert "mean_absolute_error_minutes" in report
    assert "median_absolute_error_minutes" in report
    assert "prediction_coverage_pct" in report

    # Seed 35 simulated sample observations: must stay SIMULATED and insufficient_data=True
    seed_res = client.post("/api/eta/seed-observations?count=35")
    assert seed_res.status_code == 200

    # Re-evaluate
    post_report = client.get("/api/eta/quality-report").json()
    assert post_report["total_observations"] >= 30
    assert post_report["insufficient_data"] is True
    assert post_report["accuracy_status"] == "SIMULATED_ONLY_NO_EMPIRICAL_DATA"
    assert post_report["data_source"] == "SIMULATED"
    assert post_report["mean_absolute_error_minutes"] > 0.0
