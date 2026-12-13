# Rathniti AI — Fleet Management & Optimization Audit

**Status:** `FUNCTIONAL` (Deterministic capacity-aware heuristic verified; OR-Tools MILP & live dispatch not implemented).

- **Fleet Simulation (`fleet_service.py`, `simulation_service.py`):**
  - `5` simulated vehicles (`RTH-101..105`) with Pydantic validation (`models.py`: lat `[-90,90]`, lon `[-180,180]`, speed `[0,150]`).
  - In `demo` mode, `simulation_service.tick()` computes updated positions in memory without mutating SQLite (`is_demo()`).
- **Optimizer (`backend/optimizer.py` — `FleetOptimizer`):**
  - **Algorithm Type:** Deterministic, rule-based greedy allocator (NOT mathematical programming / OR-Tools and NOT an AI solver — explicitly disclosed in `explanations`: `"RULE-BASED ALLOCATOR (OR-Tools solver not yet integrated)"`).
  - **Constraints Enforced:** Excludes `MAINTENANCE` and `capacity <= 0` vehicles; computes hourly route capacity (`sum(capacity * (60 / base_cycle_time_min))`); avoids unnecessary redeployment unless reserve/surplus covers deficits; reports `INFEASIBLE_CAPACITY` & `NO_ELIGIBLE_VEHICLES` honestly.
  - **Forecast Contract (`DemandForecastInput`):** Accepts `15m`/`30m`/`60m` forecasts, validates freshness (`<= 3600s`), finite non-negative demand, and provenance (rejecting `UNAVAILABLE`/`UNVERIFIED`/stale/malformed inputs), setting `demand_forecast_used=True` only when applied.
  - **Gap:** `POST /api/optimize` from `OptimizationPanel.tsx` does not automatically fetch `/ml/predict-demand` outputs; callers must supply `forecasts` explicitly.
