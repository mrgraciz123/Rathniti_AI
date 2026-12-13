# Rathniti AI — Security & Resilience QA Report

**Date:** `2026-12-11`  
**Target:** Local FastAPI (`127.0.0.1:8000`, `RATHNITI_ENV=demo`) + Pytest security/isolation suites

---

## 1. Security & Resilience Test Matrix

| Check | Method / Input | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| **SQL Injection Resistance** | `POST /api/journeys/recommend` (`origin: "' OR 1=1 --"`) | Safely handled via ORM/in-memory lookup; returned `200 UNAVAILABLE` with zero SQL errors | `PASS` |
| **XSS / Script String Handling** | `POST /api/journeys/recommend` (`origin: "<script>alert(1)</script>"`) | Safely rejected as unknown stop (`200 UNAVAILABLE`); Leaflet tooltips use `escapeMapText` | `PASS` |
| **Demo Read-Only Enforcement** | `POST /api/optimize/apply`, `POST /api/vehicles/reset`, `POST /api/chalo/credentials`, `PUT /api/vehicles/RTH-101`, `GET /api/weather/lucknow` | All returned `403 DEMO_READ_ONLY` | `PASS` |
| **Admin Auth Fail-Closed** | `verify_admin_key()` (`test_security_audit.py`) | `503` when `ADMIN_API_KEY` unset; `401` on missing/invalid `X-Admin-Key` | `PASS` |
| **Production Isolation** | `RATHNITI_ENV=production` (`test_production_data_isolation.py`, `test_multimodal_opportunistic_routing.py`) | Operational endpoints return `503 UNAVAILABLE`; `load_transit_network()` loads `0` stops/routes | `PASS` |
| **Stack-Trace Leakage** | Invalid JSON types (`422`), `403`, `404` | Structured JSON errors only; no Python tracebacks leaked | `PASS` |
| **Concurrent Recalculate** | ThreadPool `recalculate()` + snapshot mutation + TTL (`BUG-002` fixed) | `_JOURNEY_STORE_LOCK` (`threading.RLock`), `copy.deepcopy` snapshot isolation, and TTL expiry verified (`test_bug002_journey_store_concurrency_snapshot_isolation_and_ttl`) | `PASS` |

---

## 2. Summary
- **No Critical security vulnerabilities** found in local demo or production fail-closed gates.
- Existing `test_security_audit.py`, `test_production_data_isolation.py`, and `test_data_integrity_regressions.py` all pass within the `292`-test Pytest suite (`292 passed, 1 warning`).
