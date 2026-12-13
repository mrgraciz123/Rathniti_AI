# Rathniti AI — Backend, API & Database Audit

**Status:** `FUNCTIONAL` (`90` OpenAPI paths / `92` HTTP operations; SQLite isolated across environments; `297` Pytest tests pass).

- **API Inventory (`docs/QA/artifacts/openapi_audit.json`):**
  - Total OpenAPI paths: `90` (`92` operations across `GET`, `POST`, `PUT`).
  - Frontend-consumed endpoints (`frontend/src`): `24` unique paths (`/api/health`, `/api/vehicles`, `/api/routes`, `/api/network/multimodal`, `/api/demand`, `/api/optimize`, `/api/optimize/apply`, `/api/simulation/tick`, `/api/journeys/recommend`, `/api/journeys/recalculate`, `/api/sustainability/overview`, `/api/passenger/nearby`, `/api/passenger/alerts`, `/api/passenger/bus/{id}`, `/api/chalo/*`, `/api/weather/lucknow`, `/api/walking/data-status`, `/api/road/data-status`, `/ml/demo-catalog`, `/ml/demo-forecast`).
  - **Unused / Duplicated Paths:** Dual unprefixed (`/vehicles`, `/routes`, etc.) + `/api/...` routes inflate path count; legacy `/api/passenger/journey-plan` is superseded by `/api/journeys/recommend`; `/api/admin/*`, `/api/gps/ingest`, `/api/demand/survey`, `/api/eta`, `/api/walking/import`, `/api/road/route`, and `/ml/predict-demand` have no frontend UI caller.
- **Persistence & SQLite Isolation (`backend/database.py`):**
  - Uses `RATHNITI_DB_CONNECTION_URI` (avoids PostgreSQL false positives) with separate SQLite files for dev/demo vs `sqlite://` in-memory for Pytest (`conftest.py`).
  - `_JOURNEY_STORE` in `opportunistic.py` is thread-safe (`RLock`) with `3600s` TTL, but remains **in-memory only** (does not persist across process restarts).
