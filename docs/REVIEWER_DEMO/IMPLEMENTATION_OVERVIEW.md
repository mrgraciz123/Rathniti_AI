# Rathniti AI — Implementation Overview (Reviewer Demo v1.0)

## 1. Architecture Summary
Rathniti AI is a local-first, provenance-aware urban transit intelligence prototype for Lucknow (`SIMULATED` operational demo + offline `OFFICIAL_STATIC` / `UNVERIFIED` / `MANUAL_VERIFIED` data pipelines):
- **Frontend (`frontend/`)**: React 19 + TypeScript + Vite + Leaflet (`UrbanMap`, `MapPanel`) + Recharts (`DemandAnalytics`, `OptimizationPanel`), plus an in-app **How Rathniti Works** guide (`HowItWorks.tsx`).
- **Backend (`backend/`)**: FastAPI + SQLite (`database.py`, `fleet_service.py`, `demand_service.py`, `simulation_service.py`, `optimizer.py`) with strict environment isolation (`RATHNITI_ENV=production|demo|development|testing`).
- **ML Inference (`backend/ml/models/`)**: Three Random Forest v2 models (`demand_rf_{15m,30m,60m}_v2.joblib`, `rf_demand_v1.0 (v2)`) loaded once at startup, predicting single 15-minute interval passenger arrivals at `t+15m`, `t+30m`, and `t+60m`.

## 2. Provenance & Safety Controls
- **Data Provenance**: All demo corridors, vehicles (`RTH-101`..`RTH-105`), and ML forecasts are explicitly tagged `SIMULATED`.
- **Server-Side Feature Lookup**: `GET /ml/demo-catalog` and `POST /ml/demo-forecast` resolve the 21 engineered features server-side from the historical simulated split (`2026-09-24` to `2026-09-30`) without exposing local CSV paths or requiring manual 21-feature input.
- **Read-Only Demo Mode (`RATHNITI_ENV=demo`)**: Blocks mutating writes (`HTTP 403 DEMO_READ_ONLY`) while leaving `RATHNITI_ENV=production` fail-closed (`HTTP 503`).
- **Optimizer Honesty**: `backend/optimizer.py` is a **prototype rule-based heuristic** (`TARGET_ASSIGNMENTS` + headway math); **OR-Tools is not yet integrated**.
