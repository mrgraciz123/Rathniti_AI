"""
Phase 9 Acceptance Tests: Transition to Real-World Mobility Data (LCTSL Integration).
Verifies:
1. Import of official route information (LCTSL Route 101)
2. Stop sequence & coordinate boundary validation
3. Real GPS telemetry ingestion
4. Stale telemetry detection (>120s)
5. Vehicle-to-route mapping
6. Real ETA calculation with confidence scores
7. Privacy-conscious passenger demand ingestion (zero PII)
8. Data provenance auditing
9. Simulation versus live data separation
10. Passenger and operator dashboard data consistency
"""

from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def post_gps(payload):
    payload = dict(payload)
    payload.setdefault("source_id", "test-lctsl-provider")
    payload.setdefault("record_identifier", f"test-event-{payload['vehicle_id']}-{payload['timestamp'].replace('+', '')}")
    return client.post("/api/gps/telemetry", json=payload, headers={"X-Provider-API-Key": "test-only-lctsl-api-key"})


def test_import_official_route_information():
    """1. Test official LCTSL Route 101 timetable and route metadata."""
    res = client.get("/api/routes/101/timetable")
    assert res.status_code == 200
    data = res.json()
    assert data["route_id"] == "LCTSL-101"
    assert "Charbagh" in data["route_name"]
    assert "BBD" in data["route_name"]
    assert data["frequency_min"] == 9
    assert data["depot"] == "Gomti Nagar Depot"
    assert data["source_type"] == "OFFICIAL_STATIC"
    assert data["is_simulated"] is False
    assert len(data["entries"]) >= 20  # Multiple departures from 06:15 to 20:00


def test_stop_validation_and_boundaries():
    """2. Test stop sequence and Lucknow geographical bounding validation."""
    routes_res = client.get("/api/routes")
    assert routes_res.status_code == 200
    routes = routes_res.json()["routes"]
    lctsl_route = next((r for r in routes if r["route_id"] == "LCTSL-101"), None)
    assert lctsl_route is not None
    assert len(lctsl_route["stops"]) == 8
    assert lctsl_route["is_simulated"] is False

    for stop in lctsl_route["stops"]:
        # Verify valid Lucknow coordinates
        assert 26.60 <= stop["latitude"] <= 27.20
        assert 80.70 <= stop["longitude"] <= 81.30
        assert stop["source_type"] == "OFFICIAL_STATIC"


def test_real_gps_ingestion():
    """3. Test real GPS ingestion with valid coordinate payload."""
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-101",
        "route_id": "LCTSL-101",
        "latitude": 26.8530,
        "longitude": 80.9450,
        "speed_kmph": 24.5,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "LCTSL_AVL_GATEWAY",
        "driver_consent_verified": True,
        "device_id": "AVL-BOX-901",
    }
    res = post_gps(payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ACCEPTED"
    assert data["vehicle_id"] == "UP-32-LCT-101"
    assert data["is_stale"] is False
    assert data["data_quality"] == "VERIFIED"


def test_stale_telemetry_detection():
    """4. Test stale telemetry detection (>120s old)."""
    stale_time = (datetime.now(timezone.utc) - timedelta(seconds=200)).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-102",
        "route_id": "LCTSL-101",
        "latitude": 26.8420,
        "longitude": 80.9330,
        "speed_kmph": 18.0,
        "timestamp": stale_time,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "LCTSL_AVL_GATEWAY",
        "driver_consent_verified": True,
    }
    res = post_gps(payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "STALE_DATA"
    assert data["is_stale"] is True
    assert data["data_quality"] == "DEGRADED"


def test_vehicle_to_route_mapping():
    """5. Test vehicle-to-route stop mapping."""
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "vehicle_id": "UP-32-LCT-103",
        "route_id": "LCTSL-101",
        "latitude": 26.8530,  # Exactly at Hazratganj stop
        "longitude": 80.9450,
        "speed_kmph": 0.0,
        "timestamp": now_iso,
        "source_type": "AUTHORIZED_LIVE",
        "source_name": "LCTSL_AVL_GATEWAY",
        "driver_consent_verified": True,
    }
    res = post_gps(payload)
    assert res.status_code == 200
    data = res.json()
    assert data["mapped_stop_id"] == "LCTSL-101-4"  # Hazratganj Chauraha


def test_eta_calculation_and_fallback():
    """6. Test real ETA calculation with confidence scores and live fallback."""
    # Active live vehicle on LCTSL-101 was ingested in previous test
    res = client.get("/api/eta/LCTSL-101/LCTSL-101-6")
    assert res.status_code == 200
    data = res.json()
    assert data["confidence_score"] > 0.5
    assert data["route_id"] == "LCTSL-101"
    assert data["stop_name"] == "Patrakar Puram"
    assert "min" in data["eta_display"] or "Live location unavailable" in data["eta_display"]


def test_passenger_demand_privacy_ingestion():
    """7. Test privacy-compliant boarding count ingestion (zero PII)."""
    survey_payload = {
        "route_id": "LCTSL-101",
        "stop_id": "LCTSL-101-1",
        "time_window": "08:00-09:00",
        "boardings_count": 48,
        "alightings_count": 5,
        "survey_method": "MANUAL_TALLY",
        "source_name": "LCTSL_FIELD_CONDUCTOR_SURVEY",
    }
    res = client.post("/api/demand/survey", json=survey_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["privacy_status"] == "ZERO_PII_AGGREGATE_COMPLIANT"
    assert data["recorded_boardings"] == 48


def test_provenance_audit():
    """8. Test data provenance audit across routes and demand."""
    res = client.get("/api/provenance/audit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "audit_complete"
    assert data["separation_enforced"] is True
    assert len(data["routes_audited"]) > 0


def test_simulation_vs_live_separation():
    """9. Test clear distinction: real LCTSL vs simulated prototype records."""
    routes_res = client.get("/api/routes")
    routes = routes_res.json()["routes"]
    lctsl_route = next(r for r in routes if r["route_id"] == "LCTSL-101")
    proto_route = next(r for r in routes if r["route_id"] == "ROUTE-LKO-101")

    # Real route
    assert lctsl_route["is_simulated"] is False
    assert lctsl_route["source_type"] == "OFFICIAL_STATIC"

    # Simulated prototype route
    assert proto_route["is_simulated"] is True
    assert proto_route["source_type"] == "SIMULATED"


def test_passenger_operator_consistency():
    """10. Test that Passenger and Operator endpoints share the exact same underlying fleet data."""
    passenger_routes = client.get("/api/passenger/routes").json()["routes"]
    operator_routes = client.get("/api/routes").json()["routes"]
    assert len(passenger_routes) == len(operator_routes)

    passenger_v = client.get("/api/passenger/nearby").json()["nearby_buses"]
    operator_v = client.get("/api/vehicles").json()["vehicles"]
    # Vehicle count consistency
    assert len(passenger_v) == len(operator_v)
