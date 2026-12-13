# Rathniti AI — Multimodal & Green Mobility Product Gap Audit

**Date:** `2026-12-12`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`)  
**Scope:** Phase 1 Read-Only Audit prior to Multimodal & Green Mobility implementation.

---

## 1. Why Only Bus Routes Are Visible to Users
- **Backend `/api/routes` (`fleet_service.get_routes()`):** Queries only `RouteDB`, which contains the 4 Bus routes (`ROUTE-LKO-101`, `ROUTE-LKO-204`, `ROUTE-LKO-308`, `LCTSL-101`).
- **Metro Network Isolation (`backend/routing/network_loader.py:111-161`):** `_add_simulated_metro_corridor(net)` injects `METRO-LKO-NS` (8 stations: `CCS Airport Metro` to `Munshi Pulia Metro`, `SIMULATED`) **only** inside `load_transit_network()` for RAPTOR. It is **not** exposed via `/api/routes` or a dedicated multimodal/metro API endpoint.
- **Frontend `Explore.tsx` & `PassengerHome.tsx`:** Build their stop and route lists exclusively from `/api/routes` and `/api/passenger/nearby` (bus-only). Metro stations and Metro corridors are invisible in Explore, Home, and the default network map.

## 2. Journey Planner (`frontend/src/components/passenger/JourneyPlanner.tsx`) Gaps
- **No Mode Filtering UI:** `JourneyPlanner.tsx:71` hardcodes `allowed_modes: ['BUS', 'METRO', 'WALK']`. Users cannot filter or compare `BUS only`, `METRO only`, `BUS + METRO`, `METRO + WALK`, or `All Multimodal` options from the UI.
- **No Stop/Station Autocomplete:** Users must manually type stop or Metro station names without a unified Bus + Metro stop picker/datalist.
- **No Environmental Comparison:** Journey cards show duration, transfers, walking distance, and legs, but **do not** compute or display estimated public-transport CO2e, private-vehicle baseline CO2e, CO2e saved, private vehicle trips avoided, or green mobility score.

## 3. Walking Network Status (`backend/walking/` & `network_loader.py`)
- `backend/walking/` implements XML OSM import, one-way/foot-access validation, and A* routing (`43/43` synthetic tests pass).
- Because no Lucknow `.osm.pbf` extract is committed locally, `walking_registry.get_active()` is unloaded (`walking_graph_imported=False`). `network_loader.py` falls back to bounded `<= 450m` straight-line transfer connectors, explicitly flagged `is_approximate_geometry=True` and disclosed in the UI.

## 4. Harit Safar (`frontend/src/components/passenger/HaritSafar.tsx`) Gaps
- Currently a **100% static `UNAVAILABLE` placeholder**:
  - `Estimated CO2 Avoided`: `"Unavailable"`
  - `Public Transit Trips`: `"Unavailable"`
  - `Walking Connections`: `"Unavailable"`
  - `Weekly Sustainability Progress`: `EmptyState`
- Not connected to any backend sustainability or journey-impact API, and does not reflect journeys planned in `JourneyPlanner`.

## 5. Sanchaalan Sustainability (`frontend/src/components/operator/Sustainability.tsx`) Gaps
- Reads only `optimizationResult.total_emissions_saved_kg` (`0.18 kg × additional pax served`) and `vehicles.length`.
- `Fuel / Idle Telemetry` is static `"Unavailable"`.
- Missing backend API for:
  - Multimodal (Bus + Metro + Walking) CO2e vs equivalent private-vehicle baseline with documented emission factors & occupancy assumptions.
  - Transfer-safe accounting (avoiding double-counting across Bus ↔ Metro legs).
  - Carefully labeled estimated private vehicle trips avoided and vehicle-kilometres avoided (`ESTIMATED / SIMULATED`, never claiming measured congestion reduction).
  - Transport mode distribution and route-level environmental comparisons.

---

## 6. Recommended Implementation Sequence (Phases 2–9)
1. **Backend Metro & Multimodal Catalog API (`GET /api/network/multimodal`):** Expose verified/simulated Bus + Metro routes, stations, interchanges, and provenance cleanly (respecting production fail-closed isolation).
2. **Backend Sustainability & Traffic-Impact Engine (`backend/sustainability_service.py` + APIs):**
   - Per-journey CO2e, baseline private car/2-wheeler CO2e, CO2e savings, walking contribution, private vehicle trips & VKT potentially avoided, and transparent Green Mobility Score (strictly preventing transfer double-counting and returning `UNAVAILABLE` if factors are missing).
   - Attach `sustainability` impact summary to `JourneyCandidate` in `opportunistic.py` / `raptor.py`.
   - Aggregate operator sustainability endpoint (`GET /api/sustainability/overview`) for Sanchaalan (`ESTIMATED / SIMULATED`).
3. **Frontend Safar Upgrades:** Mode filter chips + unified Bus/Metro stop datalist + per-journey CO2e & Green Score in `JourneyPlanner.tsx`; Metro stations/lines visible in `Explore.tsx`; live journey-linked + interactive scenario impact in `HaritSafar.tsx`.
4. **Frontend Sanchaalan Upgrades:** Connect `Sustainability.tsx` to `/api/sustainability/overview` with mode distribution, route-level comparisons, traffic-impact estimates, and full provenance/methodology disclosure.
5. **Phase 9:** Comprehensive backend + frontend regression tests and final reports (`MULTIMODAL_GREEN_MOBILITY_IMPLEMENTATION_REPORT.md`, `EMISSIONS_METHODOLOGY.md`).
