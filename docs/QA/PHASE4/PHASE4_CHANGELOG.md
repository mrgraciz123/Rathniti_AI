# Rathniti AI — Phase 4 Changelog

**Date:** `2026-12-13`  
**Scope:** Phases `4.1` and `4.2` ONLY (Phase `4.3` not started)

---

## Phase 4.1 — Safar Passenger Experience & Visual Polish
1. **`frontend/src/components/passenger/WeatherPanel.tsx` + `frontend/src/utils/weatherEligibility.mjs` + `.d.mts` + `frontend/tests/weatherPanel.test.mjs`**
   - Added `isDemoMode?: boolean` prop and pre-flight `GET /api/health` mode check via `executeWeatherFetchFlow()`.
   - When `isDemoMode === true`, `health.mode === 'demo'`, or `/api/health` fails, `/api/weather/lucknow` is **never** called and an honest offline/demo-mode message is shown.
   - When `health.mode === 'production'` (or non-demo), `/api/weather/lucknow` **is** called and existing loading/parsing/error fallback behavior is preserved.
   - Added `5` unit tests in `frontend/tests/weatherPanel.test.mjs` (registered in `frontend/package.json`).
2. **`frontend/src/components/passenger/PassengerHome.tsx`**
   - Passed `isDemoMode={isDemoMode}` to `<WeatherPanel />`.
   - Updated subtitle to `"Simulation-first Lucknow multimodal bus & metro explorer (SIMULATED)"` and map footer to explicitly state `"simulated bus corridors"` / `"simulated vehicles"`.
   - Expanded quick corridor chips to include `"Airport Metro → Ekana (Multimodal)"` (`CCS Airport Metro -> Ekana Stadium`).
3. **`frontend/src/components/passenger/JourneyPlanner.tsx`**
   - Added `"Clear"` button next to `"Find Journeys"` when results are present.
   - Added explicit `Interchange: ...` summary on multi-leg journeys and `BUS` / `METRO` / `WALK` mode badges per leg with `· Approx. straight-line` disclosure on approximate walking connectors.

---

## Phase 4.2 — Sanchaalan Operator Experience Polish & Final Correction Pass
1. **`frontend/src/components/operator/OperatorOverview.tsx`**
   - Clarified KPI units & `SIMULATED` labels, added vehicle status breakdown (`transit/stopped/idle/maint`) and `Simulation Scope (Not Live Citywide Operations)` notice.
2. **`frontend/src/components/operator/LiveFleet.tsx`**
   - Added `Live GPS Unavailable` disclosure, all `5` status filter chips, ID/route search input, `Cap` (`pax`) column, and `"No Matching Vehicles"` empty state.
3. **`frontend/src/components/OptimizationPanel.tsx` + `frontend/src/types.ts`**
   - Added optional `optimization_status` type, clarified `Greedy Rule` (`OR-Tools not integrated`), `Advisory only (no auto-dispatch)`, and `INFEASIBLE_CAPACITY` / `NO_ELIGIBLE_VEHICLES` warning alerts.
   - **Final Correction Pass:**
     - Fixed Recharts `<Bar>` rendering by setting `isAnimationActive={false}`, validating finite numeric `chartData`, and rendering an explicit `"Wait-Time Chart Unavailable"` `EmptyState` if valid data is absent.
     - Added an `Unserved` demand column (`unallocated_demand`) to the allocations table (`270 pax/hr` on `LCTSL-101`, `120` on `ROUTE-LKO-101`, `55` on `ROUTE-LKO-204`, `20` on `ROUTE-LKO-308`; `465 pax/hr` total unserved).
     - Renamed the wait-time KPI to `Headway Wait Proxy (incl. 1.5× Zero-Service Fallback)` (`↓ 13.3% proxy wait (served trips only · 465 pax/hr unserved)`), replaced the stale RTH-104 explanation text with `toward a 320 pax/hr deficit (partial coverage only; see Unserved column)`, and surfaced the exact formulas (`seats × (60 / cycle_min)`, `headway / 2` or `(1.5 × cycle_min) / 2` zero-service fallback, `additional_served_pax/hr × 0.18 kg CO₂e/pax`) in a visible `Assumptions & Calculation Basis (SIMULATED · Advisory)` panel.
4. **`frontend/src/components/operator/DataSources.tsx`**
   - Added `Demo Mode Governance` notice, 6-badge `Provenance Classification Standards` legend, and static/simulated reference dataset rows.
   - **Final Correction Pass:** Renamed telemetry gateway to `Simulated Telemetry Gateway (Chalo / LCTSL — Not Connected)`, preserved `OFFICIAL_STATIC` only for supplied static sources (`citybus.upgov.net` & `lctsl.co.in` + OSM), and marked missing timetable frequencies as `Missing freq: UNKNOWN`.
5. **`frontend/e2e/phase4_2_sanchaalan.spec.ts`**
   - Verified `Overview`, `Live Fleet`, `Optimisation` (including plotted Recharts bar `height > 5` & `count >= 8`, `270 pax/hr` unserved, `Assumptions & Calculation Basis`, `INFEASIBLE_CAPACITY` + mocked `NO_ELIGIBLE_VEHICLES`), `Data & Sources` (`Simulated Telemetry Gateway`, `Missing freq: UNKNOWN`), and `28` independent screen×viewport overflow checks (`4` screens × `7` viewports).
