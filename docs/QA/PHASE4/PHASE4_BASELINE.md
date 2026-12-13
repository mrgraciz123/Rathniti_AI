# Rathniti AI — Phase 4 Baseline Assessment

**Date:** `2026-12-13`  
**Branch / HEAD:** `feat/opportunistic-multimodal-routing` @ `97ddf60`  
**Working-Tree Inventory (`116` total status lines):**
- **Modified (`M`):** `40` files
- **Deleted (`D`):** `6` legacy files (`frontend/src/assets/hero.png`, `react.svg`, `vite.svg`, `ChaloIntegrationCard.tsx`, `FleetManagement.tsx`, `UrbanMap.tsx`)
- **Untracked (`??`):** `70` entries (new backend/routing/walking/ML/sustainability modules, tests, and `docs/QA/` reports)

---

## 1. Verified Test & Build Baselines (Pre-Phase 4)
- **Backend Pytest (`.venv\Scripts\python.exe -m pytest backend/tests/ -q`):** `297 passed, 1 warning in 36.60s`
- **Frontend Lint (`npm --prefix frontend exec oxlint`):** `0 warnings, 0 errors` (`34` files)
- **Frontend Unit Tests (`npm --prefix frontend test`):** `11/11` passed
- **Frontend Build (`npm --prefix frontend run build`):** `tsc -b && vite build` (`1.58s`, main JS bundle `946.85 kB` / `271.63 kB` gzip)
- **Playwright E2E (`frontend/e2e/`):** `7/7` passed (`58.8s`) across `360`, `390`, `768`, `1024`, `1280`, `1366`, and `1920` px.

---

## 2. What Already Works vs Remaining Polish Targets
- **Already Working:**
  - Multimodal discovery (`Explore`), `BUS`/`METRO`/`WALK` RAPTOR planning & scenario recalculation (`JourneyPlanner`), `Harit Safar` session impact, Sanchaalan `Overview`/`Live Fleet`/`Optimisation`/`Route Analytics`/`Sustainability`/`Data & Sources`/`How It Works`, fail-closed production isolation, and `ACC-BUG-001..003` fixes.
- **Targeted Reviewer-Readiness Gaps to Address in Phases 4.1–4.7:**
  1. **Demo Console Noise (`P3-001`):** `WeatherPanel.tsx` fetches `/api/weather/lucknow` in `demo` mode, producing `403` console errors.
  2. **Map Accessibility & Legend (`P3-002`):** `.leaflet-container` in `MapPanel.tsx` lacks `role="region"` and `aria-label`; map legend clarity for `BUS` (green), `METRO` (saffron), and approximate `WALK` (dashed) can be polished.
  3. **Forecast-Assisted Optimization UI (`GAP-004`):** `FleetOptimizer` already supports validated `DemandForecastInput`, but `POST /api/optimize` and `OptimizationPanel.tsx` do not yet expose an optional `"Include RF v2 Forecast"` toggle showing `demand_forecast_used`.
  4. **Bundle Code-Splitting (`GAP-006`):** `vite.config.ts` bundles React + `recharts` + `leaflet` into a single `946.85 kB` chunk.
  5. **Accessibility & Lighthouse Verification (`GAP-007`):** Formal `axe-core` scan + `5–7 minute` deterministic `REVIEWER_DEMO_SCRIPT.md` need execution & documentation.
  6. **Data-Blocked Items (Unchanged):** Real `.osm.pbf` pedestrian dataset (`BUG-005`), authorized live LCTSL/Chalo/UPMRC GPS feeds, and onboard OBD telemetry remain `UNAVAILABLE`.
