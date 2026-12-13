# Rathniti AI — Playwright Test Results

**Command:** `npm --prefix frontend exec playwright -- test --config=frontend/playwright.config.ts`  
**Result:** `4 passed (24.2s)` (`0 failed`, `0 skipped`)  
**Machine JSON Output:** `docs/QA/artifacts/playwright-results.json`  
**Telemetry Output:** `docs/QA/artifacts/telemetry.json`

---

## Test Case Breakdown

| # | Spec Title | Duration | Status | Key Assertions Verified |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `1. Initial load, health/provenance, and Safar navigation` | `3.6s` | `PASS` | `Rathniti AI` heading visible, `Safar` tab `aria-selected="true"`, `SIMULATED` provenance disclosed, all 6 Safar tabs clickable, `page.reload()` stable |
| 2 | `2. Safar Journey Planner & Leaflet Map E2E scenarios` | `5.5s` | `PASS` | `Charbagh Station -> Munshi Pulia` (`20 min`), identical stop (`  charbagh   station `) -> `ALREADY_AT_DESTINATION`, empty input disables button, `INVALID_STOP_999` -> `UNAVAILABLE`, `CCS Airport Metro <-> Ekana Stadium` bidirectional Bus+Metro (`path` polylines > 0), `service_disruption` scenario switch, Leaflet zoom-in |
| 3 | `3. Sanchaalan Operator Dashboard & ML Forecasts` | `4.2s` | `PASS` | `Overview` KPIs (`5` units, `4` routes), `Simulated Fleet` (`RTH-101`), `Optimisation` advisory state, `Route Analytics` RF v2 forecast replay, `Sustainability`, `Data & Sources`, `How It Works` |
| 4 | `4. Responsive Viewports (360..1920), Accessibility & Performance` | `9.5s` | `PASS` | `scrollWidth === innerWidth` across `360`, `390`, `430`, `768`, `1024`, `1366`, `1920` px; mobile drawer (`390x844`) for Safar Journey Plan & Sanchaalan Overview; DOM headings, `label[for]` bindings, and navigation timings captured |
