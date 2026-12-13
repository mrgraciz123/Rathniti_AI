"""Regression tests for Multimodal Metro/Bus/Walk routing, Sustainability CO2e, Traffic Impact, and APIs."""

from fastapi.testclient import TestClient
import pytest

from backend.database import init_db
from backend.main import app
from backend.routing.models import JourneyLeg, JourneyPreferences, JourneyStopRef, RecommendJourneyRequest
from backend.routing.opportunistic import OpportunisticJourneyEngine
from backend.sustainability_service import (
    compute_journey_sustainability,
    compute_network_sustainability_overview,
)


@pytest.fixture(autouse=True)
def _init_tables():
    init_db()


def test_metro_only_bus_only_and_multimodal_transfers(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    eng = OpportunisticJourneyEngine()

    # 1. Metro-only
    metro = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Metro",
            destination="Munshi Pulia Metro",
            departure_time="08:00",
            preferences=JourneyPreferences(allowed_modes=["METRO", "WALK"]),
        )
    )
    assert metro.availability == "AVAILABLE"
    assert metro.recommended_journey is not None
    assert all(l.mode in {"METRO", "WALK"} for l in metro.recommended_journey.transport_legs)
    assert any(l.mode == "METRO" for l in metro.recommended_journey.transport_legs)
    assert metro.recommended_journey.sustainability is not None
    assert metro.recommended_journey.sustainability["availability"] == "AVAILABLE"

    # 2. Bus-only
    bus = eng.recommend(
        RecommendJourneyRequest(
            origin="Charbagh Station",
            destination="Munshi Pulia",
            departure_time="08:00",
            preferences=JourneyPreferences(allowed_modes=["BUS", "WALK"]),
        )
    )
    assert bus.availability == "AVAILABLE"
    assert bus.recommended_journey is not None
    assert all(l.mode in {"BUS", "WALK"} for l in bus.recommended_journey.transport_legs)

    # 3. Metro -> Bus (CCS Airport Metro -> Ekana Stadium)
    m_to_b = eng.recommend(
        RecommendJourneyRequest(
            origin="CCS Airport Metro",
            destination="Ekana Stadium",
            departure_time="08:00",
        )
    )
    assert m_to_b.availability == "AVAILABLE"
    assert m_to_b.recommended_journey is not None
    modes_mb = {l.mode for l in m_to_b.recommended_journey.transport_legs}
    assert {"BUS", "METRO"}.issubset(modes_mb)

    # 4. Bus -> Metro (Ekana Stadium -> CCS Airport Metro)
    b_to_m = eng.recommend(
        RecommendJourneyRequest(
            origin="Ekana Stadium",
            destination="CCS Airport Metro",
            departure_time="08:00",
        )
    )
    assert b_to_m.availability == "AVAILABLE"
    assert b_to_m.recommended_journey is not None
    modes_bm = {l.mode for l in b_to_m.recommended_journey.transport_legs}
    assert {"BUS", "METRO"}.issubset(modes_bm)
    assert "WALK" in modes_bm  # Three-mode journey (BUS + METRO + WALK)


def test_unreachable_invalid_duplicate_and_missing_walking_graph(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    eng = OpportunisticJourneyEngine()

    # Walk-only across long corridor -> UNAVAILABLE
    walk_only = eng.recommend(
        RecommendJourneyRequest(
            origin="CCS Airport Metro",
            destination="Ekana Stadium",
            departure_time="08:00",
            preferences=JourneyPreferences(allowed_modes=["WALK"]),
        )
    )
    assert walk_only.availability == "UNAVAILABLE"

    # Invalid station ID -> UNAVAILABLE
    invalid = eng.recommend(
        RecommendJourneyRequest(origin="INVALID_METRO_XYZ", destination="Charbagh Metro")
    )
    assert invalid.availability == "UNAVAILABLE"

    # Duplicate Metro origin & destination -> ALREADY_AT_DESTINATION, 0 CO2
    dup = eng.recommend(
        RecommendJourneyRequest(origin="Charbagh Metro", destination="Charbagh Metro")
    )
    assert dup.availability == "AVAILABLE"
    assert dup.recommended_journey is not None
    assert dup.recommended_journey.total_duration_minutes == 0.0
    assert dup.recommended_journey.sustainability["co2_saved_kg"] == 0.0
    assert dup.walking_graph_imported is False


def test_emission_calculation_no_double_counting_and_missing_factors():
    s1 = JourneyStopRef(stop_id="S1", stop_name="A", latitude=26.83, longitude=80.92)
    s2 = JourneyStopRef(stop_id="S2", stop_name="B", latitude=26.85, longitude=80.94)
    s3 = JourneyStopRef(stop_id="S3", stop_name="C", latitude=26.88, longitude=80.98)

    legs = [
        JourneyLeg(
            mode="BUS", route_id="R1", boarding_stop=s1, alighting_stop=s2,
            departure_time="08:00", arrival_time="08:10", expected_duration_minutes=10.0,
            distance_meters=5000.0, provenance="SIMULATED",
        ),
        JourneyLeg(
            mode="WALK", boarding_stop=s2, alighting_stop=s2,
            departure_time="08:10", arrival_time="08:12", expected_duration_minutes=2.0,
            distance_meters=200.0, provenance="SIMULATED",
        ),
        JourneyLeg(
            mode="METRO", route_id="METRO-LKO-NS", boarding_stop=s2, alighting_stop=s3,
            departure_time="08:15", arrival_time="08:25", expected_duration_minutes=10.0,
            distance_meters=5000.0, provenance="SIMULATED",
        ),
    ]

    impact = compute_journey_sustainability(legs)
    assert impact.availability == "AVAILABLE"
    assert impact.is_estimated is True
    assert impact.bus_distance_km == 5.0
    assert impact.metro_distance_km == 5.0
    assert impact.walking_distance_km == 0.2
    assert impact.total_distance_km == 10.2
    # Public CO2 = (5*68 + 5*28)/1000 = 0.480 kg; Baseline = 10.2*142/1000 = 1.4484 kg; Saved = 0.968 kg
    assert impact.public_transport_co2_kg == 0.48
    assert impact.baseline_private_co2_kg == 1.448
    assert impact.co2_saved_kg == 0.968
    assert impact.estimated_private_trips_avoided == 0.77
    assert impact.estimated_vkt_avoided_km == 7.69
    assert impact.avoided_trips_status == "AVAILABLE"
    assert "Tank-to-Wheel" in impact.system_boundary
    assert impact.green_mobility_score is not None and 0 < impact.green_mobility_score <= 100

    # Walking-only journey must fail closed on avoided-car attribution (UNAVAILABLE)
    walk_only = compute_journey_sustainability([
        JourneyLeg(
            mode="WALK", boarding_stop=s1, alighting_stop=s2,
            departure_time="08:00", arrival_time="08:08", expected_duration_minutes=8.0,
            distance_meters=600.0, provenance="SIMULATED",
        )
    ])
    assert walk_only.public_transport_co2_kg == 0.0
    assert walk_only.avoided_trips_status == "UNAVAILABLE"
    assert walk_only.estimated_private_trips_avoided is None
    assert walk_only.estimated_vkt_avoided_km is None
    assert walk_only.co2_saved_kg is None

    # Zero-distance journey must also report avoided_trips_status == UNAVAILABLE
    zero = compute_journey_sustainability([])
    assert zero.public_transport_co2_kg == 0.0
    assert zero.co2_saved_kg == 0.0
    assert zero.avoided_trips_status == "UNAVAILABLE"
    assert zero.estimated_private_trips_avoided is None

    # Missing emission factor must fail closed -> UNAVAILABLE
    missing = compute_journey_sustainability(legs, emission_factors={"BUS": 68.0})
    assert missing.availability == "UNAVAILABLE"
    assert missing.co2_saved_kg is None


def test_multimodal_and_sustainability_api_and_production_isolation(monkeypatch):
    client = TestClient(app)

    # Demo mode: exposes Bus + Metro and sustainability overview
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    net_res = client.get("/api/network/multimodal")
    assert net_res.status_code == 200
    net_data = net_res.json()
    assert net_data["availability"] == "AVAILABLE"
    assert net_data["provenance"] == "SIMULATED"
    modes = {r["mode"] for r in net_data["routes"]}
    assert modes == {"BUS", "METRO"}

    sust_res = client.get("/api/sustainability/overview?is_peak=true")
    assert sust_res.status_code == 200
    sust = sust_res.json()
    assert sust["availability"] == "AVAILABLE"
    assert sust["is_estimated"] is True
    assert sust["total_co2_saved_kg_hr"] > 0
    assert sust["bus_passenger_trips_hr"] > 0
    assert sust["metro_passenger_trips_hr"] > 0
    assert len(sust["route_comparisons"]) >= 5
    assert any("does not claim measured traffic-count" in d.lower() for d in sust["disclaimers"])

    # Production mode: must fail closed
    monkeypatch.setenv("RATHNITI_ENV", "production")
    prod_overview = compute_network_sustainability_overview(is_peak=True)
    assert prod_overview.availability == "UNAVAILABLE"
    assert prod_overview.total_co2_saved_kg_hr is None
