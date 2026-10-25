"""
Automated unit test for Rathniti AI health endpoint.
Uses FastAPI TestClient to verify the endpoint returns HTTP 200 and correct payload.
"""

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_check_returns_200_and_simulated_mode():
    """Verify that /health responds with 200, status healthy, and mode SIMULATED."""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "rathniti-ai-api"
    assert data["mode"] == "SIMULATED"
    assert "version" in data
