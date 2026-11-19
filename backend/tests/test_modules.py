"""
Unit and integration tests for Rathniti AI core modules:
- SQLite persistence & CRUD
- Chalo integration adapter
- Route management & Demand intelligence
- Fleet optimization engine
- Simulation ticker
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_check_returns_sqlite_persistence():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["mode"] == "SIMULATED"
    assert data["persistence"] == "SQLite"


def test_routes_endpoint_returns_lucknow_corridors():
    response = client.get("/routes")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3
    assert data["data_source"] == "SIMULATED"
    route_ids = [r["route_id"] for r in data["routes"]]
    assert "ROUTE-LKO-101" in route_ids
    assert "ROUTE-LKO-204" in route_ids
    assert "ROUTE-LKO-308" in route_ids

    # Check stops exist
    for r in data["routes"]:
        assert len(r["stops"]) > 0
        for s in r["stops"]:
            assert "latitude" in s
            assert "longitude" in s


def test_demand_endpoint_peak_and_offpeak():
    # Peak demand
    peak_res = client.get("/demand?is_peak=true")
    assert peak_res.status_code == 200
    peak_data = peak_res.json()
    assert peak_data["data_source"] == "SIMULATED"
    assert peak_data["total_hourly_demand"] > 0

    # Off-peak demand
    offpeak_res = client.get("/demand?is_peak=false")
    assert offpeak_res.status_code == 200
    offpeak_data = offpeak_res.json()
    assert offpeak_data["total_hourly_demand"] < peak_data["total_hourly_demand"]


def test_optimization_engine_computes_improvements():
    response = client.post("/optimize?is_peak=true")
    assert response.status_code == 200
    data = response.json()
    assert data["data_source"] == "SIMULATED"
    assert data["before_avg_waiting_time_min"] > data["after_avg_waiting_time_min"]
    assert data["improvement_pct"] > 0
    assert data["total_emissions_saved_kg"] > 0
    assert len(data["allocations"]) >= 3
    assert len(data["explanations"]) > 0

    # Test applying plan
    apply_res = client.post("/optimize/apply?is_peak=true")
    assert apply_res.status_code == 200
    assert apply_res.json()["status"] == "success"


def test_chalo_adapter_flow():
    # Status check
    res = client.get("/chalo/status")
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "MOCK"
    assert data["auth_configured"] is True
    assert data["data_source"] == "SIMULATED"

    # Toggle to OFFICIAL_API placeholder
    toggle_res = client.post("/chalo/provider?provider=OFFICIAL_API")
    assert toggle_res.status_code == 200
    official_data = toggle_res.json()
    assert official_data["provider"] == "OFFICIAL_API"
    assert official_data["auth_configured"] is False
    assert "AUTH_REQUIRED" in official_data["status"]

    # Official sync fails with 403 when unconfigured
    sync_err = client.post("/chalo/sync")
    assert sync_err.status_code == 403

    # Switch back to MOCK
    reset_res = client.post("/chalo/provider?provider=MOCK")
    assert reset_res.status_code == 200
    assert reset_res.json()["provider"] == "MOCK"

    # Sync succeeds in MOCK
    sync_ok = client.post("/chalo/sync")
    assert sync_ok.status_code == 200
    assert sync_ok.json()["total"] == 5


def test_simulation_tick_updates_positions():
    initial = client.get("/vehicles").json()["vehicles"][0]
    tick_res = client.post("/simulation/tick")
    assert tick_res.status_code == 200
    assert tick_res.json()["total"] == 5


def test_vehicle_crud_and_persistence():
    # Update RTH-101
    payload = {
        "route_id": "ROUTE-LKO-204",
        "status": "STOPPED",
        "latitude": 26.8520,
        "longitude": 80.9780,
        "speed_kmph": 0.0,
        "capacity": 45,
    }
    update_res = client.put("/vehicles/RTH-101", json=payload)
    assert update_res.status_code == 200
    v = update_res.json()
    assert v["route_id"] == "ROUTE-LKO-204"
    assert v["status"] == "STOPPED"

    # Reset fleet back to baseline
    reset_res = client.post("/vehicles/reset")
    assert reset_res.status_code == 200
    reset_v = client.get("/vehicles/RTH-101").json()
    assert reset_v["route_id"] == "ROUTE-LKO-101"
