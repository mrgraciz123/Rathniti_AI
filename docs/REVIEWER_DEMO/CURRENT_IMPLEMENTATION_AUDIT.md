# Rathniti AI — Reviewer Demo v1.0: Current Implementation Audit

**Audit Date:** 2026-12-02  
**Scope:** Read-only verification of existing frontend, backend, ML, optimization, simulation, and deployment readiness.

---

## 1. Build, Test & Startup Verification

### Frontend (`frontend/`)
- **Build (`npm --prefix frontend run build`)**: **PASS** (`tsc -b && vite build`, 2,540 modules, built in `1.93s`).
  - Note: Vite emits a chunk-size warning (`dist/assets/index-bbSnmTh0.js`, `912.16 kB` > 500 kB).
- **Unit Tests (`npm --prefix frontend test`)**: **PASS** (`7 passed, 0 failed` in `128.95ms`).
- **Dev Server (`npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173`)**: Starts cleanly; API base defaults to `http://127.0.0.1:8000` (`frontend/src/apiConfig.ts`).

### Backend (`backend/`)
- **Full Pytest (`pytest backend/tests/ -v --tb=short`)**: **COLLECTION ERROR** on `backend/tests/test_walking_m3.py` line 56 (`IndentationError: unexpected indent` on `from backend.walking.graph import WalkingGraph, WalkingGraphRegistry`).
- **Pytest excluding broken file (`pytest backend/tests/ --ignore=backend/tests/test_walking_m3.py -q`)**: **PASS** (`209 passed, 1 warning in 28.26s`).
- **Server Startup (`uvicorn backend.main:app --host 127.0.0.1 --port 8000`)**: Starts cleanly and loads all 3 v2 Random Forest models (`demand_rf_{15m,30m,60m}_v2.joblib`) during `lifespan`.
- **Critical Environment Variable**: `RATHNITI_ENV` in `backend/runtime_config.py` defaults to `"production"` when unset. In `"production"` mode, `prevent_unverified_production_responses` middleware quarantines simulated operational and ML endpoints with **HTTP 503**. `RATHNITI_ENV=development` is required for local demo operation.

---

## 2. Live API Verification (`RATHNITI_ENV=development`)

| Endpoint | Status | Observed Output Summary |
|---|---|---|
| `GET /health` | `200` | `{"status":"healthy","mode":"development","provider_connected":false,"persistence":"SQLite"}` |
| `GET /routes` | `200` | Returns `4` `SIMULATED` corridors (`ROUTE-LKO-101`, `204`, `308`, `LCTSL-101`) |
| `GET /demand?is_peak=true` | `200` | Returns `total_hourly_demand: 516`, `data_source: "SIMULATED"` |
| `GET /vehicles` | `200` | Returns `5` `SIMULATED` vehicles (`RTH-101`..`RTH-105`) |
| `POST /optimize?is_peak=true` | `200` | Returns `before: 20.4m`, `after: 19.2m`, `improvement_pct: 6.1` |
| `POST /simulation/tick` | `200` | Advances `5` `SIMULATED` buses along route waypoints |
| `GET /api/walking/data-status` | `200` | Returns `Synthetic Test Graph` (`OSM_DERIVED`) |
| `POST /ml/predict-demand` | `200` | Returns `prediction_15m: 14.046`, `30m: 16.947`, `60m: 17.3111`, `source_provenance: "SIMULATED"` |

---

## 3. Architecture & Integration Findings

1. **Map & Transport Records**: `UrbanMap.tsx` / `MapPanel.tsx` displays the **4 simulated dev corridors** (22 stops, 5 `RTH-*` buses) from SQLite (`demand_service.py`), **not** the 22 official LCTSL / 32 community GTFS Lucknow routes ingested in Day 8–9.
2. **ML UI & Feature Pipeline**: `POST /ml/predict-demand` works in the backend, but **zero frontend components call it**, and **no feature-builder pipeline** connects raw/UI selections to the 21-feature schema.
3. **Optimization & Simulation**:
   - `backend/optimizer.py` uses hardcoded `TARGET_ASSIGNMENTS` and deterministic headway formulas — **OR-Tools is not used**.
   - `backend/simulation_service.py` uses a cyclic waypoint ticker — **SimPy is not used**.
   - **Custom RAPTOR routing**: Not present in `backend/` (only referenced in a comment in `backend/walking/graph.py`).
4. **Deployment Configs**: Only `.env.example` exists; no `Dockerfile`, `render.yaml`, `vercel.json`, `fly.toml`, or `Procfile` is present.
5. **Existing UI Screenshots**: Verified UI captures from prior QA exist in `docs/screenshots/` (`01_safar_home.png` through `13_sanchaalan_sources.png`). Live Chrome DevTools connection was unavailable during this audit (`DevToolsActivePort` missing).
