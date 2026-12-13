"""Unit tests for the deterministic rule-based FleetOptimizer."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from backend.models import DemandForecastInput
from backend.optimizer import FleetOptimizer


def _vehicle(vid: str, route_id: str, status: str = "IN_TRANSIT", capacity: int = 45):
    return SimpleNamespace(vehicle_id=vid, route_id=route_id, status=status, capacity=capacity)


def _route(rid: str, cycle: float = 45.0):
    return SimpleNamespace(route_id=rid, base_cycle_time_min=cycle)


def _demand(rid: str, demand: int, is_simulated: bool = True):
    return SimpleNamespace(
        route_id=rid,
        hourly_passenger_demand=demand,
        is_simulated=is_simulated,
        source_type="SIMULATED" if is_simulated else "MANUAL_VERIFIED",
    )


def test_no_available_vehicles():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="MAINTENANCE", capacity=45)],
        routes=[_route("R1", 45.0)],
        demands={"R1": _demand("R1", 120)},
        is_peak=True,
    )
    assert res.improvement_pct == 0.0
    assert res.total_emissions_saved_kg == 0.0
    assert res.allocations[0].assigned_vehicle_ids == []
    assert res.allocations[0].unallocated_demand == 120
    assert any("NO_ELIGIBLE_VEHICLES" in e for e in res.explanations)


def test_insufficient_fleet_capacity_reports_infeasible():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="IN_TRANSIT", capacity=40)],
        routes=[_route("R1", 60.0)],  # 1 trip/hr -> 40 pax/hr max
        demands={"R1": _demand("R1", 200)},
        is_peak=True,
    )
    assert res.allocations[0].unallocated_demand == 160
    assert any("INFEASIBLE_CAPACITY" in e for e in res.explanations)


def test_overcrowded_route_receives_idle_reserve():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V1", "R1", status="IN_TRANSIT", capacity=45),
            _vehicle("V2", "R2", status="IDLE", capacity=45),
        ],
        routes=[_route("R1", 45.0), _route("R2", 60.0)],
        demands={"R1": _demand("R1", 160), "R2": _demand("R2", 30)},
        is_peak=True,
    )
    r1_alloc = next(a for a in res.allocations if a.route_id == "R1")
    assert "V1" in r1_alloc.assigned_vehicle_ids
    assert "V2" in r1_alloc.assigned_vehicle_ids
    assert res.improvement_pct > 0.0


def test_underutilized_route_donates_surplus_vehicle():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V1", "R1", status="IN_TRANSIT", capacity=45),
            _vehicle("V2", "R2", status="IN_TRANSIT", capacity=45),
            _vehicle("V3", "R2", status="IN_TRANSIT", capacity=45),
        ],
        routes=[_route("R1", 60.0), _route("R2", 30.0)],  # R2: 2 trips/hr * 45 = 90 per bus
        demands={"R1": _demand("R1", 90), "R2": _demand("R2", 60)},
        is_peak=True,
    )
    r1_alloc = next(a for a in res.allocations if a.route_id == "R1")
    r2_alloc = next(a for a in res.allocations if a.route_id == "R2")
    assert len(r1_alloc.assigned_vehicle_ids) == 2
    assert len(r2_alloc.assigned_vehicle_ids) == 1


def test_invalid_maintenance_and_zero_capacity_vehicles_never_assigned():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V_MAINT", "R1", status="MAINTENANCE", capacity=50),
            _vehicle("V_ZERO", "R1", status="IDLE", capacity=0),
            _vehicle("V_OK", "R1", status="IN_TRANSIT", capacity=45),
        ],
        routes=[_route("R1", 60.0)],
        demands={"R1": _demand("R1", 100)},
        is_peak=True,
    )
    assigned = res.allocations[0].assigned_vehicle_ids
    assert assigned == ["V_OK"]
    assert "V_MAINT" not in assigned
    assert "V_ZERO" not in assigned


def test_missing_demand_defaults_to_zero_not_fabricated():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="IN_TRANSIT", capacity=45)],
        routes=[_route("R1", 45.0)],
        demands={},
        is_peak=True,
    )
    assert res.allocations[0].passenger_demand == 0
    assert res.allocations[0].unallocated_demand == 0
    assert res.allocations[0].expected_utilization_pct == 0.0
    assert res.total_emissions_saved_kg == 0.0


def test_capacity_constraint_respected_per_vehicle():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="IN_TRANSIT", capacity=30)],
        routes=[_route("R1", 60.0)],  # 1 trip/hr * 30 = 30 pax/hr
        demands={"R1": _demand("R1", 50)},
        is_peak=True,
    )
    assert res.allocations[0].unallocated_demand == 20
    assert res.allocations[0].expected_utilization_pct == 100.0


def test_no_unnecessary_reassignment_when_demand_already_met():
    opt = FleetOptimizer()
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V1", "R1", status="IN_TRANSIT", capacity=50),
            _vehicle("V2", "R2", status="IN_TRANSIT", capacity=50),
        ],
        routes=[_route("R1", 30.0), _route("R2", 30.0)],  # 100 pax/hr each
        demands={"R1": _demand("R1", 80), "R2": _demand("R2", 80)},
        is_peak=True,
    )
    r1_alloc = next(a for a in res.allocations if a.route_id == "R1")
    r2_alloc = next(a for a in res.allocations if a.route_id == "R2")
    assert r1_alloc.assigned_vehicle_ids == ["V1"]
    assert r2_alloc.assigned_vehicle_ids == ["V2"]
    assert res.improvement_pct == 0.0
    assert any("NO_REDEPLOYMENT_NEEDED" in e for e in res.explanations)


def test_forecast_materially_changes_allocation_and_sets_flag():
    """BUG-006: Validated RF v2 forecast scales 15m arrivals x4 and triggers reserve allocation."""
    opt = FleetOptimizer()
    now = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)
    # Baseline R1 demand is 40 (covered by V1=45), but forecast predicts 40 pax in 15m -> 160/hr
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V1", "R1", status="IN_TRANSIT", capacity=45),
            _vehicle("V2", "R2", status="IDLE", capacity=45),
        ],
        routes=[_route("R1", 60.0), _route("R2", 60.0)],
        demands={"R1": _demand("R1", 40), "R2": _demand("R2", 30)},
        is_peak=True,
        forecasts=[
            DemandForecastInput(
                route_id="R1",
                horizon_min=15,
                predicted_demand=40.0,
                generated_at=now.isoformat(),
                source_provenance="SIMULATED",
            )
        ],
        now_utc=now,
    )
    assert res.demand_forecast_used is True
    r1_alloc = next(a for a in res.allocations if a.route_id == "R1")
    assert r1_alloc.passenger_demand == 160
    assert "V2" in r1_alloc.assigned_vehicle_ids
    assert any("FORECAST_INPUT_APPLIED" in e for e in res.explanations)


def test_forecast_prefers_nearest_valid_horizon_deterministically():
    opt = FleetOptimizer()
    now = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="IN_TRANSIT", capacity=45)],
        routes=[_route("R1", 60.0)],
        demands={"R1": _demand("R1", 40)},
        forecasts=[
            {"route_id": "R1", "horizon_min": 60, "predicted_demand": 25.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
            {"route_id": "R1", "horizon_min": 15, "predicted_demand": 15.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
            {"route_id": "R1", "horizon_min": 30, "predicted_demand": 20.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
        ],
        now_utc=now,
    )
    assert res.demand_forecast_used is True
    assert res.allocations[0].passenger_demand == 60  # 15.0 * 4 from 15m horizon


def test_forecast_rejects_stale_malformed_unavailable_and_invalid_inputs():
    opt = FleetOptimizer()
    now = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)
    stale_ts = (now - timedelta(hours=2)).isoformat()
    res = opt.optimize_from_records(
        vehicles=[_vehicle("V1", "R1", status="IN_TRANSIT", capacity=45)],
        routes=[_route("R1", 60.0)],
        demands={"R1": _demand("R1", 40)},
        forecasts=[
            {"route_id": "R1", "horizon_min": 15, "predicted_demand": 30.0, "generated_at": stale_ts, "source_provenance": "SIMULATED"},
            {"route_id": "R1", "horizon_min": 15, "predicted_demand": 30.0, "generated_at": "not-a-date", "source_provenance": "SIMULATED"},
            {"route_id": "R1", "horizon_min": 15, "predicted_demand": 30.0, "generated_at": now.isoformat(), "source_provenance": "UNAVAILABLE"},
            {"route_id": "R1", "horizon_min": 45, "predicted_demand": 30.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
            {"route_id": "R1", "horizon_min": 15, "predicted_demand": float("nan"), "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
            {"route_id": "R_UNKNOWN", "horizon_min": 15, "predicted_demand": 30.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
        ],
        now_utc=now,
    )
    assert res.demand_forecast_used is False
    assert res.allocations[0].passenger_demand == 40
    assert any("FORECAST_FALLBACK" in e for e in res.explanations)


def test_forecast_mixed_valid_and_invalid_applies_only_valid():
    opt = FleetOptimizer()
    now = datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)
    res = opt.optimize_from_records(
        vehicles=[
            _vehicle("V1", "R1", status="IN_TRANSIT", capacity=45),
            _vehicle("V2", "R2", status="IN_TRANSIT", capacity=45),
        ],
        routes=[_route("R1", 60.0), _route("R2", 60.0)],
        demands={"R1": _demand("R1", 40), "R2": _demand("R2", 40)},
        forecasts=[
            {"route_id": "R1", "horizon_min": 30, "predicted_demand": 12.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
            {"route_id": "R2", "horizon_min": 30, "predicted_demand": -5.0, "generated_at": now.isoformat(), "source_provenance": "SIMULATED"},
        ],
        now_utc=now,
    )
    assert res.demand_forecast_used is True
    r1_alloc = next(a for a in res.allocations if a.route_id == "R1")
    r2_alloc = next(a for a in res.allocations if a.route_id == "R2")
    assert r1_alloc.passenger_demand == 48
    assert r2_alloc.passenger_demand == 40
    assert any("FORECAST_INPUT_APPLIED" in e for e in res.explanations)
    assert any("FORECAST_FALLBACK" in e for e in res.explanations)
