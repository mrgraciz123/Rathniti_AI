# Rathniti AI — Master Bug & Gap Register

| ID | Category | Severity | Current Status | Summary & Evidence |
| :--- | :--- | :---: | :---: | :--- |
| **BUG-005** | GIS / Walking | Medium | `BLOCKED` | No Lucknow `.osm.pbf` pedestrian dataset committed locally (`walking_graph_imported=false`); transfers use `<=450m` straight-line connectors. |
| **GAP-001** | Release / Git | High | `OPEN` | `116` uncommitted working-tree lines on `feat/opportunistic-multimodal-routing` are not yet committed/pushed to `origin/main` or deployed. |
| **GAP-002** | Transit Data | High | `BLOCKED` | Live LCTSL, Chalo, and UPMRC Metro GPS/GTFS feeds are `UNAVAILABLE` (`provider_connected=false`); demo uses `4` bus routes + `1` simulated Metro line. |
| **GAP-003** | Telemetry / OBD | Medium | `BLOCKED` | No onboard SafeComm/OBD fuel or idle telemetry connected (`Sustainability.tsx`: `"Unavailable"`). |
| **BUG-002** | Persistence | Medium | `PARTIAL` | `_JOURNEY_STORE` is thread-safe (`RLock`) with `3600s` TTL, but remains in-memory and resets on backend restart. |
| **GAP-004** | Optimization | Low | `OPEN` | `/api/optimize` UI calls `FleetOptimizer` without automatically supplying RF v2 forecast predictions (`demand_forecast_used=false` by default in UI); OR-Tools MILP deferred. |
| **GAP-005** | API Hygiene | Low | `OPEN` | `90` OpenAPI paths (`92` ops) vs `24` frontend calls; legacy `/api/passenger/journey-plan` and unprefixed duplicate routes remain. |
| **GAP-006** | Frontend Build | Low | `OPEN` | Vite bundle `index-*.js` is `946.85 kB` (>500 kB chunk-size warning; no route-level code-splitting yet). |
| **P3-001** | Frontend / Demo | Low | `OPEN` | `WeatherPanel.tsx` requests `/api/weather/lucknow` in demo mode, causing `403 DEMO_READ_ONLY` console errors while degrading UI to `Offline`. |
| **P3-002** | Accessibility | Low | `OPEN` | `.leaflet-container` in `MapPanel.tsx` lacks `role="region"` and `aria-label`. |
| **GAP-007** | QA Coverage | Low | `NOT TESTED` | Lighthouse CLI and `axe-core` / screen-reader audits have not been run. |
| **BUG-001, 003, 004, 006** | Routing / Lint / ML | — | `FIXED` | Remediated and verified in `297` Pytest + `oxlint` (`0` warnings) + `7/7` Playwright specs. |
| **ACC-BUG-001, 002, 003** | UI / Contrast / CO₂e | — | `FIXED` | Remediated and visually verified at `1280×720` and `360..1920px`. |
