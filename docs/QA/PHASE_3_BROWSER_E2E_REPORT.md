# Rathniti AI — Phase 3 Browser & End-to-End QA Report

**Date:** `2026-12-11`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`)  
**Environment:** Local FastAPI (`http://127.0.0.1:8000`, `RATHNITI_ENV=demo`, SQLite) + Vite (`http://127.0.0.1:5173`)  
**Browser Engine:** Playwright `1.66.0` / Chromium `160.0.8195.19` (`chromium-1259`)

---

## 1. Executive Summary
- **Playwright E2E Suite (`frontend/e2e/phase3_qa.spec.ts`):** `4 passed` (`24.2s`, `0 failed`).
- **Safar (Passenger App):** Initial load, all 6 sidebar tabs (`Home`, `Explore`, `Journey Plan`, `Track Bus`, `Meri Sawari`, `Harit Safar`), reload stability, identical-stop detection (`BUG-001` fix), normalized whitespace stop matching, empty-input button disable, invalid-stop `UNAVAILABLE` state, multimodal `BUS + METRO` routing, bidirectional return journey (`Ekana Stadium -> CCS Airport Metro`, `BUG-004` fix), and `service_disruption` scenario recalculation all **PASS**.
- **Leaflet Map:** OSM tiles loaded cleanly; zoom controls functional; distinct `BUS` (green) and `METRO` (saffron/orange) polylines and transfer markers verified in `map-multimodal.png`; explicit approximate-walking disclaimer banner rendered (`walking_graph_imported=false`, `BUG-005` real OSM PBF import remains `BLOCKED`).
- **Sanchaalan (Operator Dashboard):** Overview KPIs (`5` simulated units, `4` corridors, `3/5` in transit, `4` alerts), `Simulated Fleet` (`RTH-101`..`RTH-105`), `Optimisation` (advisory-only, `Reset (Demo Read-Only)` disabled), `Route Analytics` (RF v2 `15m/30m/60m` forecast replay), `Sustainability`, `Data & Sources`, and `How It Works` all **PASS** with explicit `SIMULATED` / `LIVE FEED: UNAVAILABLE` provenance.
- **Responsive (`360px` to `1920px`):** `0` horizontal overflow across all 7 tested viewports (`scrollWidth === innerWidth`).

---

## 2. Defects Observed

| Bug ID | Screen / Module | Severity | Reproduction & Evidence | Status |
| :--- | :--- | :--- | :--- | :--- |
| **P3-001** | `WeatherPanel.tsx` / Demo Allowlist | Low | In `demo` mode, `GET /api/weather/lucknow` returns `403 DEMO_READ_ONLY` on mount (`13` occurrences in `telemetry.json`), logging `Failed to load resource: 403` in browser console. UI degrades gracefully to `Offline`. | Open (Demo allowlist) |
| **P3-002** | `MapPanel.tsx` | Low | `.leaflet-container` has `role=null` and `aria-label=null` (`telemetry.json`), reducing screen-reader landmark clarity. | Open |
| **BUG-005** | Walking Network (`backend/walking/`) | Medium | No `.osm.pbf` dataset committed locally; map displays approximate straight-line walking connectors with explicit disclaimer. | `BLOCKED` (Missing OSM PBF) |

---

## 3. Console & Network Summary (`docs/QA/artifacts/telemetry.json`)
- **Unhandled Page Errors:** `0`
- **Unexpected HTTP `4xx/5xx`:** `0`
- **Expected HTTP `403`:** `13` (`GET http://127.0.0.1:8000/api/weather/lucknow` in `demo` read-only mode)
- **Aborted Requests on Navigation:** `25` (`net::ERR_ABORTED` on `/api/weather/lucknow` during rapid viewport reloads)
