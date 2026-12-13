"""Critical regression tests for Rathniti AI data integrity and provenance."""

from fastapi.testclient import TestClient

from backend.chalo_adapter import AuthorizedChaloConnector
from backend.demand_provenance import DemandProvenanceService
from backend.eta_engine import RealETAEngine
from backend.eta_validator import ETAValidatorService
from backend.main import app
from backend.models import DemandSurveyPayload, ETAObservationCreate


def test_simulated_eta_observations_cannot_become_authorized_live():
    validator = ETAValidatorService()
    validator.seed_sample_observations(count=35)
    report = validator.evaluate_quality()
    assert report.insufficient_data is True
    assert report.accuracy_status == "SIMULATED_ONLY_NO_EMPIRICAL_DATA"
    assert report.data_source == "SIMULATED"


def test_simulated_calculation_basis_rejected_as_authorized_live():
    validator = ETAValidatorService()
    payload = ETAObservationCreate(
        route_id="LCTSL-101",
        stop_id="LCTSL-101-1",
        vehicle_id="RTH-101",
        predicted_eta_minutes=5.0,
        actual_arrival_minutes=6.0,
        prediction_timestamp="2026-12-06T10:00:00+00:00",
        observed_arrival_timestamp="2026-12-06T10:06:00+00:00",
        calculation_basis="SIMULATED_CORRIDOR_SPEED",
        telemetry_age_seconds=10,
        confidence_score=0.9,
        source_type="AUTHORIZED_LIVE",
    )
    try:
        validator.record_observation(payload)
        assert False, "Expected ValueError for simulated basis with AUTHORIZED_LIVE"
    except ValueError as exc:
        assert "Simulated" in str(exc)


def test_fake_chalo_authentication_cannot_report_success():
    unconfigured = AuthorizedChaloConnector(api_key=None, client_id=None, client_secret=None, token_url="")
    res_unconf = unconfigured.authenticate()
    assert res_unconf["authenticated"] is False
    assert res_unconf["status"] == "NOT_CONFIGURED"

    no_url = AuthorizedChaloConnector(api_key="dummy-key", token_url="")
    res_no_url = no_url.authenticate()
    assert res_no_url["authenticated"] is False
    assert res_no_url["status"] == "UNAVAILABLE"


def test_missing_stop_or_unavailable_gps_does_not_fabricate_eta():
    engine = RealETAEngine()
    res = engine.predict_eta(route_id="ROUTE-LKO-101", stop_id="NON-EXISTENT-STOP")
    assert res.eta_minutes is None
    assert res.data_source == "UNAVAILABLE"
    assert res.confidence_score == 0.0
    assert "06:15" not in res.eta_display

    # Valid stop on simulated route without verified live GPS or timetable must not invent "06:15"
    res_sim = engine.predict_eta(route_id="ROUTE-LKO-101", stop_id="STOP-101-1")
    assert res_sim.eta_minutes is None
    assert res_sim.data_source == "UNAVAILABLE"
    assert "06:15" not in res_sim.eta_display


def test_demand_survey_does_not_multiply_or_mark_route_real():
    svc = DemandProvenanceService()
    res = svc.record_survey(
        DemandSurveyPayload(
            route_id="ROUTE-LKO-101",
            stop_id="STOP-101-1",
            time_window="08:00-09:00",
            boardings_count=25,
            alightings_count=4,
            survey_method="MANUAL_TALLY",
            source_name="FIELD_SURVEY",
        )
    )
    assert res["recorded_boardings"] == 25
    assert "not upgraded to REAL" in res["note"]


def test_production_mode_isolates_simulated_operational_data(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    with TestClient(app) as client:
        res = client.get("/api/vehicles")
        assert res.status_code == 503
        assert res.json()["availability"] == "UNAVAILABLE"
