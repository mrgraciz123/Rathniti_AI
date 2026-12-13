# Operator Fleet & Route Optimization

Implemented in `backend/optimizer.py` (`FleetOptimizer`).

## Algorithm & Constraints
- **Deterministic Rule-Based Allocator**: Evaluates all eligible vehicles (`status != "MAINTENANCE"` and `capacity > 0`) against monitored routes and route-level demand.
- **Capacity Model**: `hourly_capacity = sum(v.capacity * (60.0 / route.base_cycle_time_min))`.
- **Minimal Redeployment**: Retains active (`IN_TRANSIT` / `STOPPED`) vehicles on their current route unless a surplus exists above route demand; assigns `IDLE` reserve units first to the highest unserved-demand corridor.
- **Infeasibility & Honesty**: Reports `optimization_status = "INFEASIBLE_CAPACITY"` or `"NO_ELIGIBLE_VEHICLES"` when demand cannot be served, and reports `0.0` improvement and `0.0` emissions savings when no additional passengers are served.
- **Output Contract**: Includes `current_allocation`, `recommended_allocation`, `constraints`, `objective_value`, `optimization_status`, and `data_source="SIMULATED"`.
