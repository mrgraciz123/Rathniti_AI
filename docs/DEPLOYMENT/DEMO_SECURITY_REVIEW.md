# Rathniti AI — Demo Runtime Security Review

## 1. Runtime Mode Separation (`backend/runtime_config.py`)
- Valid modes: `development`, `testing`, `demo`, `production`.
- Default when `RATHNITI_ENV` is unset: **`production`** (fail-closed quarantine returning HTTP `503`).

## 2. Dedicated Demo Database (`backend/database.py`)
- `demo` mode maps to `sqlite:///backend/rathniti-demo.db` (isolated from `rathniti.db` and `rathniti-production.db`).
- On a clean startup with no pre-existing DB file, `init_db()` creates tables and seeds only clearly labelled `SIMULATED` demo records (plus `LCTSL-101` static corridor spec).

## 3. Explicit Public Demo Allowlist (`backend/main.py`)
When `RATHNITI_ENV=demo`, every non-`OPTIONS` request is checked against an explicit allowlist:
- **Allowed `GET`/`HEAD`**: `/health`, `/api/health`, `/docs`, `/redoc`, `/openapi.json`, `/routes`, `/api/routes`, `/routes/101/timetable`, `/api/routes/101/timetable`, `/demand`, `/api/demand`, `/vehicles`, `/api/vehicles`, `/vehicles/{id}`, `/api/vehicles/{id}`, `/ml/demo-catalog`, `/passenger/*`, `/api/passenger/*`, `/api/walking/data-status`, `/api/road/data-status`, `/api/provenance/audit`.
- **Allowed `POST` (stateless compute/demo replay only)**: `/ml/demo-forecast`, `/optimize`, `/api/optimize`, `/simulation/tick`, `/api/simulation/tick` (stateless in `demo` mode — does not commit to SQLite).
- **Explicitly Blocked (`HTTP 403 DEMO_READ_ONLY`)**:
  - Raw ML feature endpoint & routing writes: `/ml/predict-demand`, `/api/walking/nearest-node`, `/api/walking/route`, `/api/road/nearest-node`, `/api/road/route`
  - Provider administration & credentials: `/api/admin/*`, `/api/providers*`, `/chalo/*`, `/api/chalo/*`
  - GPS & ETA ingestion/writes: `/gps/*`, `/api/gps/*`, `/eta/*`, `/api/eta/*`
  - Survey & DB-mutating writes: `/api/demand/survey`, `/api/optimize/apply`, `/api/vehicles/reset`, `POST/PUT /vehicles*`, `POST /routes/import`, `POST /api/walking/import`
  - Passenger observation ingestion & review: not mounted on FastAPI (CLI-only offline pipeline).

## 4. CORS Hardening
- Wildcard `*` is stripped from `CORS_ORIGINS` because `allow_credentials=True` is enabled.
