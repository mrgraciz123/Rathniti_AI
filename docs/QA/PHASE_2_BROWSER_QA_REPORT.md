# Rathniti AI — Phase 2 Browser & E2E QA Report

**Date:** `2026-12-11`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`, `103` working-tree status lines)  
**Environment:** Local FastAPI (`127.0.0.1:8000`, `RATHNITI_ENV=demo`) + Vite dev server (`127.0.0.1:5173`)

---

## 1. Browser Automation Availability
- **Playwright:** `NOT AVAILABLE` (`ModuleNotFoundError: No module named 'playwright'` in Python; `npx --no-install playwright` unavailable).
- **Chrome DevTools MCP (`browser` subagent):** `BLOCKED` (`ENOENT: no such file or directory, open 'C:\Users\Abhay Shanker Tiwari\AppData\Local\Google\Chrome\User Data\DevToolsActivePort'`).
- **Outcome:** Interactive DOM clicking, browser back/forward navigation, live Leaflet canvas visual inspection, and live computed-style viewport checks could not be executed in a live browser (`BLOCKED`). Backend/API E2E flows, React/TypeScript build, and Node unit tests (`11/11`) were executed directly.

---

## 2. E2E & Functional Coverage Summary

| Phase | Scope | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Environment, servers (`8000`, `5173`), `/api/health` (`200 OK`) | `PASS` | `uvicorn` (`mode: demo`) + Vite `ready in 821 ms` |
| **Phase 2** | Interactive browser click-through (Safar & Sanchaalan) | `BLOCKED` | Chrome `DevToolsActivePort` missing; Playwright not installed |
| **Phase 3** | Safar journey planning (`BUG-001`, `BUG-004` remediated) | `PASS (Pytest)` | `test_raptor_and_recalculation_regressions.py` (`6/6` pass): identical origin/dest returns `ALREADY_AT_DESTINATION` (`0.0m`, `tx=0`); bidirectional `Ekana Stadium <-> CCS Airport Metro` routable via `direction_id=1` |
| **Phase 4** | Map geometry helper & Leaflet leg rendering logic | `PASS (Unit)` / `BLOCKED (DOM)` | `11/11` Node tests pass (`journeyMapGeometry.test.mjs`, `mapVehicleEligibility.test.mjs`); live tile rendering `BLOCKED` |
| **Phase 5** | Sanchaalan APIs & Optimizer (`BUG-006` remediated) | `PASS` | `12/12` `test_optimizer.py` pass with validated `DemandForecastInput` & deterministic fallback; `292/292` backend Pytest pass; `oxlint` `0 warnings, 0 errors`; `tsc -b && vite build` passed |
| **Phase 6** | API OpenAPI (`86` paths), validation (`422`), demo `403`s | `PASS` | See `API_TEST_RESULTS.md` |
| **Phase 7** | Security, isolation, injection, concurrency | `PASS` | See `SECURITY_QA_REPORT.md` |
| **Phase 8** | Responsive & accessibility live browser checks (`360..1920px`) | `BLOCKED (Live)` / `PASS (Static CSS)` | See `RESPONSIVE_QA_REPORT.md` |
