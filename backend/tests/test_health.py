"""
Automated unit test for Rathniti AI health endpoint.
Uses FastAPI TestClient to verify the endpoint returns HTTP 200 and correct payload.
"""

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_check_reports_isolated_testing_mode():
    """Verify that tests are not run against the production runtime mode."""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "rathniti-ai-api"
    assert data["mode"] == "testing"
    assert data["data_availability"] == "UNKNOWN"
    assert "version" in data
