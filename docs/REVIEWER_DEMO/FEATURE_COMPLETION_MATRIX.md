# Rathniti AI — Feature Completion Matrix (Updated for Reviewer Demo v1.0)

| Component / Capability | Status | Evidence / Reality Check |
|---|---|---|
| FastAPI Backend & Isolated `demo` Mode | **WORKING** | `RATHNITI_ENV=demo` serves read/compute demo endpoints and blocks mutating writes with `403 DEMO_READ_ONLY`; `production` remains `503`. |
| React + Vite Frontend Build & Startup | **WORKING** | `tsc -b && vite build` succeeds; `7/7` unit tests pass. |
| Interactive ML Demand Forecast Workflow | **WORKING** | `GET /ml/demo-catalog` + `POST /ml/demo-forecast` + `DemandAnalytics.tsx` allow route/stop/timestamp selection and `15m/30m/60m` v2 RF forecasts (`SIMULATED`). |
| In-App "How Rathniti Works" Page | **WORKING** | `HowItWorks.tsx` explains data ingestion, ML prediction, heuristic allocation, simulation, and provenance. |
| Simulated Fleet & Waypoint Ticker | **PARTIALLY WORKING** | 5 simulated `RTH-*` buses along 4 corridors (`SIMULATED`); SimPy is **NOT IMPLEMENTED**. |
| Fleet Optimisation (`optimizer.py`) | **PARTIALLY WORKING** | Prototype rule-based heuristic comparing Peak/Off-Peak wait times; **OR-Tools** is **NOT IMPLEMENTED**. |
| Custom RAPTOR Routing Engine | **NOT IMPLEMENTED** | No RAPTOR module exists in `backend/`. |
| Lucknow Static Data & Observation Ingestion (Days 8–11) | **WORKING (Offline)** | Reconciled static tables and observation CSV ingestion/review pipeline exist offline under `backend/ml/`. |
| Deployment Configurations | **PARTIALLY WORKING** | `Dockerfile`, `render.yaml`, and `frontend/vercel.json` added; **public external URL not yet deployed** (no hosting credentials/CLIs available locally). |
