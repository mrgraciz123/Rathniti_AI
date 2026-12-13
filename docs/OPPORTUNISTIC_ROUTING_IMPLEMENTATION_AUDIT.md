# Rathniti AI — Opportunistic Multimodal Routing Implementation Audit

**Branch:** `feat/opportunistic-multimodal-routing`  
**Audit Date:** 2026-12-07  
**Scope:** Full read-only inspection of `backend/` and `frontend/src/` prior to implementing Predictive Bus Trajectories, RAPTOR Multimodal Routing, and Dynamic Opportunistic Journey Recommendations.

---

## 1. Existing Working Components

| Component | Location | What Works Today |
| :--- | :--- | :--- |
| **Runtime Isolation & Security** | `backend/runtime_config.py`, `backend/main.py`, `backend/security.py`, `backend/provider_registry.py` | Fail-closed `production` (`503 UNAVAILABLE`), `demo` read-only allowlist (`403 DEMO_READ_ONLY`), fail-closed `verify_admin_key` (`503`/`401`), HMAC/API-key provider auth, CORS enforcement. |
| **SQLite Schema & Seeding** | `backend/database.py` | Mode-isolated SQLite DBs (`rathniti.db`, `rathniti-test.db`, `rathniti-demo.db`, `rathniti-production.db`), 5 simulated buses (`RTH-101..105`), 3 simulated corridors (`ROUTE-LKO-*`), `LCTSL-101` static route + timetable. |
| **GTFS Data Exchange Models & Importer** | `backend/transit_data/models.py`, `backend/transit_data/gtfs/{parser,validator,importer}.py`, `backend/transit_data/dataset_manager.py` | Normalized SQLAlchemy tables (`transit_agencies`, `transit_stops`, `transit_routes`, `transit_calendars`, `transit_trips`, `transit_stop_times`, `transit_transfers`, `transit_shapes`, `transit_vehicle_positions`) scoped by `dataset_id` and `source_type`. |
| **OSM Walking & Road Graph (M3)** | `backend/walking/{constants,models,importer,graph,footpaths}.py` | NetworkX `DiGraph` with A* Haversine routing (`WalkingGraph`), stop-to-graph snapping, `compute_access_footpaths`, `compute_egress_footpaths`, transfer footpaths, and `ODbL 1.0` provenance. |
| **Fleet Simulation Ticker** | `backend/simulation_service.py` | Deterministic waypoint-based movement for `RTH-101..105` (persisted in `dev`, in-memory in `demo`). |
| **Deterministic Fleet Optimizer** | `backend/optimizer.py` | Capacity-aware, demand-driven `FleetOptimizer` with `INFEASIBLE_CAPACITY` detection and zero fabricated improvements. |
| **Random Forest v2 Demand Replay** | `backend/ml/models/{demand_predictor,router}.py` | Loads 3 RF v2 `.joblib` models (`15m`, `30m`, `60m`) at startup and serves `/ml/demo-catalog` and `/ml/demo-forecast`. |
| **Frontend Shell & Map** | `frontend/src/App.tsx`, `frontend/src/components/ui/MapPanel.tsx` | React + TypeScript + Vite + Leaflet map with strict `mapVehicleDisplayState` provenance filtering (`SIMULATED` vs `AUTHORIZED_LIVE` vs `STALE`). |

---

## 2. Existing Incomplete / Stubbed Components

| Component | Location | Current Limitation |
| :--- | :--- | :--- |
| **RAPTOR Transit Router** | *Not yet implemented* (`backend/walking/graph.py:10` notes no RAPTOR module exists) | No scheduled public-transit RAPTOR engine exists in the repository. |
| **Passenger Journey Planner** | `backend/passenger_service.py:122-132`, `frontend/src/components/passenger/JourneyPlanner.tsx` | `GET /api/passenger/journey-plan` returns `options=[]`, `availability="UNAVAILABLE"`. No `POST /journeys/recommend` or replanning endpoints exist. |
| **Predictive Bus Trajectory Engine** | `backend/eta_engine.py`, `backend/passenger_service.py:143-214` | `eta_engine` computes single-stop straight-line ETA only for `is_simulated=False` verified vehicles; `passenger_service.get_bus_details` computes naive straight-line stop ETAs without direction/sequence ordering, delay estimation, or `/vehicles/{id}/predicted-route`. |
| **Dynamic Opportunistic Engine** | *Not yet implemented* | No availability-aware candidate generator, alternative boarding-stop search, weighted multi-criteria reranker, or replanning stability threshold exists. |
| **Passenger Feedback Persistence** | `frontend/src/components/passenger/MyMobility.tsx` | Disabled cleanly (`UNAVAILABLE`); no backend feedback table/endpoint exists. |
| **Personal Sustainability (`HaritSafar`)** | `frontend/src/components/passenger/HaritSafar.tsx` | Explicitly `UNAVAILABLE` (no personal trip history source). |

---

## 3. Components That Can Be Reused

- **`backend/transit_data/models.py` & `gtfs/`:** Ready-to-use `TransitStopDB`, `TransitRouteDB`, `TransitTripDB`, `TransitStopTimeDB`, `TransitTransferDB`, `ServiceCalendarDB` schemas.
- **`backend/walking/graph.py` & `footpaths.py`:** Ready-to-use A* pedestrian routing and transfer footpath utilities when an OSM walking graph is loaded; Haversine fallback must **not** be presented as an OSM street walk.
- **`backend/ml/data/gtfs_dev_fixture/`:** Complete GTFS fixture (`routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`) that can be loaded as an explicitly `SIMULATED` multimodal fixture (including simulated bus + metro legs if needed for demo/testing, while keeping `production` fail-closed).
- **`backend/optimizer.py`:** Extend `FleetOptimizer` directly rather than creating a second optimizer.
- **`backend/ml/models/demand_predictor.py`:** Reuse `ml_demand_predictor` for forecasted corridor demand/crowding risk integration.
- **`frontend/src/components/ui/MapPanel.tsx` & `LayoutPrimitives.tsx`:** Reuse for journey legs, walking access/egress, transfer pins, and predicted trajectories.

---

## 4. Components Requiring Modification

- **`backend/main.py`:** Add new endpoints (`GET /vehicles/{vehicle_id}/predicted-route`, `POST /journeys/recommend`, `POST /journeys/recalculate`, `GET /journeys/{journey_id}`, `GET /journeys/{journey_id}/alternatives`), extend `is_demo()` allowlist for safe read-only/compute demo endpoints, and preserve `production` `503` quarantine.
- **`backend/database.py`:** Seed `transit_data` simulated multimodal fixture in `demo`/`development`/`testing` (never in `production`) or provide an explicit loader service, plus optional journey session/recommendation persistence.
- **`backend/optimizer.py`:** Extend `FleetOptimizer` with `current_allocation`, `recommended_allocation`, `constraints`, `objective_value`, `optimization_status`, and optional RF demand forecast integration.
- **`frontend/src/components/passenger/JourneyPlanner.tsx` & `MapPanel.tsx`:** Connect to `POST /journeys/recommend`, `POST /journeys/recalculate`, walking/transfer preferences, multimodal legs, alternative boarding stops, and dynamic replanning comparison UI.

---

## 5. Missing Data Dependencies

1. **No `.osm` / `.osm.pbf` file committed in the repository:** `walking_datasets` is empty at runtime unless imported; walking legs must either use an imported `WalkingGraph` (`OSM_DERIVED`) or explicitly report `UNAVAILABLE` / documented straight-line distance limitation (never claiming OSM street routing when no graph is loaded).
2. **No verified/licensed Lucknow city-wide GTFS or LMRC Metro GTFS:** `backend/ml/data/normalized/community_gtfs_*` is quarantined (`UNVERIFIED`, unknown license). Demo/dev multimodal routing must use explicitly labeled `SIMULATED` GTFS fixtures (e.g., `gtfs_dev_fixture` + simulated Lucknow Metro North-South corridor fixture for demo scenarios), while `production` must remain `UNAVAILABLE` until authorized/verified GTFS is imported.
3. **No authorized live AVL/GPS or real-time occupancy feed:** `provider_connected` is `false`; all simulated vehicle telemetry and capacities remain `SIMULATED` and unmeasured occupancy stays `UNKNOWN`.

---

## 6. Proposed Implementation Sequence

- **Milestone 1:** Data model, GTFS dev/demo multimodal fixture loader (Bus + simulated Metro + transfers), and provenance enums (`OFFICIAL_STATIC`, `AUTHORIZED_LIVE`, `MANUAL_VERIFIED`, `SIMULATED`, `UNVERIFIED`, `UNAVAILABLE`).
- **Milestone 2:** Core Python RAPTOR engine + walking/transfer integration (using `WalkingGraph` when available, explicit unavailability/bounded fallback rules otherwise).
- **Milestone 3:** Availability-aware candidate generation (`AVAILABLE`, `LIMITED_CAPACITY`, `DELAYED`, `UNAVAILABLE`, `UNKNOWN`).
- **Milestone 4:** Opportunistic alternative boarding, normalized weighted reranking, stability thresholds, dynamic replanning, and `POST /journeys/recommend`, `/recalculate`, `GET /{id}`, `GET /{id}/alternatives`.
- **Milestone 5:** Predictive Bus Trajectory & Arrival Engine (`GET /vehicles/{vehicle_id}/predicted-route`).
- **Milestone 6:** Operator `FleetOptimizer` extensions + Random Forest v2 demand integration.
- **Milestone 7:** Passenger UI (`JourneyPlanner.tsx` + `MapPanel.tsx`) integration with dynamic replanning comparison and provenance badges.
- **Milestone 8:** Comprehensive test suite + all 7 architecture/API/test documentation files in `docs/`.

---

## 7. Risks & Backward Compatibility Considerations

- **Backward compatibility:** Existing `/api/passenger/journey-plan` (`GET`) is tested by `backend/tests/test_passenger.py:49-58` to return `UNAVAILABLE` when no verified schedule is loaded—preserve this contract while implementing the new `POST /journeys/recommend` multimodal engine (and/or gating verified vs simulated schedules cleanly).
- **Production fail-closed safety:** `RATHNITI_ENV=production` must continue returning `503` / `UNAVAILABLE` for unverified/simulated operational endpoints and never auto-seed simulated GTFS or fleet fixtures.
- **Performance:** RAPTOR over small/medium Lucknow networks (4–32 routes) runs in milliseconds in memory; index `stop_times` by `trip_id` and `stop_id` on load rather than issuing per-stop SQL queries inside RAPTOR rounds.
