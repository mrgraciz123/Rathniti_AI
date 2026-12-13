# Rathniti AI — Master Application Completeness Audit: Executive Summary

**Audit Date:** `2026-12-13`  
**Local Repository:** `D:/SaathiRide/Rathniti_Antigravity_Bootstrap`  
**Branch / HEAD:** `feat/opportunistic-multimodal-routing` @ `97ddf60` (`116` uncommitted working-tree status lines; `0` commits ahead of `origin/main`)  
**Audit Nature:** Strictly read-only, evidence-based technical, product, security, ML, GIS, and release-readiness audit.

---

## 1. 12-Dimension Completeness Scorecard

| # | Dimension | Status | Evidence Summary | Key Blockers / Limitations |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Safar (Passenger App)** | `FUNCTIONAL` | All 6 tabs (`Home`, `Explore`, `Journey Plan`, `Track Bus`, `Meri Sawari`, `Harit Safar`) render & pass `7/7` Playwright E2E specs. | Demo-only `SIMULATED` fleet/routes; `WeatherPanel` hits `403 DEMO_READ_ONLY`; `Meri Sawari` uses `localStorage` only. |
| 2 | **Sanchaalan (Operator App)** | `FUNCTIONAL` | All 8 tabs (`Overview`, `Network Map`, `Simulated Fleet`, `Optimisation`, `Route Analytics`, `Sustainability`, `Data & Sources`, `How It Works`) load cleanly. | `Reset`, `Apply Plan`, `Chalo Sync`, and vehicle edits return `403` in `demo` mode; fuel/OBD telemetry is `UNAVAILABLE`. |
| 3 | **Multimodal Routing (Bus/Metro/Walk)** | `SIMULATED` | Custom Python RAPTOR supports `BUS`, `METRO`, `WALK`, mode filters, bidirectional `gtfs_dev_fixture`, identical-stop short-circuit, & opportunistic recalculation. | Only `4` simulated bus routes + `1` simulated Metro line (`8` stations); in-memory `_JOURNEY_STORE` (`3600s` TTL). |
| 4 | **GIS, Maps & Pedestrian Network** | `PARTIAL` | Leaflet renders OSM tiles, `RTH-101..105` markers, and Bus/Metro/Walk polylines; `backend/walking/` passes `43/43` synthetic XML tests. | **No `.osm.pbf` extract committed** (`walking_graph_imported=false`); walking legs use bounded `<=450m` straight-line connectors. |
| 5 | **Fleet Management & Optimization** | `FUNCTIONAL` | Deterministic capacity-aware `FleetOptimizer` respects maintenance/zero-capacity exclusions & validated RF v2 forecasts (`12/12` tests). | Heuristic allocator (OR-Tools solver not yet integrated); no live vehicle dispatch. |
| 6 | **Machine Learning (RF v2 Demand)** | `SIMULATED` | Three RF v2 models (`15m`, `30m`, `60m`, `21` features) load at startup (`ml_demand_predictor`) and serve `/ml/demo-forecast` & `/ml/predict-demand`. | Trained on **synthetic** Sept 2026 dataset (`provenance="SIMULATED"`); `/api/optimize` does not auto-pull `/ml/predict-demand` without caller input. |
| 7 | **Green Mobility & Sustainability** | `SIMULATED` | `backend/sustainability_service.py` computes leg-level TTW/Scope-2 CO₂e without transfer double-counting; fails closed on missing factors & walking-only avoided trips. | Benchmark emission factors (`68`/`28`/`142 g/pkm`) are configurable estimates, not measured LCTSL/UPMRC telemetry. |
| 8 | **Backend APIs & Persistence** | `FUNCTIONAL` | FastAPI exposes `90` OpenAPI paths (`92` ops) over SQLite (`297` Pytest tests pass). | `66+` paths are legacy/admin/unconsumed by `frontend/src` (`24` called); dual prefixed/unprefixed routes exist. |
| 9 | **Security & Production Isolation** | `COMPLETE` | Fail-closed `verify_admin_key()` (`503`/`401`), production `503` isolation, demo read-only allowlist, XSS escaping, `297/297` tests pass. | In-memory `_JOURNEY_STORE` does not survive restarts; CORS requires manual deployment env var sync. |
| 10 | **Frontend UX & Accessibility** | `FUNCTIONAL` | `oxlint` `0 warnings, 0 errors`; `11/11` unit tests; `tsc -b && vite build` (`1.58s`); `0` overflow across `360..1920px`. | `.leaflet-container` lacks `role`/`aria-label`; no `axe-core`/screen-reader or Lighthouse CLI audit executed. |
| 11 | **Testing & QA Automation** | `COMPLETE` | `297` backend Pytest + `11` frontend Node tests + `7/7` Playwright E2E + `0`-warning `oxlint` + Vite build all pass. | Lighthouse CLI & screen-reader audits remain `NOT TESTED`. |
| 12 | **Deployment & Release Readiness** | `PARTIAL` | `Dockerfile`, `render.yaml`, `backend/requirements-deploy.txt` valid; `origin/main` is deployed on Vercel/Railway. | **Local working tree (`116` status lines) is NOT committed or deployed**; `origin/main` lacks all post-`97ddf60` QA & multimodal features. |

---

## 2. Explicit Answers to the 15 Executive Questions

1. **What is Rathniti today?** A well-engineered, **simulation-first urban mobility decision-support prototype** for Lucknow (`FastAPI + SQLite + React/TypeScript + Leaflet + Python RAPTOR + RF v2`), strictly fail-closed in production and transparently labeled `SIMULATED` / `ESTIMATED` in demo mode.
2. **What can a passenger actually do?** Explore `4` simulated bus corridors + `1` simulated Metro line (`8` stations), plan `BUS` / `METRO` / `WALK` journeys with mode filters and scenario recalculation, inspect route polylines on OSM tiles, view simulated vehicle details/ETAs, save routes locally (`Meri Sawari`), and inspect `SIMULATED SESSION ESTIMATES` in `Harit Safar`.
3. **What can an operator actually do?** Inspect simulated fleet KPIs (`5` buses), step/auto-advance the in-memory simulation ticker, inspect corridor demand and `15m/30m/60m` RF v2 forecast replays, run advisory capacity-aware `FleetOptimizer` allocations, and review corridor-level estimated CO₂e in `Sustainability` and provenance in `Data & Sources`.
4. **Which features genuinely work end-to-end?** RAPTOR multimodal routing & opportunistic recalculation, Safar/Sanchaalan UI workflows, `Harit Safar` & `Sustainability` estimated CO₂e pipelines, ML RF v2 demo catalog/forecast replay, production fail-closed isolation, and admin key auth.
5. **Which features are simulated?** All fleet vehicles (`RTH-101..105`), GTFS dev schedules (`gtfs_dev_fixture`), Lucknow Metro (`METRO-LKO-NS`), ML RF v2 demand dataset/forecasts, demand analytics, and corridor CO₂e/avoided-trip totals.
6. **Which features are only partially implemented?** Walking network (importer/A* code works on XML, but real Lucknow `.osm.pbf` is missing), `FleetOptimizer` (accepts forecasts programmatically, but `/api/optimize` UI does not pass live RF forecasts automatically; OR-Tools not integrated), and `Chalo`/`GPS` adapters (fail-closed `NOT_CONFIGURED` awaiting partner credentials).
7. **Which features are missing?** Authorized live LCTSL/Chalo/UPMRC GPS & ticketing feeds, real `.osm.pbf` Lucknow pedestrian network, durable SQLite journey-session persistence, SafeComm hardware telemetry (Milestones 7–8), and real-time fare/M-Ticket/SOS integrations.
8. **Which features are disconnected from the UI?** Admin provider registry endpoints (`/api/admin/providers/*`), GPS ingestion (`/api/gps/ingest`), demand survey ingestion (`/api/demand/survey`), ETA validation (`/api/eta`), walking/road import (`/api/walking/import`, `/api/road/route`), and raw `/ml/predict-demand`.
9. **Which APIs are unused or incomplete?** Of `90` OpenAPI paths (`92` ops), `frontend/src` calls `24` unique endpoints; legacy `/api/passenger/journey-plan` is superseded by `/api/journeys/recommend`; `/api/weather/lucknow` is blocked (`403`) in demo mode.
10. **Which data sources are unreliable or unavailable?** Live vehicle GPS, onboard fuel/OBD telemetry, UPMRC verified Metro GTFS, and Lucknow pedestrian `.osm.pbf` are `UNAVAILABLE`. Community GTFS (`bus.zip`) under-samples official LCTSL headways (`timetable_discrepancies.csv`).
11. **What prevents a complete reviewer demonstration?** Nothing on **localhost** (ready with documented `SIMULATED` limitations), except the latest local working tree is **not yet committed/deployed** to Vercel/Railway (`origin/main` is stale relative to local).
12. **What prevents production readiness?** Missing authorized LCTSL/UPMRC/Chalo feeds, missing Lucknow `.osm.pbf` graph, non-persistent in-memory `_JOURNEY_STORE`, missing SafeComm/OBD telemetry, un-audited Lighthouse/screen-reader accessibility, and local uncommitted state.
13. **What are the 20 highest-priority remediation items?** See `PRIORITIZED_REMEDIATION_ROADMAP.md`.
14. **What should be built next?** (1) Review and commit/deploy the verified local working tree for reviewer demo, (2) import a bounded Lucknow `.osm.pbf` pedestrian extract (`BUG-005`), (3) suppress/gate `/api/weather/lucknow` calls in demo mode (`P3-001`) and add Leaflet `role="region"`/`aria-label` (`P3-002`).
15. **What should NOT be built yet?** Real fares/payments, M-Tickets, SOS dispatch, unauthorized eCityBus/Chalo scraping, or OR-Tools complexity before verified city constraints/data exist.

---

## 3. Final Recommendation
**RECOMMENDATION: PREPARE REVIEWER DEMONSTRATION (after reviewing & committing local working tree).**  
The local prototype is functionally cohesive, honestly labeled (`SIMULATED` / `ESTIMATED`), fail-closed in production, and backed by `297` passing backend tests, `11/11` frontend unit tests, `0`-warning `oxlint`, clean Vite build, and `7/7` passing Playwright E2E specs. Do **not** begin production-readiness engineering until authorized LCTSL/UPMRC data agreements and a real Lucknow `.osm.pbf` dataset are secured.
