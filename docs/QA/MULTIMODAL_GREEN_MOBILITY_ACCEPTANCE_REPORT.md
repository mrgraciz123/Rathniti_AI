# Rathniti AI — Multimodal & Green Mobility End-to-End Acceptance Report

**Date:** `2026-12-12`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`)  
**Environment:** Local FastAPI (`http://127.0.0.1:8000`, `RATHNITI_ENV=demo`) + Vite (`http://127.0.0.1:5173`) + Playwright Chromium (`160.0.8195.19`)  
**Constraint Followed:** Zero application source code modified during acceptance testing; discovered bugs are reported for approval rather than patched inline.

---

## 1. Acceptance Test Matrix

### TEST 1 — Safar Exploration (`Explore.tsx`)
| Case ID | Action Performed | Expected Result | Actual Result | Status | Evidence |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `EXP-01` | Open `Explore`, verify Metro & Bus corridors | `METRO-LKO-NS` (8 stations, `SIMULATED`) & Bus routes visible | Both visible (`METRO-LKO-NS`, `ROUTE-LKO-101`, etc.) | `PASS` | `docs/QA/artifacts/acc-explore-metro.png` |
| `EXP-02` | Type `"Metro"` in filter, toggle `Corridors` chip | Filters to Metro corridor & stops | Filtered cleanly (`Lucknow Metro North-South Corridor`) | `PASS` | Playwright `TEST 1` |
| `EXP-03` | Type `"ZZZ_NONEXISTENT_999"` | Readable empty state | Displayed `"No Matching Stops or Routes"` | `PASS` | Playwright `TEST 1` |

### TEST 2 — Journey Planner (`JourneyPlanner.tsx` + `POST /api/journeys/recommend`)
| Case ID | Origin → Destination (Mode Chip) | Expected | Actual API / UI Result | Status | Evidence |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `J1_BUS_ONLY` | `Charbagh Station → Munshi Pulia` (`Bus Only`) | `BUS` itinerary | `200 AVAILABLE`, `20 min`, `0` tx, `['BUS']`, `CO2 saved 0.727 kg`, `Green Score 31` | `PASS` | `acceptance-telemetry.json` |
| `J2_METRO_ONLY` | `Charbagh Metro → Munshi Pulia Metro` (`Metro Only`) | `METRO` itinerary | `200 AVAILABLE`, `28 min`, `0` tx, `['METRO']`, `CO2 saved 1.12 kg`, `Green Score 68` | `PASS` | `acceptance-telemetry.json` |
| `J3_BUS_METRO` | `CCS Airport Metro → Ekana Stadium` (`Bus + Metro`) | `METRO + BUS` itinerary | `200 AVAILABLE`, `41 min`, `2` tx, `['METRO','WALK','BUS','WALK','BUS']`, `CO2 saved 2.089 kg` | `PASS` | `acc-journey-multimodal.png` |
| `J4_BUS_WALK` | `Charbagh Bus Station → Ekana Stadium` (`Bus Only`) | `BUS + WALK` itinerary | `200 AVAILABLE`, `31 min`, `1` tx, `['BUS','WALK','BUS']`, `CO2 saved 0.946 kg` | `PASS` | `acceptance-telemetry.json` |
| `J5_METRO_WALK` | `CCS Airport Metro → Hazratganj Chauraha` (`All Multimodal`) | `METRO + WALK` | `200 AVAILABLE`, `17 min`, `0` tx, `['METRO','WALK']`, `CO2 saved 1.33 kg` | `PASS` | `acceptance-telemetry.json` |
| `J6_BUS_METRO_WALK` | `Ekana Stadium → CCS Airport Metro` (`All Multimodal`) | Return 3-mode itinerary | `200 AVAILABLE`, `48 min`, `1` tx, `447.1m` walk, `['BUS','WALK','METRO']`, `CO2 saved 1.99 kg`, polylines rendered | `PASS` | `acceptance-telemetry.json` |
| `J7_IDENTICAL` | `Charbagh Metro → Charbagh Metro` | `0 min`, `ALREADY_AT_DESTINATION` | `200 AVAILABLE`, `0 min`, `0` tx, `[]` legs, `CO2 saved 0 kg` | `PASS` | `acceptance-telemetry.json` |
| `J8_UNREACHABLE_0TX` | `CCS Airport Metro → Ekana Stadium` (`maxTx=0`) | `UNAVAILABLE` | `200 UNAVAILABLE` | `PASS` | `acceptance-telemetry.json` |
| `J9_INVALID_STOP` | `INVALID_STATION_999 → Munshi Pulia` | `UNAVAILABLE` | `200 UNAVAILABLE` | `PASS` | `acceptance-telemetry.json` |
| `J10_NO_OSM_GRAPH` | Missing `.osm.pbf` state | `walking_graph_imported=false` + disclaimer | `walking_graph_imported=false`; UI banner `"OSM pedestrian graph not imported..."` visible | `PASS` (`BUG-005` data `BLOCKED`) | `JourneyPlanner.tsx` |

### TEST 3 — Harit Safar (`HaritSafar.tsx`)
| Case ID | Action | Expected | Actual | Status | Evidence |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `HS-01` | Open `Harit Safar` after planning 7 journeys | Cumulative CO₂e, distance, avoided trips shown | `8.20 kg` CO₂e saved across `7` evaluated trips, `85.75 km` transit, `0.45 km` walk, `4.62` est. car trips avoided, Avg Green Score `43/100` | `PASS` | `docs/QA/artifacts/acc-harit-safar.png` |
| `HS-02` | Click Corridor Explorer (`Charbagh Metro → Munshi Pulia Metro`) | Fetches real RAPTOR estimate | Evaluated and rendered card cleanly | `PASS` | Playwright `TEST 3` |
| `HS-03` | Reload browser (`page.reload()`) | Session state resets honestly (no fake persistence) | Displayed `"No Evaluated Journeys Yet"` | `PASS` | Playwright `TEST 3` |

### TEST 4 — Sanchaalan Sustainability (`Sustainability.tsx`)
| Case ID | Action | Expected | Actual | Status | Evidence |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `SS-01` | Open `Sanchaalan → Sustainability` | `/api/sustainability/overview` loads | `200 OK`: `694.97 kg/hr` CO₂e avoided (`483.88` vs `1178.84`), `1030 pax/hr` (`Bus 72.8% · Metro 27.2%`), `792.3` est. car trips/hr, `5` route rows incl. `METRO-LKO-NS`, `Fuel / Idle Telemetry: Unavailable` | `PASS` | `docs/QA/artifacts/acc-sanchaalan-sustainability.png` |

### TEST 5 — Responsive UI (`360..1920px`)
| Width × Height | `scrollWidth` | `innerWidth` | Overflow | Status | Screenshot |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `360 × 800` | `360` | `360` | `false` | `PASS` | `docs/QA/artifacts/acc-mobile-360.png` |
| `390 × 844` | `390` | `390` | `false` | `PASS` | `acceptance-telemetry.json` |
| `768 × 1024` | `768` | `768` | `false` | `PASS` | `acceptance-telemetry.json` |
| `1024 × 768` | `1024` | `1024` | `false` | `PASS` | `acceptance-telemetry.json` |
| `1366 × 768` | `1366` | `1366` | `false` | `PASS` | `acceptance-telemetry.json` |
| `1920 × 1080` | `1920` | `1920` | `false` | `PASS` | `acceptance-telemetry.json` |

### TEST 6 — Independent Emissions Arithmetic Validation (`backend/sustainability_service.py`)
| Scenario | Public CO₂e (kg) | Car Baseline (kg) | Saved (kg) | Trips Avoided | Score | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `bus_only_10km` | `0.68` | `1.42` | `0.74` | `0.77` | `31` | `PASS` |
| `metro_only_10km` | `0.28` | `1.42` | `1.14` | `0.77` | `68` | `PASS` |
| `bus_to_metro_5_5_0.2` | `0.48` | `1.448` | `0.968` | `0.77` | `51` | `PASS` |
| `walk_only_0.6km` | `0.0` | `0.085` | `0.085` | `0.77` | `100` | `PASS` (see `ACC-BUG-003`) |
| `multi_transfer_no_dbl` (`3+4+3` km + `0.15` km walk) | `0.52` | `1.441` | `0.921` | `0.77` | `47` | `PASS` (verified summed once per leg) |
| `zero_distance` | `0.0` | `0.0` | `0.0` | `0.0` | `0` | `PASS` |
| `missing_distance_haversine` | `0.22` | `0.459` | `0.239` | `0.77` | `31` | `PASS` |
| `missing_ef` (`{"BUS": 68.0}`) | `None` | `None` | `None` | `None` | `None` | `PASS` (`UNAVAILABLE`) |

---

## 2. Discovered Bugs & Methodology Flags (Reported for Approval — Not Fixed)

1. **`ACC-BUG-001` (Medium — Visual Clipping in `Sustainability.tsx`):**  
   - **Evidence:** `docs/QA/artifacts/acc-sanchaalan-sustainability.png` at `1280×720`.  
   - **Behavior:** In the 4th KPI card (`FUEL / IDLE TELEMETRY`), `"Unavailable"` clips slightly at the right edge (`"Unavailabl"`) inside the `col-span-3` grid card with `.mono` sizing.  
   - **Recommended Fix:** Adjust `MetricCard` value font sizing / `overflow-wrap` for long text values like `"Unavailable"` in 4-column grids.
2. **`ACC-BUG-002` (Medium — Sidebar Contrast in Sanchaalan):**  
   - **Evidence:** `docs/QA/artifacts/acc-sanchaalan-sustainability.png`.  
   - **Behavior:** The active `Sustainability` sidebar item renders white text over a light gold gradient (`low contrast`), and inactive `Overview` renders dark text over dark navy.  
   - **Recommended Fix:** Enforce dark slate (`#172B40`) text on `.sidebar-nav-btn.active` and light ivory text on inactive `.sidebar-nav-btn`.
3. **`ACC-BUG-003` (Low — Emissions & Methodology Refinements in `sustainability_service.py` & `EMISSIONS_METHODOLOGY.md`):**  
   - **Behavior:** (a) Short walk-only trips (`0.6 km`) are credited with `0.77` avoided private car trips (`1.0 / 1.3`), overstating motorized trip replacement for short pedestrian trips; (b) `EMISSIONS_METHODOLOGY.md` cites general MoEFCC/CEA/MoRTH/WRI benchmarks (`68`, `28`, `142 g/pkm`) without specific dated publication editions or well-to-wheel vs tank-to-wheel boundaries.

---

## 3. Full Regression Suite Results (Post-Acceptance Run)
- **Playwright Acceptance Suite (`frontend/e2e/multimodal_acceptance.spec.ts`):** `3 passed (21.1s)`
- **Backend Pytest (`.venv\Scripts\python.exe -m pytest backend/tests/ -q`):** `297 passed, 1 warning in 64.81s`
- **Frontend Lint (`npm --prefix frontend exec oxlint`):** `Found 0 warnings and 0 errors.` (`34` files)
- **Frontend Unit Tests (`npm --prefix frontend test`):** `11/11` passed (`0` failed, `0` skipped)
- **Frontend Build (`npm --prefix frontend run build`):** `tsc -b && vite build` succeeded in `3.00s`
