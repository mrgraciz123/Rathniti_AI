"""
Availability Engine for Multimodal Journey Intelligence.

Evaluates route/trip availability using live or simulated vehicle status,
deterministic scenario fixtures, and strict provenance rules.
Never treats UNKNOWN as AVAILABLE.
"""

from dataclasses import dataclass
from typing import Dict, Optional

from backend.database import SessionLocal, VehicleDB
from backend.routing.models import AvailabilityState
from backend.runtime_config import is_production


@dataclass
class RouteAvailability:
    route_id: str
    availability: AvailabilityState
    delay_seconds: int = 0
    vehicle_id: Optional[str] = None
    reason: str = ""
    provenance: str = "SIMULATED"


class AvailabilityEvaluator:
    """Computes availability and delay adjustments per route/trip."""

    def evaluate_network_availability(
        self,
        route_ids: list[str],
        scenario: str = "normal",
    ) -> Dict[str, RouteAvailability]:
        session = SessionLocal()
        try:
            vehicles = session.query(VehicleDB).all()
        finally:
            session.close()

        by_route: Dict[str, list[VehicleDB]] = {}
        for v in vehicles:
            by_route.setdefault(v.route_id, []).append(v)

        result: Dict[str, RouteAvailability] = {}
        prod = is_production()

        for rid in route_ids:
            # Simulated Metro corridor availability
            if rid.startswith("METRO-"):
                if prod:
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="UNKNOWN",
                        delay_seconds=0,
                        reason="No live Metro telemetry feed connected in production.",
                        provenance="UNAVAILABLE",
                    )
                elif scenario == "service_disruption" and rid == "METRO-LKO-NS":
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="DELAYED",
                        delay_seconds=600,
                        reason="Simulated Metro corridor headway delay (+10 min).",
                        provenance="SIMULATED",
                    )
                else:
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="AVAILABLE",
                        delay_seconds=0,
                        reason="Simulated Metro schedule active.",
                        provenance="SIMULATED",
                    )
                continue

            vlist = by_route.get(rid, [])
            if prod:
                verified_active = [
                    v for v in vlist
                    if not v.is_simulated and v.data_quality == "VERIFIED" and v.status != "MAINTENANCE"
                ]
                if not verified_active:
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="UNKNOWN",
                        delay_seconds=0,
                        reason="No verified live telemetry for this corridor.",
                        provenance="UNAVAILABLE",
                    )
                    continue
                v = verified_active[0]
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="AVAILABLE" if v.status == "IN_TRANSIT" else "DELAYED",
                    delay_seconds=0 if v.status == "IN_TRANSIT" else 300,
                    vehicle_id=v.vehicle_id,
                    reason=f"Verified vehicle {v.vehicle_id} ({v.status}).",
                    provenance=v.source_type,
                )
                continue

            # Deterministic demo/testing scenario fixtures
            active_sim = [v for v in vlist if v.status != "MAINTENANCE"]
            primary_vid = active_sim[0].vehicle_id if active_sim else None

            if scenario == "bus_delay" and rid in {"ROUTE-LKO-101", "LCTSL-101"}:
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="DELAYED",
                    delay_seconds=720,  # +12 min delay
                    vehicle_id=primary_vid,
                    reason=f"Simulated +12 min congestion delay on {rid}.",
                    provenance="SIMULATED",
                )
            elif scenario == "missed_transfer" and rid == "ROUTE-LKO-101":
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="DELAYED",
                    delay_seconds=900,  # +15 min delay causing missed connection
                    vehicle_id=primary_vid,
                    reason=f"Simulated +15 min delay on {rid} threatening transfer.",
                    provenance="SIMULATED",
                )
            elif scenario == "service_disruption" and rid == "ROUTE-LKO-101":
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="UNAVAILABLE",
                    delay_seconds=0,
                    vehicle_id=primary_vid,
                    reason=f"Simulated service disruption on {rid}.",
                    provenance="SIMULATED",
                )
            elif scenario == "alternative_boarding" and rid == "LCTSL-101":
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="UNAVAILABLE",
                    delay_seconds=0,
                    vehicle_id=primary_vid,
                    reason="Primary corridor boarding stop temporarily unserved in scenario.",
                    provenance="SIMULATED",
                )
            elif scenario == "high_demand" and rid in {"ROUTE-LKO-101", "LCTSL-101"}:
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="LIMITED_CAPACITY",
                    delay_seconds=180,
                    vehicle_id=primary_vid,
                    reason=f"Simulated peak crowding on {rid} (+3 min boarding delay).",
                    provenance="SIMULATED",
                )
            elif not vlist:
                # Scheduled fixture route without assigned simulated vehicle
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="AVAILABLE",
                    delay_seconds=0,
                    reason="Scheduled fixture service.",
                    provenance="SIMULATED",
                )
            elif not active_sim:
                result[rid] = RouteAvailability(
                    route_id=rid,
                    availability="UNAVAILABLE",
                    delay_seconds=0,
                    reason="All assigned vehicles in maintenance.",
                    provenance="SIMULATED",
                )
            else:
                in_transit = [v for v in active_sim if v.status == "IN_TRANSIT"]
                if in_transit:
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="AVAILABLE",
                        delay_seconds=0,
                        vehicle_id=in_transit[0].vehicle_id,
                        reason=f"Simulated unit {in_transit[0].vehicle_id} in transit.",
                        provenance="SIMULATED",
                    )
                else:
                    result[rid] = RouteAvailability(
                        route_id=rid,
                        availability="DELAYED",
                        delay_seconds=300,
                        vehicle_id=active_sim[0].vehicle_id,
                        reason=f"Simulated unit {active_sim[0].vehicle_id} is {active_sim[0].status}.",
                        provenance="SIMULATED",
                    )

        return result


availability_evaluator = AvailabilityEvaluator()
