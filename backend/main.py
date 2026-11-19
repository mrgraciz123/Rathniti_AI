"""
Rathniti AI — Fleet Operations & Mobility Intelligence Backend API
Unified endpoints for Fleet Management, Chalo Integration Adapter, Demand Intelligence, and Optimization.
"""

from typing import Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.models import (
    FleetResponse,
    Vehicle,
    VehicleCreateUpdate,
    RouteListResponse,
    DemandResponse,
    OptimizationResult,
    ChaloStatus,
)
from backend.fleet_service import fleet_service
from backend.demand_service import demand_service
from backend.optimizer import optimizer
from backend.chalo_adapter import chalo_adapter
from backend.simulation_service import simulation_service

# Initialize FastAPI application
app = FastAPI(
    title="Rathniti AI — Urban Mobility Intelligence API",
    description="Local simulation-first fleet management, Chalo adapter, and optimization platform for Lucknow",
    version="1.0.0",
)

# CORS configuration for Vite dev server and local clients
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
    Reports API readiness, database persistence, and simulated data mode.
    """
    return {
        "status": "healthy",
        "service": "rathniti-ai-api",
        "mode": "SIMULATED",
        "version": "1.0.0",
        "persistence": "SQLite",
    }


# ================= FLEET MANAGEMENT =================

@app.get("/vehicles", response_model=FleetResponse)
def get_vehicles() -> FleetResponse:
    """
    Returns all 5 simulated vehicles with persistent status.
    """
    return fleet_service.list_vehicles()


@app.get("/vehicles/{vehicle_id}", response_model=Vehicle)
def get_vehicle(vehicle_id: str) -> Vehicle:
    """Retrieves a single vehicle by ID."""
    v = fleet_service.get_vehicle(vehicle_id)
    if not v:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    return v


@app.put("/vehicles/{vehicle_id}", response_model=Vehicle)
def update_vehicle(vehicle_id: str, updates: VehicleCreateUpdate) -> Vehicle:
    """Updates vehicle route assignment, operational status, coordinates, or capacity."""
    updated = fleet_service.update_vehicle(vehicle_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    return updated


@app.post("/vehicles/reset", response_model=FleetResponse)
def reset_vehicles() -> FleetResponse:
    """Resets fleet to initial Lucknow baseline configuration."""
    return fleet_service.reset_fleet()


# ================= ROUTES & DEMAND =================

@app.get("/routes", response_model=RouteListResponse)
def get_routes() -> RouteListResponse:
    """Returns Lucknow transit corridors with sequential stops."""
    return demand_service.list_routes()


@app.get("/demand", response_model=DemandResponse)
def get_demand(is_peak: bool = Query(default=True, description="Toggle peak vs off-peak passenger volume")) -> DemandResponse:
    """Returns simulated passenger demand by corridor."""
    return demand_service.get_demand(is_peak=is_peak)


# ================= FLEET OPTIMIZATION =================

@app.post("/optimize", response_model=OptimizationResult)
def run_optimization(is_peak: bool = Query(default=True)) -> OptimizationResult:
    """
    Runs transparent demand-weighted fleet optimization.
    Calculates headway improvements, unallocated demand reduction, and emissions savings.
    """
    return optimizer.optimize(is_peak=is_peak)


@app.post("/optimize/apply")
def apply_optimization_plan(is_peak: bool = Query(default=True)) -> dict:
    """
    Applies recommended vehicle assignments to the active fleet database.
    """
    plan = optimizer.optimize(is_peak=is_peak)
    optimizer.apply_plan(plan)
    return {
        "status": "success",
        "message": "Optimization plan applied successfully to active fleet.",
        "plan": plan,
    }


# ================= CHALO INTEGRATION ADAPTER =================

@app.get("/chalo/status", response_model=ChaloStatus)
def get_chalo_status() -> ChaloStatus:
    """
    Reports Chalo connector operational mode, auth status, and last sync.
    """
    return chalo_adapter.get_status()


@app.post("/chalo/provider")
def set_chalo_provider(provider: Literal["MOCK", "OFFICIAL_API"]) -> ChaloStatus:
    """
    Switches active Chalo connector provider between MOCK and OFFICIAL_API placeholder.
    """
    chalo_adapter.set_provider(provider)
    return chalo_adapter.get_status()


@app.post("/chalo/sync", response_model=FleetResponse)
def sync_chalo_feed() -> FleetResponse:
    """
    Syncs telemetry from Chalo adapter into the active vehicle fleet.
    """
    try:
        vehicles = chalo_adapter.sync_vehicles()
        for v in vehicles:
            fleet_service.update_telemetry(
                vehicle_id=v.vehicle_id,
                lat=v.latitude,
                lon=v.longitude,
                speed=v.speed_kmph,
                status=v.status,
            )
        return fleet_service.list_vehicles()
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


# ================= SIMULATION TICK =================

@app.post("/simulation/tick", response_model=FleetResponse)
def step_simulation() -> FleetResponse:
    """
    Advances simulated bus positions along route waypoints.
    """
    return simulation_service.tick()
