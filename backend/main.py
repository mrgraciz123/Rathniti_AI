"""
Rathniti AI — Fleet Operations Backend API
Milestone 1: Project Skeleton & Health Verification
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.models import FleetResponse
from backend.fleet_service import fleet_service

# Initialize FastAPI application with beginner-friendly documentation metadata
app = FastAPI(
    title="Rathniti AI — Fleet Operations API",
    description="Local simulation-first fleet management and advisory platform",
    version="0.2.0",
)

# Configure Cross-Origin Resource Sharing (CORS)
# This allows our local React/Vite development server (running on port 5173)
# to communicate with this FastAPI server (running on port 8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict:
    """
    Health check endpoint.
    Reports API readiness and explicitly labels data mode as SIMULATED.
    """
    return {
        "status": "healthy",
        "service": "rathniti-ai-api",
        "mode": "SIMULATED",
        "version": "0.2.0",
    }


@app.get("/vehicles", response_model=FleetResponse)
def get_vehicles() -> FleetResponse:
    """
    Fleet list endpoint.
    Returns 5 simulated vehicles with explicit data_source labels.
    """
    return fleet_service.list_vehicles()

