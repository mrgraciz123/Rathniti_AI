# Rathniti AI — Bug Register (Post-Remediation)

*(Updated after controlled QA remediation sprint on `feat/opportunistic-multimodal-routing`.)*

---

### BUG-001 — Identical Origin & Destination Returns a 21.5-Minute 1-Transfer Journey
- **Feature/Module:** Safar Journey Planner (`backend/routing/raptor.py`, `opportunistic.py`)
- **Severity:** High
- **Exact Reproduction Steps:** Send `POST /api/journeys/recommend` with `{"origin": "Charbagh Station", "destination": "Charbagh Station", "departure_time": "08:00"}`.
- **Expected Behavior:** Recognize identical origin and destination (return `0 min` / no-transit-needed or explicit same-location message).
- **Actual Behavior:** Returned `HTTP 200`, `availability="AVAILABLE"`, `total_duration_minutes=21.5`, `transfer_count=1`.
- **Evidence:** Live API probe output: `JRN identical_stop: http=200 avail=AVAILABLE dur=21.5 tx=1`.
- **Likely Root Cause:** `resolve_stops()` resolves both origin and destination to nearby stop sets (`<= 450m`) and `run_raptor()` runs rounds `1..max_rounds` without short-circuiting when origin and destination resolve to the same stop/location.
- **Recommended Correction:** Short-circuit in `OpportunisticJourneyEngine.recommend()` when `origin` and `destination` resolve to the same anchor stop or `< 100m` apart.
- **Retest Result:** `PASS` (Fixed in `backend/routing/opportunistic.py` and `backend/routing/raptor.py`: `resolve_stops()` normalizes internal whitespace; `OpportunisticJourneyEngine._recommend_internal()` short-circuits when `origin` and `destination` resolve to the same `stop_id` or `< 50m` hub, returning `0.0m`, `0` transfers, `0` walking, and `ALREADY_AT_DESTINATION`. Verified by `test_bug001_identical_origin_destination_cases`.)

---

### BUG-002 — `_JOURNEY_STORE` Lacks Thread Lock & Persistent Storage
- **Feature/Module:** Opportunistic Journey Sessions (`backend/routing/opportunistic.py:29`)
- **Severity:** Medium
- **Exact Reproduction Steps:** Issue concurrent `POST /api/journeys/recalculate` requests for the same `journey_id` across worker threads or restart the backend process.
- **Expected Behavior:** Thread-safe updates to `latest_response`/`recalculation_history` and session persistence across restarts.
- **Actual Behavior:** Concurrent HTTP `200`s succeed, but `_JOURNEY_STORE` is an unlocked in-memory `dict`; `recalculate()` also writes an extra unused session entry via `self.recommend(updated_req)` and loses sessions on restart.
- **Evidence:** `backend/routing/opportunistic.py:29, 280-411`.
- **Likely Root Cause:** Prototype in-memory session storage.
- **Recommended Correction:** Guard `_JOURNEY_STORE` with `threading.Lock` or persist sessions in SQLite with TTL.
- **Retest Result:** `PASS (In-Memory)` — Fixed in `backend/routing/opportunistic.py`: `_JOURNEY_STORE_LOCK = threading.RLock()` serializes read-modify-write and expiry operations, `_recommend_internal(..., store_session=False)` prevents orphan sessions during `recalculate()`, `copy.deepcopy` / `model_copy(deep=True)` isolates stored snapshots, and `DEFAULT_SESSION_TTL_SECONDS = 3600.0` expires stale sessions explicitly. Verified by `test_bug002_journey_store_concurrency_snapshot_isolation_and_ttl`. **Documented Limitation:** Sessions remain in-memory and do not persist across backend process restarts (durable SQLite session storage was intentionally deferred).

---

### BUG-003 — `oxlint` `react(set-state-in-effect)` Warnings (5 Occurrences)
- **Feature/Module:** Frontend React Hooks (`App.tsx`, `DemandAnalytics.tsx`, `WeatherPanel.tsx`, `LiveBusTracking.tsx`)
- **Severity:** Low
- **Exact Reproduction Steps:** Run `npm --prefix frontend run lint`.
- **Expected Behavior:** Zero `oxlint` warnings.
- **Actual Behavior:** `5` `react(set-state-in-effect)` warnings (`0` errors).
- **Evidence:** `npm --prefix frontend run lint` output (`App.tsx:419,438`, `DemandAnalytics.tsx:86`, `WeatherPanel.tsx:35`, `LiveBusTracking.tsx:45`).
- **Likely Root Cause:** Synchronous `setState` calls at the start of `useEffect` hooks.
- **Recommended Correction:** Move reset/loading state transitions into event handlers or async callbacks.
- **Retest Result:** `PASS` — Fixed without lint suppressions by deriving disabled/production UI state during render and scheduling effect fetches asynchronously in `WeatherPanel.tsx`, `LiveBusTracking.tsx`, `DemandAnalytics.tsx`, and `App.tsx`. `npm --prefix frontend exec oxlint` reports `Found 0 warnings and 0 errors.` (`31 files`).

---

### BUG-004 — `gtfs_dev_fixture` Unidirectional (`direction_id=0` Only)
- **Feature/Module:** Multimodal Network Data (`backend/ml/data/gtfs_dev_fixture/trips.txt`)
- **Severity:** Medium
- **Exact Reproduction Steps:** Query `POST /api/journeys/recommend` with `origin="Ekana Stadium"`, `destination="CCS Airport Metro"`.
- **Expected Behavior:** Return a feasible return Bus + Metro itinerary.
- **Actual Behavior:** Returns `availability="UNAVAILABLE"`.
- **Evidence:** Live API probe: `JRN unreachable_return: http=200 avail=UNAVAILABLE dur=None tx=None`.
- **Likely Root Cause:** `gtfs_dev_fixture/trips.txt` only contains outbound (`direction_id=0`) bus trips.
- **Recommended Correction:** Add deterministic `direction_id=1` return trips to `gtfs_dev_fixture`.
- **Retest Result:** `PASS` — Appended `364` valid `direction_id=1` return trips (`2002` `stop_times` rows) for `ROUTE-LKO-101`, `ROUTE-LKO-204`, `ROUTE-LKO-308`, and `LCTSL-101` in `backend/ml/data/gtfs_dev_fixture/`, preserving all outbound `direction_id=0` trips. Verified bidirectional `Ekana Stadium <-> CCS Airport Metro`, `Munshi Pulia -> Charbagh Station`, and `LCTSL-101` (`Charbagh Bus Station <-> Dayal Institute / BBD`), and cross-checked against official UP/DOWN departures in `citybus.upgov.net/time-table` and `lctsl.co.in/en/page/routes` (`docs/QA/OFFICIAL_LCTSL_VALIDATION_REPORT.md`).

---

### BUG-005 — No OSM Pedestrian Graph Committed (`walking_graph_imported=False`)
- **Feature/Module:** Walking & Transfer Routing (`backend/walking/`, `backend/routing/network_loader.py`)
- **Severity:** Medium
- **Exact Reproduction Steps:** Run `POST /api/journeys/recommend` in demo/dev mode.
- **Expected Behavior:** Street-level A* walking geometry (`OSM_DERIVED`).
- **Actual Behavior:** Uses approximate straight-line connectors (`<= 450m`), explicitly labeled approximate.
- **Evidence:** `walking_graph_imported: false` in `RecommendJourneyResponse`.
- **Likely Root Cause:** No `.osm`/`.osm.pbf` extract committed in repo (`osmium` also excluded from `requirements-deploy.txt`).
- **Recommended Correction:** Import a bounded Lucknow `.osm.pbf` extract into SQLite when ready.
- **Retest Result:** `BLOCKED (Real OSM Asset)` / `PASS (Synthetic Importer & Graph Tests)` — Verified `43/43` tests pass in `backend/tests/test_walking_m3.py` (XML validation, oneway/access rules, disconnected components, A* routing, footpath snapping). No `.osm`/`.osm.pbf` extract is committed locally, so `walking_graph_imported` remains `False` in unimported state. Once a Lucknow `.osm.pbf` extract is available, import via `POST /api/walking/import` (or `import_osm_file(...)`).

---

### BUG-006 — `FleetOptimizer` Does Not Consume RF v2 Demand Forecasts (`demand_forecast_used=False`)
- **Feature/Module:** Operator Optimization (`backend/optimizer.py`)
- **Severity:** Low
- **Exact Reproduction Steps:** Call `POST /api/optimize?is_peak=true`.
- **Expected Behavior:** Optionally incorporate Random Forest v2 demand forecasts.
- **Actual Behavior:** Uses static `DemandDB` rows (`demand_forecast_used: false`).
- **Evidence:** Live API probe + `backend/optimizer.py:216`.
- **Likely Root Cause:** RF v2 integration intentionally deferred to a follow-up milestone.
- **Recommended Correction:** Feed RF v2 corridor predictions into `FleetOptimizer.optimize()`.
- **Retest Result:** `PASS` — Added explicit `DemandForecastInput` contract (`route_id`, `horizon_min` in `{15,30,60}`, `predicted_demand`, `generated_at`, `source_provenance`) to `backend/models.py` and `FleetOptimizer.optimize()` / `optimize_from_records()` in `backend/optimizer.py`. Rejects stale, malformed, negative/NaN, unmonitored, and `UNAVAILABLE`/`UNVERIFIED` inputs; preserves deterministic fallback; sets `demand_forecast_used=True` only when a validated forecast updates a monitored route. Verified by `12/12` tests in `backend/tests/test_optimizer.py`.
