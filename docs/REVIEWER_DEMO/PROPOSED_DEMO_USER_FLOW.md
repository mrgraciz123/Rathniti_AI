# Rathniti AI — Proposed Reviewer Demo User Flow (v1.0)

This proposed flow maps the target reviewer journey onto existing capabilities and identifies the exact incremental wiring needed (no source changes made during this audit):

1. **Landing & Lucknow Network Overview (P0/P1)**
   - Reviewer opens the public demo URL (`Sanchaalan` Operator Overview).
   - Map displays Lucknow bus corridors and stops with explicit provenance badges (`SIMULATED` for synthetic fleet telemetry; `OFFICIAL_STATIC` for published LCTSL timetable metadata).
2. **Route & Stop Selection (P1)**
   - Reviewer selects a corridor (e.g., `LCTSL-101`) and a stop (e.g., `LCTSL-101-1` Charbagh Bus Station) from the map or route drawer.
3. **ML Passenger Demand Forecast (P1)**
   - Backend feature-assembly helper constructs the 21-feature vector from the selected stop's simulated/historical profile and calls `MLDemandPredictor.predict(...)` (`demand_rf_{15m,30m,60m}_v2.joblib`).
   - UI displays 15m, 30m, and 60m single-interval arrival forecasts clearly tagged `SIMULATED (rf_demand_v1.0 v2)`.
4. **Scenario Selection (P2)**
   - Reviewer selects a scenario: `Normal / Off-Peak`, `Morning Peak`, `Evening Peak`, or `Vehicle Breakdown (1 bus unavailable)`.
5. **Run Fleet Optimization (P1)**
   - Reviewer clicks **Run Optimisation**; backend solves vehicle-to-route allocation using predicted demand, bus capacity, and available fleet (upgrading `optimizer.py` from hardcoded `TARGET_ASSIGNMENTS` to a real solver/OR-Tools).
6. **Baseline vs Optimized Comparison (P2)**
   - UI displays side-by-side baseline vs optimized average wait time, corridor headways, vehicle assignments, and advisory human-review notice.
