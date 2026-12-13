"""Tests for Predictive Bus Trajectory, Multimodal RAPTOR, and Opportunistic Journey Engine."""

from fastapi.testclient import TestClient

from backend.main import app
from backend.routing.availability import availability_evaluator
from backend.routing.models import (
    JourneyPreferences,
    RecalculateJourneyRequest,
    RecommendJourneyRequest,
)
from backend.routing.network_loader import load_transit_network
from backend.routing.opportunistic import OpportunisticJourneyEngine


def test_direct_bus_and_multimodal_recommendations():
    engine = OpportunisticJourneyEngine()
    res = engine.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Munshi Pulia",
            departure_time="08:00",
            preferences=JourneyPreferences(max_walking_distance_m=800.0, max_transfers=2),
        )
    )
    assert res.availability == "AVAILABLE"
    assert res.provenance == "SIMULATED"
    assert res.recommended_journey is not None
    assert res.recommended_journey.feasibility_status == "FEASIBLE"
    assert res.recommended_journey.total_duration_minutes > 0
    assert len(res.recommended_journey.explanations) > 0
    all_opts = [res.recommended_journey] + res.alternatives
    modes_seen = {leg.mode for opt in all_opts for leg in opt.transport_legs}
    assert "BUS" in modes_seen or "METRO" in modes_seen


def test_bus_plus_metro_interchange_when_bus_only_disabled_or_multimodal():
    engine = OpportunisticJourneyEngine()
    # CCS Airport Metro (METRO-only stop) -> Ekana Stadium (BUS-only stop) requires METRO + BUS
    res = engine.recommend(
        RecommendJourneyRequest(
            origin="CCS Airport Metro",
            destination="Ekana Stadium",
            departure_time="08:00",
            preferences=JourneyPreferences(
                max_walking_distance_m=800.0,
                max_transfers=2,
                allowed_modes=["BUS", "METRO", "WALK"],
            ),
        )
    )
    assert res.recommended_journey is not None
    modes = [l.mode for l in res.recommended_journey.transport_legs if l.mode != "WALK"]
    assert "BUS" in modes and "METRO" in modes
    assert res.recommended_journey.transfer_count >= 1


def test_invalid_origin_or_empty_returns_unavailable():
    engine = OpportunisticJourneyEngine()
    res = engine.recommend(
        RecommendJourneyRequest(origin="", destination="Munshi Pulia", departure_time="08:00")
    )
    assert res.availability == "UNAVAILABLE"
    assert res.recommended_journey is None

    res_bad = engine.recommend(
        RecommendJourneyRequest(origin="NonExistentPlaceXYZ", destination="Munshi Pulia", departure_time="08:00")
    )
    assert res_bad.availability == "UNAVAILABLE"
    assert res_bad.recommended_journey is None


def test_max_transfers_zero_excludes_multimodal_only_paths():
    engine = OpportunisticJourneyEngine()
    res = engine.recommend(
        RecommendJourneyRequest(
            origin="CCS Airport Metro",
            destination="Ekana Stadium",
            departure_time="08:00",
            preferences=JourneyPreferences(max_transfers=0, max_walking_distance_m=500.0),
        )
    )
    assert res.availability == "UNAVAILABLE"
    assert res.recommended_journey is None


def test_delayed_and_disrupted_bus_triggers_opportunistic_replanning():
    engine = OpportunisticJourneyEngine()
    initial = engine.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Munshi Pulia",
            departure_time="08:00",
            scenario="normal",
        )
    )
    assert initial.journey_id is not None
    assert initial.recommended_journey is not None

    # Force service disruption on ROUTE-LKO-101
    replanned = engine.recalculate(
        RecalculateJourneyRequest(
            journey_id=initial.journey_id,
            scenario="service_disruption",
        )
    )
    assert replanned is not None
    assert replanned.recalculated is True
    assert replanned.recommended_journey is not None
    # Disrupted ROUTE-LKO-101 must not be in the replanned legs
    used_routes = {l.route_id for l in replanned.recommended_journey.transport_legs if l.route_id}
    assert "ROUTE-LKO-101" not in used_routes


def test_stability_threshold_prevents_unnecessary_thrashing():
    engine = OpportunisticJourneyEngine()
    initial = engine.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Munshi Pulia",
            departure_time="08:00",
            scenario="normal",
        )
    )
    assert initial.journey_id is not None
    stable = engine.recalculate(
        RecalculateJourneyRequest(
            journey_id=initial.journey_id,
            scenario="normal",
            stability_threshold=0.50,
        )
    )
    assert stable is not None
    assert stable.recommendation_changed is False


def test_unknown_availability_never_treated_as_available(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    avail = availability_evaluator.evaluate_network_availability(["ROUTE-LKO-101", "METRO-LKO-NS"])
    assert avail["ROUTE-LKO-101"].availability == "UNKNOWN"
    assert avail["METRO-LKO-NS"].availability == "UNKNOWN"

    net = load_transit_network()
    assert net.is_available is False
    assert net.provenance == "UNAVAILABLE"


def test_trajectory_and_journey_api_endpoints(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        # Moving simulated vehicle RTH-101
        traj = client.get("/api/vehicles/RTH-101/predicted-route")
        assert traj.status_code == 200
        tdata = traj.json()
        assert tdata["provenance"] == "SIMULATED"
        assert tdata["availability"] == "AVAILABLE"
        assert len(tdata["predicted_route_stops"]) > 0
        assert tdata["confidence"] is not None

        # Stationary simulated vehicle RTH-104 (IDLE) -> arrival times unavailable
        traj_idle = client.get("/api/vehicles/RTH-104/predicted-route")
        assert traj_idle.status_code == 200
        assert traj_idle.json()["availability"] == "UNAVAILABLE"
        assert traj_idle.json()["confidence"] is None

        # Recommend & retrieve journey in demo mode
        rec = client.post(
            "/api/journeys/recommend",
            json={
                "origin": "Charbagh Station",
                "destination": "Munshi Pulia",
                "departure_time": "08:00",
            },
        )
        assert rec.status_code == 200
        rdata = rec.json()
        assert rdata["provenance"] == "SIMULATED"
        assert rdata["recommended_journey"] is not None
        jid = rdata["journey_id"]

        fetched = client.get(f"/api/journeys/{jid}")
        assert fetched.status_code == 200
        alts = client.get(f"/api/journeys/{jid}/alternatives")
        assert alts.status_code == 200


def test_production_mode_blocks_journey_and_trajectory_endpoints(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    with TestClient(app) as client:
        assert client.post("/api/journeys/recommend", json={"origin": "A", "destination": "B"}).status_code == 503
        assert client.get("/api/vehicles/RTH-101/predicted-route").status_code == 503
