# Rathniti AI — Multimodal Transport & RAPTOR Routing Audit

**Status:** `SIMULATED` (Engine logic verified; underlying schedule data is simulated dev fixture + 1 simulated Metro line).

## 1. Bus Network
- **Official Static References:** `official_timetable_routes.csv` (`22` routes from `citybus.upgov.net/time-table`, UP & DOWN departure windows, `Gomti Nagar` & `Dubagga` depots) and `lctsl_routes_page.csv` (`8` Dubagga routes from `lctsl.co.in/en/page/routes`). Neither is a complete GTFS feed (no stop coordinates or intermediate stop times).
- **Dev Fixture (`backend/ml/data/gtfs_dev_fixture/`):** `4` bus routes (`ROUTE-LKO-101`, `ROUTE-LKO-204`, `ROUTE-LKO-308`, `LCTSL-101`), `22` bus stops, `728` bidirectional trips (`364` `direction_id=0`, `364` `direction_id=1`), `06:00`–`21:00` at `10`-min headways, tagged `SIMULATED`.
- **Production Mode:** Queries non-simulated `TransitRouteDB`/`TransitStopDB`/`TransitTripDB`; fails closed (`is_available=False`, `provenance="UNAVAILABLE"`) when empty.

## 2. Metro Network
- **Structure (`backend/routing/network_loader.py:111-161`):** `_add_simulated_metro_corridor` injects `METRO-LKO-NS` (`8` stations: `CCS Airport Metro` to `Munshi Pulia Metro`), `10`-min headway `06:00`–`22:00` in both directions (`direction_id=0,1`), tagged `SIMULATED`.
- **Integration:** Exposed to frontend via `GET /api/network/multimodal` and used in RAPTOR + `Explore.tsx` + `JourneyPlanner.tsx`. No invented live train positions or UPMRC API claims.

## 3. Walking Network
- **`backend/walking/`:** Supports OSM XML import, one-way/foot-access validation, A* shortest-path routing (`43/43` tests in `test_walking_m3.py`). Fixed `network_loader.py:194` to call `active_walk_graph.route(...)` (`total_distance_m`).
- **Limitation:** No `.osm.pbf` dataset is committed locally (`walking_graph_imported=False`), so transfers fall back to bounded `<= 450m` straight-line connectors explicitly flagged `is_approximate_geometry=True`.

## 4. RAPTOR & Opportunistic Engine
- Genuine round-based transit search (`raptor.py`) enforcing cumulative `max_walking_distance_m`, `max_transfers`, same-stop downstream trip comparison, and excluding `UNAVAILABLE`/`UNKNOWN` services.
- `opportunistic.py` detects identical origin/destination (`<50m` or same `stop_id` -> `ALREADY_AT_DESTINATION`), protects `_JOURNEY_STORE` with `threading.RLock`, deep copies, and `3600s` TTL (`BUG-002`: in-memory only, lost on restart).
- Verified `BUS`, `METRO`, `WALK` (honest `UNAVAILABLE` over long corridors), `BUS+METRO`, `BUS+WALK`, `METRO+WALK`, and `BUS+METRO+WALK` via `test_multimodal_green_mobility.py` and Playwright.
