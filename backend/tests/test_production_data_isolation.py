from datetime import datetime, timedelta, timezone
from pathlib import Path
import ast
import os
import subprocess
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

from backend.data_availability import (
    Availability,
    ProviderDataError,
    assess_availability,
    validate_vehicle_position,
)
from backend.main import app


client = TestClient(app)
NOW = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "path",
    ["/api/vehicles", "/api/routes", "/api/demand", "/api/passenger/nearby", "/api/optimize"],
)
def test_production_without_provider_returns_only_unavailable(monkeypatch, path):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    monkeypatch.delenv("RATHNITI_LIVE_PROVIDER", raising=False)
    response = client.get(path) if path != "/api/optimize" else client.post(path)
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] is None
    assert response.json()["verification_status"] == "UNKNOWN"
    assert response.json()["freshness_status"] == "UNAVAILABLE"
    assert response.json()["source_metadata"] is None
    assert "RTH-" not in response.text


def test_production_with_disconnected_provider_is_unavailable(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    monkeypatch.setenv("RATHNITI_LIVE_PROVIDER", "unregistered-provider")
    response = client.get("/api/vehicles")
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] is None


def test_production_with_stale_data_is_not_live(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    observed = (NOW - timedelta(minutes=10)).isoformat()
    assert assess_availability(
        configured=True,
        connected=True,
        verified=True,
        observed_at=observed,
        live_after_seconds=30,
        stale_after_seconds=120,
        now=NOW,
    ) == Availability.STALE
    response = client.get("/api/vehicles")
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] is None


def test_invalid_provider_response_is_unknown():
    with pytest.raises(ProviderDataError, match="invalid latitude"):
        validate_vehicle_position(
            {
                "vehicle_id": "BUS-1",
                "latitude": "not-a-number",
                "longitude": 80.9,
                "recorded_at": NOW.isoformat(),
            },
            {"BUS-1"},
        )
    assert assess_availability(
        configured=True,
        connected=True,
        verified=True,
        observed_at="not-a-timestamp",
        live_after_seconds=30,
        stale_after_seconds=120,
        now=NOW,
    ) == Availability.UNKNOWN


def test_unknown_vehicle_is_rejected_without_creating_a_position():
    with pytest.raises(ProviderDataError, match="unknown vehicle") as exc:
        validate_vehicle_position(
            {
                "vehicle_id": "NOT-MAPPED",
                "latitude": 26.8,
                "longitude": 80.9,
                "recorded_at": NOW.isoformat(),
            },
            {"BUS-1"},
        )
    assert exc.value.availability == Availability.UNKNOWN


def test_production_invalid_provider_payload_cannot_reach_operational_response(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    response = client.post(
        "/api/gps/telemetry",
        json={"vehicle_id": "BUS-1", "latitude": "invalid", "longitude": 80.9},
    )
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] is None


def test_production_unknown_vehicle_payload_cannot_create_or_return_a_position(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    response = client.post(
        "/api/gps/telemetry",
        json={
            "vehicle_id": "NOT-MAPPED",
            "route_id": "ROUTE-UNKNOWN",
            "latitude": 26.8,
            "longitude": 80.9,
            "speed_kmph": 12,
            "timestamp": NOW.isoformat(),
        },
    )
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] is None


def test_testing_environment_keeps_synthetic_fixtures_isolated():
    assert client.get("/api/health").json()["mode"] == "testing"
    response = client.get("/api/vehicles")
    assert response.status_code == 200
    assert response.json()["data_source"] == "SIMULATED"
    assert response.json()["vehicles"]


def test_missing_environment_configuration_defaults_to_production(monkeypatch):
    monkeypatch.delenv("RATHNITI_ENV", raising=False)
    health = client.get("/health").json()
    assert health["mode"] == "production"
    assert health["data_availability"] == "UNAVAILABLE"
    response = client.get("/vehicles")
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"


def test_production_database_is_separate_and_starts_without_seeded_records():
    with tempfile.TemporaryDirectory(prefix="rathniti-prod-test-") as folder:
        database_url = f"sqlite:///{Path(folder) / 'production.db'}"
        env = os.environ.copy()
        env["RATHNITI_ENV"] = "production"
        env["RATHNITI_DATABASE_URL"] = database_url
        code = (
            "from backend.database import init_db, SessionLocal, VehicleDB, RouteDB, DemandDB; "
            "init_db(); db=SessionLocal(); "
            "print(db.query(VehicleDB).count(), db.query(RouteDB).count(), db.query(DemandDB).count()); db.close()"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).resolve().parents[2],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout.strip() == "0 0 0"


def test_default_production_database_is_not_the_development_database():
    env = os.environ.copy()
    env["RATHNITI_ENV"] = "production"
    env.pop("RATHNITI_DATABASE_URL", None)
    result = subprocess.run(
        [sys.executable, "-c", "from backend.database import DB_CONNECTION_URI; print(DB_CONNECTION_URI)"],
        cwd=Path(__file__).resolve().parents[2],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "rathniti-production.db" in result.stdout
    assert "rathniti.db" not in result.stdout.replace("rathniti-production.db", "")


def test_production_allows_only_static_osm_network_status(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    response = client.get("/api/road/data-status")
    assert response.status_code == 200
    assert response.json()["availability"] == "UNAVAILABLE"
    assert response.json()["data"] == []


def test_production_keeps_weather_disabled(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    monkeypatch.setenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", "true")
    response = client.get("/api/weather/lucknow")
    assert response.status_code == 503
    assert response.json()["availability"] == "UNAVAILABLE"


def test_production_modules_do_not_import_test_fixtures():
    backend_root = Path(__file__).resolve().parents[1]
    production_roots = [backend_root, backend_root / "transit_data", backend_root / "walking"]
    for root in production_roots:
        for source in root.glob("*.py"):
            tree = ast.parse(source.read_text(encoding="utf-8"))
            imported_names = [
                node.module or ""
                for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom)
            ]
            imported_names.extend(
                alias.name
                for node in ast.walk(tree)
                if isinstance(node, ast.Import)
                for alias in node.names
            )
            assert not any("backend.tests" in name or "tests.fixtures" in name for name in imported_names), source


def test_data_availability_states_cover_provider_lifecycle():
    def status(**overrides):
        values = dict(
            configured=True,
            connected=True,
            verified=True,
            observed_at=NOW.isoformat(),
            live_after_seconds=30,
            stale_after_seconds=120,
            now=NOW,
        )
        values.update(overrides)
        return assess_availability(**values)

    assert status() == Availability.LIVE
    assert status(observed_at=(NOW - timedelta(seconds=60)).isoformat()) == Availability.DELAYED
    assert status(observed_at=(NOW - timedelta(seconds=300)).isoformat()) == Availability.STALE
    assert status(connected=False) == Availability.UNAVAILABLE
    assert status(verified=False) == Availability.UNKNOWN
