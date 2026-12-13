"""
Transparent Fleet Optimization Engine for Rathniti AI.
Deterministic rule-based allocator using vehicle availability, capacities,
cycle times, and route-level demand without hardcoded TARGET_ASSIGNMENTS.
"""

from datetime import datetime, timezone
import math
from typing import Any, Sequence

from backend.database import SessionLocal, VehicleDB, RouteDB, DemandDB, get_current_iso_time
from backend.models import OptimizationResult, AllocationPlan, DemandForecastInput

VALID_FORECAST_HORIZONS = {15, 30, 60}
ALLOWED_FORECAST_PROVENANCE = {"SIMULATED", "AUTHORIZED_LIVE", "MANUAL_VERIFIED", "OFFICIAL_STATIC"}
DEFAULT_MAX_FORECAST_AGE_SECONDS = 3600


def _hourly_capacity(vehicles: list[VehicleDB], cycle_time_min: float) -> float:
    if not vehicles or cycle_time_min <= 0:
        return 0.0
    trips_per_hour = 60.0 / cycle_time_min
    return sum(max(0, v.capacity) * trips_per_hour for v in vehicles)


def _avg_wait_min(assigned_count: int, cycle_time_min: float) -> float:
    if assigned_count > 0:
        return (cycle_time_min / assigned_count) / 2.0
    return (cycle_time_min * 1.5) / 2.0


class FleetOptimizer:
    """
    Transparent, deterministic rule-based optimization engine.
    Allocates eligible vehicles based on corridor demand, seating capacities,
    and cycle times while avoiding unnecessary redeployment.
    """

    def optimize(
        self,
        is_peak: bool = True,
        forecasts: Sequence[DemandForecastInput | dict[str, Any]] | None = None,
        max_forecast_age_seconds: int = DEFAULT_MAX_FORECAST_AGE_SECONDS,
    ) -> OptimizationResult:
        session = SessionLocal()
        try:
            vehicles = session.query(VehicleDB).all()
            routes = session.query(RouteDB).all()
            demands = {d.route_id: d for d in session.query(DemandDB).all()}
            return self.optimize_from_records(
                vehicles=vehicles,
                routes=routes,
                demands=demands,
                is_peak=is_peak,
                forecasts=forecasts,
                max_forecast_age_seconds=max_forecast_age_seconds,
            )
        finally:
            session.close()

    @staticmethod
    def _parse_iso_utc(value: Any) -> datetime | None:
        if not isinstance(value, str) or not value.strip():
            return None
        try:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    def _validate_forecasts(
        self,
        forecasts: Sequence[DemandForecastInput | dict[str, Any]] | None,
        monitored_route_ids: set[str],
        max_age_seconds: int,
        now_utc: datetime,
    ) -> tuple[dict[str, tuple[int, str, int]], list[str]]:
        """Validate explicit forecast inputs; returns ({route_id: (hourly_demand, provenance, horizon_min)}, rejection_notes)."""
        if not forecasts:
            return {}, []

        selected: dict[str, tuple[int, str, int, float]] = {}
        rejections: list[str] = []

        for item in forecasts:
            if isinstance(item, dict):
                route_id = item.get("route_id")
                horizon_min = item.get("horizon_min")
                predicted_demand = item.get("predicted_demand")
                generated_at = item.get("generated_at")
                source_provenance = item.get("source_provenance")
            else:
                route_id = getattr(item, "route_id", None)
                horizon_min = getattr(item, "horizon_min", None)
                predicted_demand = getattr(item, "predicted_demand", None)
                generated_at = getattr(item, "generated_at", None)
                source_provenance = getattr(item, "source_provenance", None)

            if not isinstance(route_id, str) or not route_id.strip():
                rejections.append("missing_route_id")
                continue
            route_id = route_id.strip()
            if route_id not in monitored_route_ids:
                rejections.append(f"{route_id}:unmonitored_route")
                continue

            if isinstance(horizon_min, bool) or not isinstance(horizon_min, int) or horizon_min not in VALID_FORECAST_HORIZONS:
                rejections.append(f"{route_id}:invalid_horizon({horizon_min})")
                continue

            if isinstance(predicted_demand, bool):
                rejections.append(f"{route_id}:invalid_demand_bool")
                continue
            try:
                pred_val = float(predicted_demand)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                rejections.append(f"{route_id}:non_numeric_demand")
                continue
            if not math.isfinite(pred_val) or pred_val < 0.0:
                rejections.append(f"{route_id}:invalid_demand({pred_val})")
                continue

            if not isinstance(source_provenance, str) or source_provenance not in ALLOWED_FORECAST_PROVENANCE:
                rejections.append(f"{route_id}:invalid_provenance({source_provenance})")
                continue

            gen_dt = self._parse_iso_utc(generated_at)
            if gen_dt is None:
                rejections.append(f"{route_id}:invalid_timestamp")
                continue
            age_seconds = (now_utc - gen_dt).total_seconds()
            if age_seconds > max_age_seconds or age_seconds < -300:
                rejections.append(f"{route_id}:stale_or_future_timestamp({int(age_seconds)}s)")
                continue

            hourly_forecast = int(round(pred_val * 4.0))
            prev = selected.get(route_id)
            # Deterministic selection: prefer shortest horizon (15m > 30m > 60m), then newest timestamp
            if prev is None or (horizon_min, -gen_dt.timestamp()) < (prev[2], -prev[3]):
                selected[route_id] = (hourly_forecast, source_provenance, horizon_min, gen_dt.timestamp())

        cleaned = {rid: (vals[0], vals[1], vals[2]) for rid, vals in selected.items()}
        return cleaned, rejections

    def optimize_from_records(
        self,
        vehicles: list[VehicleDB],
        routes: list[RouteDB],
        demands: dict[str, DemandDB],
        is_peak: bool = True,
        forecasts: Sequence[DemandForecastInput | dict[str, Any]] | None = None,
        max_forecast_age_seconds: int = DEFAULT_MAX_FORECAST_AGE_SECONDS,
        now_utc: datetime | None = None,
    ) -> OptimizationResult:
        """Pure optimization logic operating on explicit DB records for testability."""
        eligible_vehicles = [
            v for v in vehicles
            if v.status != "MAINTENANCE" and getattr(v, "capacity", 0) > 0
        ]
        ineligible_count = len(vehicles) - len(eligible_vehicles)

        monitored_routes = [
            r for r in routes
            if r.route_id in demands or any(v.route_id == r.route_id for v in eligible_vehicles)
        ]

        if not monitored_routes:
            return OptimizationResult(
                before_avg_waiting_time_min=0.0,
                after_avg_waiting_time_min=0.0,
                improvement_pct=0.0,
                total_emissions_saved_kg=0.0,
                allocations=[],
                explanations=["NO_ROUTES_AVAILABLE: No monitored corridors or demand records found."],
                data_source="SIMULATED",
                timestamp=get_current_iso_time(),
            )

        # Validate optional ML demand forecasts
        monitored_route_ids = {r.route_id for r in monitored_routes}
        ref_now = now_utc or datetime.now(timezone.utc)
        valid_forecasts, forecast_rejections = self._validate_forecasts(
            forecasts=forecasts,
            monitored_route_ids=monitored_route_ids,
            max_age_seconds=max_forecast_age_seconds,
            now_utc=ref_now,
        )

        # Compute route-level demand (missing demand defaults to 0, never fabricated)
        effective_demands: dict[str, int] = {}
        forecast_applied_routes: list[str] = []
        for r in monitored_routes:
            if r.route_id in valid_forecasts:
                effective_demands[r.route_id] = valid_forecasts[r.route_id][0]
                forecast_applied_routes.append(r.route_id)
                continue
            d = demands.get(r.route_id)
            if d is None:
                effective_demands[r.route_id] = 0
            else:
                is_sim = bool(getattr(d, "is_simulated", True)) or getattr(d, "source_type", "SIMULATED") == "SIMULATED"
                base = max(0, int(d.hourly_passenger_demand))
                effective_demands[r.route_id] = int(round(base * (1.0 if is_peak else 0.7))) if is_sim else base

        demand_forecast_used = len(forecast_applied_routes) > 0

        # Baseline: currently active (non-IDLE) eligible vehicles on each route
        baseline_map: dict[str, list[VehicleDB]] = {r.route_id: [] for r in monitored_routes}
        reserve_pool: list[VehicleDB] = []
        for v in eligible_vehicles:
            if v.status != "IDLE" and v.route_id in baseline_map:
                baseline_map[v.route_id].append(v)
            else:
                reserve_pool.append(v)

        # Start optimized map from current active assignments (minimizes unnecessary moves)
        opt_map: dict[str, list[VehicleDB]] = {
            rid: list(vlist) for rid, vlist in baseline_map.items()
        }
        redeployment_notes: list[str] = []

        def route_deficit(route: RouteDB) -> float:
            cap = _hourly_capacity(opt_map[route.route_id], route.base_cycle_time_min)
            return max(0.0, effective_demands[route.route_id] - cap)

        # Step 1: Assign reserve/IDLE vehicles to routes with highest unallocated demand
        reserve_pool.sort(key=lambda v: v.capacity, reverse=True)
        for v in list(reserve_pool):
            deficits = [(route_deficit(r), effective_demands[r.route_id], r) for r in monitored_routes]
            deficits.sort(key=lambda item: (item[0], item[1]), reverse=True)
            best_deficit, _, target_route = deficits[0]
            if best_deficit > 0:
                opt_map[target_route.route_id].append(v)
                reserve_pool.remove(v)
                redeployment_notes.append(
                    f"Assigned {v.vehicle_id} (cap {v.capacity}, {v.status}) to {target_route.route_id} "
                    f"to cover {int(round(best_deficit))} unserved passengers/hr."
                )
            elif v.route_id in opt_map and effective_demands[v.route_id] > 0:
                # Keep idle vehicle on its home route only if no other route has deficit and home has demand
                continue

        # Step 2: Only if deficits remain, redeploy surplus vehicles from underutilized routes
        for target_route in sorted(monitored_routes, key=lambda r: route_deficit(r), reverse=True):
            while route_deficit(target_route) > 0:
                donor_found = None
                for donor_route in monitored_routes:
                    if donor_route.route_id == target_route.route_id:
                        continue
                    donor_list = opt_map[donor_route.route_id]
                    if len(donor_list) <= 1:
                        continue
                    # Pick smallest vehicle whose removal keeps donor above its demand
                    for candidate in sorted(donor_list, key=lambda v: v.capacity):
                        remaining = [x for x in donor_list if x.vehicle_id != candidate.vehicle_id]
                        if _hourly_capacity(remaining, donor_route.base_cycle_time_min) >= effective_demands[donor_route.route_id]:
                            donor_found = (donor_route, candidate)
                            break
                    if donor_found:
                        break
                if not donor_found:
                    break
                donor_route, candidate = donor_found
                opt_map[donor_route.route_id].remove(candidate)
                opt_map[target_route.route_id].append(candidate)
                redeployment_notes.append(
                    f"Redeployed surplus {candidate.vehicle_id} from {donor_route.route_id} "
                    f"to {target_route.route_id} while keeping {donor_route.route_id} above demand."
                )

        # Compute before vs after metrics honestly
        before_waits: list[float] = []
        after_waits: list[float] = []
        before_served = 0
        after_served = 0
        allocations: list[AllocationPlan] = []
        infeasible_routes: list[str] = []

        for r in monitored_routes:
            demand = effective_demands[r.route_id]
            before_vehicles = baseline_map[r.route_id]
            after_vehicles = opt_map[r.route_id]

            before_cap = _hourly_capacity(before_vehicles, r.base_cycle_time_min)
            after_cap = _hourly_capacity(after_vehicles, r.base_cycle_time_min)
            before_served += min(demand, int(round(before_cap)))
            after_served += min(demand, int(round(after_cap)))

            before_waits.append(_avg_wait_min(len(before_vehicles), r.base_cycle_time_min))
            opt_wait = _avg_wait_min(len(after_vehicles), r.base_cycle_time_min)
            after_waits.append(opt_wait)

            curr_headway = r.base_cycle_time_min / len(before_vehicles) if before_vehicles else r.base_cycle_time_min * 1.5
            opt_headway = r.base_cycle_time_min / len(after_vehicles) if after_vehicles else r.base_cycle_time_min * 1.5

            unallocated = max(0, int(round(demand - after_cap)))
            if unallocated > 0:
                infeasible_routes.append(f"{r.route_id} ({unallocated} unserved)")

            utilization = min(100.0, round((demand / after_cap) * 100.0, 1)) if after_cap > 0 else (100.0 if demand > 0 else 0.0)

            allocations.append(
                AllocationPlan(
                    route_id=r.route_id,
                    assigned_vehicle_ids=[v.vehicle_id for v in after_vehicles],
                    current_headway_min=round(curr_headway, 1),
                    optimized_headway_min=round(opt_headway, 1),
                    passenger_demand=demand,
                    unallocated_demand=unallocated,
                    expected_utilization_pct=utilization,
                    estimated_waiting_time_min=round(opt_wait, 1),
                )
            )

        before_avg_wait = sum(before_waits) / max(len(before_waits), 1)
        after_avg_wait = sum(after_waits) / max(len(after_waits), 1)
        if before_avg_wait > after_avg_wait and before_avg_wait > 0:
            improvement = round(((before_avg_wait - after_avg_wait) / before_avg_wait) * 100.0, 1)
        else:
            improvement = 0.0

        additional_served = max(0, after_served - before_served)
        emissions_saved = round(additional_served * 0.18, 1) if additional_served > 0 else 0.0

        explanations: list[str] = [
            f"RULE-BASED ALLOCATOR (OR-Tools solver not yet integrated): Evaluated {len(eligible_vehicles)} eligible vehicles ({ineligible_count} excluded for maintenance/zero capacity) across {len(monitored_routes)} corridors.",
        ]
        if demand_forecast_used:
            provs = sorted({valid_forecasts[rid][1] for rid in forecast_applied_routes})
            explanations.append(
                f"FORECAST_INPUT_APPLIED: Used validated ML demand forecasts for {', '.join(sorted(forecast_applied_routes))} "
                f"(15-min predictions scaled x4 to hourly demand; provenance={','.join(provs)})."
            )
        if forecast_rejections:
            explanations.append(
                f"FORECAST_FALLBACK: Ignored {len(forecast_rejections)} invalid/stale/unavailable forecast(s) ({', '.join(forecast_rejections[:3])}); retained deterministic baseline demand."
            )
        if not eligible_vehicles:
            explanations.append("NO_ELIGIBLE_VEHICLES: All vehicles are unavailable or in maintenance.")
        if redeployment_notes:
            explanations.extend(redeployment_notes)
        else:
            explanations.append("NO_REDEPLOYMENT_NEEDED: Current eligible vehicle allocation already satisfies constraints or no reserve capacity exists.")
        if infeasible_routes:
            explanations.append(
                "INFEASIBLE_CAPACITY: Available fleet capacity cannot serve full demand on " + ", ".join(infeasible_routes) + "."
            )
        if additional_served > 0:
            explanations.append(
                f"ESTIMATED_MODE_SHIFT: +{additional_served} passengers/hr served under simulated capacity; estimated CO2 reduction {emissions_saved} kg/hr (0.18 kg/pax assumption)."
            )

        return OptimizationResult(
            before_avg_waiting_time_min=round(before_avg_wait, 1),
            after_avg_waiting_time_min=round(after_avg_wait, 1),
            improvement_pct=improvement,
            total_emissions_saved_kg=emissions_saved,
            allocations=allocations,
            explanations=explanations,
            current_allocation={rid: [v.vehicle_id for v in vlist] for rid, vlist in baseline_map.items()},
            recommended_allocation={a.route_id: list(a.assigned_vehicle_ids) for a in allocations},
            constraints=[
                "Eligible vehicles only (status != MAINTENANCE, capacity > 0)",
                "Hourly route capacity = sum(capacity * (60 / base_cycle_time_min))",
                "Minimal redeployment: active units retained unless surplus covers deficit",
            ],
            objective_value=round(after_avg_wait, 2),
            optimization_status=(
                "NO_ELIGIBLE_VEHICLES"
                if not eligible_vehicles
                else "INFEASIBLE_CAPACITY"
                if infeasible_routes
                else "FEASIBLE"
            ),
            demand_forecast_used=demand_forecast_used,
            data_source="SIMULATED",
            timestamp=get_current_iso_time(),
        )

    def apply_plan(self, plan: OptimizationResult):
        """Applies recommended assignments to eligible (non-maintenance) vehicles only."""
        session = SessionLocal()
        try:
            for alloc in plan.allocations:
                for v_id in alloc.assigned_vehicle_ids:
                    row = session.query(VehicleDB).filter(VehicleDB.vehicle_id == v_id).first()
                    if row and row.status != "MAINTENANCE":
                        row.route_id = alloc.route_id
                        row.status = "IN_TRANSIT"
                        row.last_updated = get_current_iso_time()
            session.commit()
        finally:
            session.close()


optimizer = FleetOptimizer()
