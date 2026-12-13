# Rathniti AI — Phase 4.2 Sanchaalan Operator Experience Report

**Date:** `2026-12-13`  
**Branch / HEAD:** `feat/opportunistic-multimodal-routing` @ `97ddf60`  
**Scope:** Phase 4.2 ONLY (`OperatorOverview.tsx`, `LiveFleet.tsx`, `OptimizationPanel.tsx`, `DataSources.tsx`, `types.ts`, `phase4_2_sanchaalan.spec.ts`). Zero backend, ML, GIS, sustainability, or Safar changes; Phase 4.3 NOT started.

---

## 1. Improvements & Final Correction Pass Evidence
1. **`OperatorOverview.tsx`:** Clarified KPI labels/units (`SIMULATED`), vehicle status breakdown (`transit · stopped · idle · maint`), and `Simulation Scope (Not Live Citywide Operations)` notice. Verified `Auto-Advance` / `Pause Auto-Tick`, `Step`, and disabled `Reset (Demo Read-Only)`.
2. **`LiveFleet.tsx`:** Added `Live GPS Unavailable` notice, all `5` status filter chips (`ALL`, `IN_TRANSIT`, `STOPPED`, `IDLE`, `MAINTENANCE`), ID/route search (including zero-match `"No Matching Vehicles"` empty state), `Cap` (`pax`) column, and disabled `Read-Only` edit controls. Verified all `5` simulated vehicles (`RTH-101..105`).
3. **`OptimizationPanel.tsx` + `types.ts` (Chart & Metric Consistency):**
   - **Chart Fix:** Set `isAnimationActive={false}` on both Recharts `<Bar>` series, validated finite `chartData` values, and added an explicit `"Wait-Time Chart Unavailable"` `EmptyState` fallback.
   - **Metric Consistency & Zero-Service Fallback Disclosure:**
     - `LCTSL-101` (`320 pax/hr` demand, `54 min` cycle): `RTH-104` (`45` seats) delivers `45 × (60 / 54) = 50 pax/hr` (`1.11 trips/hr`), leaving **`270 pax/hr` unserved** (`unallocated_demand = 270`).
     - Added an explicit **`Unserved`** column (`270`, `120`, `55`, `20` → `465 pax/hr` total unserved), renamed the KPI to **`Headway Wait Proxy (incl. 1.5× Zero-Service Fallback)`**, and replaced the stale `RTH-104` explanation with `"toward a 320 pax/hr deficit (partial coverage only; see Unserved column)."`.
     - Documented `9.0 kg/hr` emissions estimate as `+50 additional served pax/hr × 0.18 kg CO₂e/pax` and the zero-service wait fallback `(1.5 × cycle_min) / 2` in `Assumptions & Calculation Basis (SIMULATED · Advisory)`.
4. **`DataSources.tsx` & LCTSL Provenance:**
   - Renamed gateway to **`Simulated Telemetry Gateway (Chalo / LCTSL — Not Connected)`**.
   - Preserved `OFFICIAL_STATIC` only for supplied static references (`official_timetable_routes.csv` from `https://citybus.upgov.net/time-table`, `22` routes; `lctsl_routes_page.csv` from `http://lctsl.co.in/en/page/routes`, `8` Dubagga routes with `PUBLISHED_ROUTE_LIST_NO_TIMETABLE`) and explicitly displayed **`Missing freq: UNKNOWN`**.

---

## 2. Verification & Artifacts
- Full test matrix and command results are recorded in [PHASE4_TEST_REPORT.md](file:///d:/SaathiRide/Rathniti_Antigravity_Bootstrap/docs/QA/PHASE4/PHASE4_TEST_REPORT.md) (`8/8` Playwright specs passed, `28/28` responsive checks passed with `0` horizontal overflow in `phase4_2-responsive-matrix.json`).
- **Fresh Screenshots:** `docs/QA/artifacts/phase4_2-optimisation.png`, `docs/QA/artifacts/phase4_2-data-sources.png`.
