"""
Automated unit tests for Rathniti AI simulated fleet and coordinate/speed validation.
Milestone 2 Acceptance Criteria:
- All vehicles return with data_source='SIMULATED'
- 5 simulated vehicles are present
- Invalid coordinates or speeds are rejected by validation
"""

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import Vehicle

client = TestClient(app)


def test_get_vehicles_endpoint_returns_simulated_fleet():
    """Verify GET /vehicles returns HTTP 200 and 5 simulated vehicles."""
    response = client.get("/vehicles")
    assert response.status_code == 200

    data = response.json()
    assert data["total"] == 5
    assert data["data_source"] == "SIMULATED"
    assert len(data["vehicles"]) == 5

    # Confirm every vehicle is explicitly labeled SIMULATED
    expected_ids = {"RTH-101", "RTH-102", "RTH-103", "RTH-104", "RTH-105"}
    received_ids = set()

    for v in data["vehicles"]:
        assert v["data_source"] == "SIMULATED"
        assert "vehicle_id" in v
        assert "route_id" in v
        assert "latitude" in v
        assert "longitude" in v
        assert "speed_kmph" in v
        assert -90.0 <= v["latitude"] <= 90.0
        assert -180.0 <= v["longitude"] <= 180.0
        assert 0.0 <= v["speed_kmph"] <= 150.0
        received_ids.add(v["vehicle_id"])

    assert received_ids == expected_ids


def test_vehicle_model_rejects_invalid_latitude():
    """Verify latitude outside [-90.0, 90.0] raises a validation error."""
    with pytest.raises(ValidationError) as excinfo:
        Vehicle(
            vehicle_id="RTH-999",
            route_id="ROUTE-TEST",
            status="IN_TRANSIT",
            latitude=95.1234,  # Invalid: > 90
            longitude=77.2090,
            speed_kmph=30.0,
            last_updated="2026-10-25T00:00:00Z",
        )
    assert "Latitude 95.1234 must be between -90.0 and 90.0" in str(excinfo.value)


def test_vehicle_model_rejects_invalid_longitude():
    """Verify longitude outside [-180.0, 180.0] raises a validation error."""
    with pytest.raises(ValidationError) as excinfo:
        Vehicle(
            vehicle_id="RTH-999",
            route_id="ROUTE-TEST",
            status="IN_TRANSIT",
            latitude=28.6139,
            longitude=185.0,  # Invalid: > 180
            speed_kmph=30.0,
            last_updated="2026-10-25T00:00:00Z",
        )
    assert "Longitude 185.0 must be between -180.0 and 180.0" in str(excinfo.value)


def test_vehicle_model_rejects_invalid_speed():
    """Verify negative speed or speed > 150 km/h raises a validation error."""
    # Negative speed
    with pytest.raises(ValidationError) as excinfo_neg:
        Vehicle(
            vehicle_id="RTH-999",
            route_id="ROUTE-TEST",
            status="IN_TRANSIT",
            latitude=28.6139,
            longitude=77.2090,
            speed_kmph=-10.0,  # Invalid: < 0
            last_updated="2026-10-25T00:00:00Z",
        )
    assert "Speed -10.0 km/h must be non-negative" in str(excinfo_neg.value)

    # Excessive speed
    with pytest.raises(ValidationError) as excinfo_high:
        Vehicle(
            vehicle_id="RTH-999",
            route_id="ROUTE-TEST",
            status="IN_TRANSIT",
            latitude=28.6139,
            longitude=77.2090,
            speed_kmph=180.0,  # Invalid: > 150
            last_updated="2026-10-25T00:00:00Z",
        )
    assert "Speed 180.0 km/h must be non-negative and <= 150.0" in str(excinfo_high.value)
