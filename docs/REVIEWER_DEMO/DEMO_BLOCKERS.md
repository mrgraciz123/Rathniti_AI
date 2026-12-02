# Rathniti AI — Reviewer Demo Blockers

## P0 Blockers (Must Resolve for Running & Public Demo)
1. **No Deployment Configuration (`Dockerfile` / `render.yaml` / `vercel.json`)**: There is no hosting or container config to publish a public demo link.
2. **`RATHNITI_ENV` Defaults to `production`**: When unset, `backend/runtime_config.py` blocks all simulated endpoints (`/routes`, `/vehicles`, `/demand`, `/optimize`, `/ml/predict-demand`) with HTTP `503`. A demo deployment must explicitly configure demo/development mode (or an explicit `SIMULATED` demo flag) while preserving provenance badges.
3. **Broken Pytest Collection (`backend/tests/test_walking_m3.py:56`)**: Pre-existing `IndentationError` blocks running `pytest backend/tests/` without `--ignore`.

## P1 Blockers (Target Reviewer Journey Gaps)
4. **No Feature-Builder / UI Integration for `POST /ml/predict-demand`**: The frontend never calls `/ml/predict-demand`, and `/ml/predict-demand` currently requires callers to supply all 21 engineered features manually.
5. **Map Shows Only 4 Simulated Corridors**: `demand_service.py` serves only the 4 SQLite dev corridors instead of the reconciled Lucknow static network (Day 8–9) or a curated subset with clear `OFFICIAL_STATIC` / `SIMULATED` labels.
6. **Optimizer Uses Hardcoded `TARGET_ASSIGNMENTS`**: `backend/optimizer.py` does not dynamically solve vehicle allocation from demand/constraints (no OR-Tools solver yet) and does not consume ML predicted demand.

## P2 Blockers (Scenario Comparison & Docs)
7. **Limited Scenario Support**: `POST /optimize` only toggles `is_peak=true|false`; no vehicle-breakdown or demand-surge scenario selector exists.
8. **Bundle Size Warning**: Vite outputs a `912 kB` single JS chunk (non-blocking, but worth code-splitting later).
