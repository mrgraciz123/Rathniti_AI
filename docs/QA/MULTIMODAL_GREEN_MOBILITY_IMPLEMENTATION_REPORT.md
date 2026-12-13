# Rathniti AI — Multimodal & Green Mobility Implementation Report

**Date:** `2026-12-12`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`)

---

## 1. Feature Completion Status

| Capability | Status | Data Provenance | Implementation Details |
| :--- | :---: | :---: | :--- |
| **Lucknow Metro Network Exposure** | Implemented & Verified | `SIMULATED` | `GET /api/network/multimodal` exposes `METRO-LKO-NS` (8 stations) alongside Bus corridors; `Explore.tsx` & `JourneyPlanner.tsx` datalist now display Metro stations & lines. |
| **Multimodal Route Planner (`BUS` / `METRO` / `WALK`)** | Implemented & Verified | `SIMULATED` | Mode filter chips (`All Multimodal`, `Bus Only`, `Metro Only`, `Bus + Metro`) wired to `allowed_modes` in `POST /api/journeys/recommend` & `/recalculate`. |
| **OSM Walking Network Integration** | Fixed (`BUG-005` real asset still `BLOCKED`) | `SIMULATED` fallback / `OSM_DERIVED` when imported | Fixed `network_loader.py:194` (`active_walk_graph.route(...)` & `total_distance_m`). Falls back to bounded `<= 450m` straight-line connectors with explicit UI disclaimer until a Lucknow `.osm.pbf` is imported. |
| **Per-Journey CO₂e & Traffic Impact** | Implemented & Verified | `ESTIMATED` / `SIMULATED` | `backend/sustainability_service.py` computes `public_transport_co2_kg`, `baseline_private_co2_kg`, `co2_saved_kg`, `estimated_private_trips_avoided`, `estimated_vkt_avoided_km`, and `green_mobility_score` without transfer double-counting; fails closed (`UNAVAILABLE`) if factors are missing. |
| **Harit Safar Passenger Dashboard** | Implemented & Verified | `ESTIMATED` / `SIMULATED` | `HaritSafar.tsx` displays cumulative CO₂e saved, transit & walking km, avoided car trips, and an interactive Corridor Impact Explorer backed by `POST /api/journeys/recommend`. |
| **Sanchaalan Sustainability Dashboard** | Implemented & Verified | `ESTIMATED` / `SIMULATED` | `Sustainability.tsx` connects to `GET /api/sustainability/overview`, showing mode split (`BUS_PCT`/`METRO_PCT`), route-level CO₂e comparisons, avoided VKT/trips, and documented assumptions. |

---

## 2. Files Changed / Added
- **Backend:**
  - `backend/sustainability_service.py` (new)
  - `backend/routing/network_loader.py` (fixed `WalkingGraph.route()` call)
  - `backend/routing/models.py` (`sustainability` field on `JourneyCandidate`)
  - `backend/routing/opportunistic.py` (attaches `compute_journey_sustainability` to `ALREADY_AT_DESTINATION` and ranked candidates)
  - `backend/main.py` (`GET /api/network/multimodal`, `GET /api/sustainability/overview`, added to demo allowlist)
  - `backend/tests/test_multimodal_green_mobility.py` (new regression tests)
- **Frontend:**
  - `frontend/src/types.ts`
  - `frontend/src/components/passenger/JourneyPlanner.tsx`
  - `frontend/src/components/passenger/Explore.tsx`
  - `frontend/src/components/passenger/HaritSafar.tsx`
  - `frontend/src/components/operator/Sustainability.tsx`
  - `frontend/src/App.tsx`
- **Documentation:**
  - `docs/QA/MULTIMODAL_GREEN_MOBILITY_GAP_REPORT.md`
  - `docs/QA/EMISSIONS_METHODOLOGY.md`
  - `docs/QA/MULTIMODAL_GREEN_MOBILITY_IMPLEMENTATION_REPORT.md`

---

## 3. Regression Verification Results
- **Backend (`pytest backend/tests/ -q`):** `297 passed, 1 warning in 70.00s`
- **Frontend Lint (`npm --prefix frontend exec oxlint`):** `Found 0 warnings and 0 errors.` (`33` files)
- **Frontend Unit Tests (`npm --prefix frontend test`):** `11/11` passed (`0` failed, `0` skipped)
- **Frontend Production Build (`npm --prefix frontend run build`):** `tsc -b && vite build` succeeded in `2.78s`

---

## 4. Remaining Limitations / Data Blockers
- Real Lucknow `.osm.pbf` pedestrian dataset is not committed locally (`walking_graph_imported=False`).
- Live LCTSL / Chalo / UPMRC GPS feeds and onboard fuel/OBD telemetry remain `UNAVAILABLE` (production mode stays strictly fail-closed).
