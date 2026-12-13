# Rathniti AI — Security & Reliability Audit

**Status:** `COMPLETE` (Fail-closed auth & production isolation verified; zero critical vulnerabilities).

- **Admin Auth (`backend/security.py`):** `verify_admin_key()` fails closed (`503` when `ADMIN_API_KEY` is unset; `401` on missing/invalid `X-Admin-Key`) using constant-time comparison (`hmac.compare_digest`), without leaking secrets.
- **Production Isolation (`runtime_config.py`, `main.py`, `network_loader.py`):**
  - Default `RATHNITI_ENV` is `"production"`. Operational endpoints return `503 UNAVAILABLE` when no authorized provider is connected.
  - `load_transit_network()` and `compute_network_sustainability_overview()` load zero simulated data in production.
- **Demo Read-Only Middleware (`main.py:160-230`):** Enforces explicit GET/POST allowlists and returns `403 DEMO_READ_ONLY` for mutations (`/api/optimize/apply`, `/api/vehicles/reset`, `/api/chalo/credentials`, `PUT /api/vehicles/*`, `/ml/predict-demand`).
- **Input Validation, SQLi & XSS:** Pydantic validates coordinates/speeds/request bodies (`422`); SQLAlchemy ORM prevents SQLi; `escapeMapText` escapes provider labels before Leaflet HTML injection (`mapVehicleEligibility.test.mjs`).
- **Concurrency:** `_JOURNEY_STORE` uses `threading.RLock` + `copy.deepcopy` + `3600s` TTL (`test_bug002_journey_store_concurrency_snapshot_isolation_and_ttl`).
- **Secrets:** Zero credentials committed in source control.
