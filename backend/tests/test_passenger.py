"""
Automated unit and integration tests for Rathniti AI Passenger Experience & Unified Mobility APIs.
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_passenger_routes_and_stops():
    # Routes
    res_r = client.get("/api/passenger/routes")
    assert res_r.status_code == 200
    data_r = res_r.json()
    assert data_r["total"] >= 3
    assert data_r["data_source"] == "SIMULATED"

    # Stops
    res_s = client.get("/api/passenger/stops")
    assert res_s.status_code == 200
    data_s = res_s.json()
    assert data_s["total"] >= 10
    assert len(data_s["stops"]) >= 10


def test_passenger_nearby():
    res = client.get("/api/passenger/nearby?lat=26.8467&lon=80.9462")
    assert res.status_code == 200
    data = res.json()
    assert data["data_source"] == "SIMULATED"
    assert len(data["nearby_stops"]) > 0
    assert len(data["nearby_buses"]) == 5

    # Check nearest stop structure
    first_stop = data["nearby_stops"][0]
    assert "name" in first_stop
    assert "distance_m" in first_stop
    assert "walking_time_min" in first_stop

    # Check nearest bus structure
    first_bus = data["nearby_buses"][0]
    assert "vehicle_id" in first_bus
    assert "eta_min" in first_bus
    assert first_bus["occupancy"] in ["LOW", "MODERATE", "HIGH"]


def test_passenger_journey_planner():
    # Direct journey query
    res = client.get("/api/passenger/journey-plan?origin=Charbagh&destination=Munshi Pulia")
    assert res.status_code == 200
    data = res.json()
    assert data["data_source"] == "SIMULATED"
    assert len(data["options"]) >= 2

    # Check options have legs and durations
    for opt in data["options"]:
        assert opt["total_duration_min"] > 0
        assert len(opt["legs"]) > 0
        assert opt["fare_inr"] > 0
        assert opt["crowd_level"] in ["LOW", "MODERATE", "HIGH"]


def test_passenger_bus_detail():
    # Valid vehicle
    res = client.get("/api/passenger/bus/RTH-101")
    assert res.status_code == 200
    data = res.json()
    assert data["vehicle_id"] == "RTH-101"
    assert data["capacity"] == 45
    assert data["available_seats"] >= 0
    assert data["crowd_level"] in ["LOW", "MODERATE", "HIGH"]
    assert len(data["upcoming_stops"]) > 0
    assert data["data_source"] == "SIMULATED"

    # Crowded bus has alternative recommendation
    if data["crowd_level"] == "HIGH":
        assert data["alternative_recommendation"] is not None

    # Invalid vehicle returns 404
    err_res = client.get("/api/passenger/bus/NON-EXISTENT-999")
    assert err_res.status_code == 404


def test_passenger_occupancy():
    res = client.get("/api/passenger/occupancy")
    assert res.status_code == 200
    data = res.json()
    assert data["data_source"] == "SIMULATED"
    assert len(data["vehicles"]) == 5
    for item in data["vehicles"]:
        assert item["capacity"] > 0
        assert item["occupied_seats"] + item["available_seats"] == item["capacity"]
        assert item["crowd_level"] in ["LOW", "MODERATE", "HIGH"]


def test_passenger_alerts():
    res = client.get("/api/passenger/alerts")
    assert res.status_code == 200
    data = res.json()
    assert data["data_source"] == "SIMULATED"
    assert len(data["alerts"]) >= 3
    for alert in data["alerts"]:
        assert alert["title"]
        assert alert["severity"] in ["INFO", "WARNING", "SUCCESS"]


def test_api_aliases_compatibility():
    # /api/vehicles vs /vehicles
    assert client.get("/api/vehicles").status_code == 200
    assert client.get("/vehicles").status_code == 200

    # /api/health vs /health
    assert client.get("/api/health").status_code == 200
    assert client.get("/health").status_code == 200

    # /api/routes vs /routes
    assert client.get("/api/routes").status_code == 200
    assert client.get("/routes").status_code == 200

    # /api/chalo/status vs /chalo/status
    assert client.get("/api/chalo/status").status_code == 200
    assert client.get("/chalo/status").status_code == 200
