"""
Automated unit tests for Rathniti AI simulated fleet and coordinate/speed validation.
Milestone 2.1: Lucknow Demo Data & Validation Hardening.

Acceptance Criteria:
- All 5 vehicles return with data_source='SIMULATED' and Lucknow demo coordinates
- Finite numerical validation rejects NaN, +inf, -inf, booleans, and malformed types
- Boundary values (-90.0/90.0 lat, -180.0/180.0 lon, 0.0/150.0 speed) pass
- Out-of-bounds values fail with descriptive validation errors
"""

import math
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import Vehicle

client = TestClient(app)


def test_get_vehicles_endpoint_returns_lucknow_simulated_fleet():
    """Verify GET /vehicles returns HTTP 200, 5 vehicles, and Lucknow coordinates."""
    response = client.get("/vehicles")
    assert response.status_code == 200

    data = response.json()
    assert data["total"] == 5
    assert data["data_source"] == "SIMULATED"
    assert len(data["vehicles"]) == 5

    expected_ids = {"RTH-101", "RTH-102", "RTH-103", "RTH-104", "RTH-105"}
    received_ids = set()

    for v in data["vehicles"]:
        assert v["data_source"] == "SIMULATED"
        assert "vehicle_id" in v
        assert "route_id" in v
        assert v["route_id"].startswith("ROUTE-LKO-")
        assert "latitude" in v
        assert "longitude" in v
        assert "speed_kmph" in v

        # Plausible Lucknow bounding box
        assert 26.70 <= v["latitude"] <= 27.00
        assert 80.80 <= v["longitude"] <= 81.10

        assert 0.0 <= v["speed_kmph"] <= 150.0
        received_ids.add(v["vehicle_id"])

    assert received_ids == expected_ids


# ---------------------------------------------------------------------------
# Boundary value tests (valid limits must succeed)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("valid_lat", [-90.0, -45.0, 0.0, 26.85, 90.0])
def test_vehicle_model_accepts_valid_boundary_latitudes(valid_lat):
    """Verify latitude boundary values [-90.0, 90.0] succeed."""
    veh = Vehicle(
        vehicle_id="RTH-TEST",
        route_id="ROUTE-LKO-TEST",
        status="IN_TRANSIT",
        latitude=valid_lat,
        longitude=80.9450,
        speed_kmph=25.0,
        last_updated="2026-10-26T00:00:00Z",
    )
    assert veh.latitude == valid_lat


@pytest.mark.parametrize("valid_lon", [-180.0, -90.0, 0.0, 80.9450, 180.0])
def test_vehicle_model_accepts_valid_boundary_longitudes(valid_lon):
    """Verify longitude boundary values [-180.0, 180.0] succeed."""
    veh = Vehicle(
        vehicle_id="RTH-TEST",
        route_id="ROUTE-LKO-TEST",
        status="IN_TRANSIT",
        latitude=26.8500,
        longitude=valid_lon,
        speed_kmph=25.0,
        last_updated="2026-10-26T00:00:00Z",
    )
    assert veh.longitude == valid_lon


@pytest.mark.parametrize("valid_speed", [0.0, 0.5, 45.0, 149.9, 150.0])
def test_vehicle_model_accepts_valid_boundary_speeds(valid_speed):
    """Verify speed boundary values [0.0, 150.0] succeed."""
    veh = Vehicle(
        vehicle_id="RTH-TEST",
        route_id="ROUTE-LKO-TEST",
        status="STOPPED" if valid_speed == 0.0 else "IN_TRANSIT",
        latitude=26.8500,
        longitude=80.9450,
        speed_kmph=valid_speed,
        last_updated="2026-10-26T00:00:00Z",
    )
    assert veh.speed_kmph == valid_speed


# ---------------------------------------------------------------------------
# Invalid / non-finite / malformed value tests (must raise ValidationError)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("invalid_lat", [
    float("nan"),
    float("inf"),
    float("-inf"),
    90.0001,
    -90.0001,
    180.0,
    -999.0,
    True,
    False,
])
def test_vehicle_model_rejects_invalid_latitude(invalid_lat):
    """Verify non-finite, out-of-range, and boolean latitudes are rejected."""
    with pytest.raises(ValidationError):
        Vehicle(
            vehicle_id="RTH-TEST",
            route_id="ROUTE-LKO-TEST",
            status="IN_TRANSIT",
            latitude=invalid_lat,
            longitude=80.9450,
            speed_kmph=30.0,
            last_updated="2026-10-26T00:00:00Z",
        )


@pytest.mark.parametrize("invalid_lon", [
    float("nan"),
    float("inf"),
    float("-inf"),
    180.0001,
    -180.0001,
    360.0,
    -999.0,
    True,
    False,
])
def test_vehicle_model_rejects_invalid_longitude(invalid_lon):
    """Verify non-finite, out-of-range, and boolean longitudes are rejected."""
    with pytest.raises(ValidationError):
        Vehicle(
            vehicle_id="RTH-TEST",
            route_id="ROUTE-LKO-TEST",
            status="IN_TRANSIT",
            latitude=26.8500,
            longitude=invalid_lon,
            speed_kmph=30.0,
            last_updated="2026-10-26T00:00:00Z",
        )


@pytest.mark.parametrize("invalid_speed", [
    float("nan"),
    float("inf"),
    float("-inf"),
    -0.0001,
    -10.0,
    150.0001,
    250.0,
    True,
    False,
])
def test_vehicle_model_rejects_invalid_speed(invalid_speed):
    """Verify non-finite, out-of-range, and boolean speeds are rejected."""
    with pytest.raises(ValidationError):
        Vehicle(
            vehicle_id="RTH-TEST",
            route_id="ROUTE-LKO-TEST",
            status="IN_TRANSIT",
            latitude=26.8500,
            longitude=80.9450,
            speed_kmph=invalid_speed,
            last_updated="2026-10-26T00:00:00Z",
        )
