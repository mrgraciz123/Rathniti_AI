"""
Reviewer Demo & Deployment Validation Tests:
- Demo replay catalog & forecast end-to-end
- Clean startup database seeding in demo mode
- Public demo API allowlist (blocks admin, provider, GPS, and write endpoints)
- CORS origin enforcement (no wildcard with credentials)
- Production mode strict quarantine preserved
"""

import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app


def test_demo_catalog_and_forecast_end_to_end(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        cat_resp = client.get("/ml/demo-catalog")
        assert cat_resp.status_code == 200
        cat = cat_resp.json()
        assert cat["provenance"] == "SIMULATED"
        assert cat["replay_mode"] == "HISTORICAL_SIMULATED_REPLAY"
        assert len(cat["routes"]) == 4
        assert len(cat["timestamps"]) > 0
        assert "D:\\" not in str(cat) and "C:\\" not in str(cat) and ".csv" not in str(cat)

        first_route = cat["routes"][0]
        first_stop = first_route["stops"][0]
        first_ts = cat["timestamps"][0]

        fc_resp = client.post(
            "/ml/demo-forecast",
            json={
                "route_id": first_route["route_id"],
                "stop_id": first_stop["stop_id"],
                "timestamp": first_ts,
            },
        )
        assert fc_resp.status_code == 200
        fc = fc_resp.json()
        assert fc["source_provenance"] == "SIMULATED"
        assert fc["replay_mode"] == "HISTORICAL_SIMULATED_REPLAY"
        assert fc["prediction_15m"] >= 0.0
        assert fc["prediction_30m"] >= 0.0
        assert fc["prediction_60m"] >= 0.0
        assert fc["model_version"] == "rf_demand_v1.0 (v2)"


def test_demo_allowlist_blocks_admin_providers_gps_and_writes(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        # Allowed read & compute endpoints
        assert client.get("/health").status_code == 200
        assert client.get("/routes").status_code == 200
        assert client.get("/vehicles").status_code == 200
        assert client.get("/demand").status_code == 200
        r_opt = client.post("/api/optimize?is_peak=true")
        assert r_opt.status_code == 200
        assert "OR-Tools" in " ".join(r_opt.json()["explanations"])

        # Blocked in demo mode (403 DEMO_READ_ONLY)
        for method, path, body in [
            ("GET", "/api/providers", None),
            ("GET", "/api/chalo/status", None),
            ("GET", "/api/gps/vehicles/RTH-101/history", None),
            ("GET", "/api/walking/nearest-node?lat=26.83&lon=80.92", None),
            ("POST", "/ml/predict-demand", {}),
            ("POST", "/api/walking/route", {}),
            ("POST", "/api/road/route", {}),
            ("POST", "/api/optimize/apply?is_peak=true", {}),
            ("POST", "/api/demand/survey", {}),
            ("POST", "/api/chalo/credentials", {}),
            ("POST", "/api/gps/telemetry", {}),
            ("PUT", "/api/admin/providers/chalo/state", {}),
            ("POST", "/api/vehicles/reset", {}),
        ]:
            resp = client.request(method, path, json=body)
            assert resp.status_code == 403, f"Expected 403 for {method} {path}, got {resp.status_code}"
            assert resp.json()["error"] == "DEMO_READ_ONLY"

        # Read-only status endpoints remain allowed
        assert client.get("/api/walking/data-status").status_code == 200
        assert client.get("/api/road/data-status").status_code == 200


def test_demo_simulation_tick_does_not_persist_shared_state(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        before = client.get("/vehicles").json()["vehicles"]
        before_coords = {v["vehicle_id"]: (v["latitude"], v["longitude"], v["last_updated"]) for v in before}

        # Run repeated simulation ticks
        t1 = client.post("/simulation/tick")
        t2 = client.post("/api/simulation/tick")
        assert t1.status_code == 200 and t1.json()["data_source"] == "SIMULATED"
        assert t2.status_code == 200 and t2.json()["data_source"] == "SIMULATED"

        # Shared database vehicle records must remain completely unchanged
        after = client.get("/vehicles").json()["vehicles"]
        after_coords = {v["vehicle_id"]: (v["latitude"], v["longitude"], v["last_updated"]) for v in after}
        assert before_coords == after_coords


def test_demo_optimize_does_not_persist_shared_state(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        before = client.get("/vehicles").json()["vehicles"]

        r1 = client.post("/optimize?is_peak=true")
        r2 = client.post("/api/optimize?is_peak=false")
        assert r1.status_code == 200 and r1.json()["data_source"] == "SIMULATED"
        assert r2.status_code == 200 and r2.json()["data_source"] == "SIMULATED"

        after = client.get("/vehicles").json()["vehicles"]
        assert before == after

    # Production mode still quarantines simulated endpoints with 503
    monkeypatch.setenv("RATHNITI_ENV", "production")
    with TestClient(app) as client:
        assert client.get("/ml/demo-catalog").status_code == 503
        assert client.get("/routes").status_code == 503


def test_cors_allows_configured_origin_and_blocks_wildcard(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "demo")
    with TestClient(app) as client:
        resp = client.get("/health", headers={"Origin": "http://localhost:5173"})
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"

        resp_bad = client.get("/health", headers={"Origin": "https://evil-site.example"})
        assert resp_bad.status_code == 200
        assert "access-control-allow-origin" not in resp_bad.headers


def test_clean_demo_database_startup_without_existing_file(tmp_path: Path):
    """Verify RATHNITI_ENV=demo boots cleanly on a brand-new SQLite file and loads v2 models."""
    db_file = tmp_path / "fresh-demo.db"
    assert not db_file.exists()
    code = (
        "import os; "
        f"os.environ['RATHNITI_ENV']='demo'; "
        f"os.environ['RATHNITI_DB_CONNECTION_URI']='sqlite:///{db_file.as_posix()}'; "
        "from fastapi.testclient import TestClient; "
        "from backend.main import app; "
        "c = TestClient(app); "
        "c.__enter__(); "
        "r = c.get('/routes'); "
        "v = c.get('/vehicles'); "
        "assert r.status_code == 200 and r.json()['total'] == 4; "
        "assert v.status_code == 200 and v.json()['total'] == 5; "
        "c.__exit__(None, None, None)"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert db_file.exists()
