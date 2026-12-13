"""
Transparent Environmental Impact & Traffic-Avoidance Estimation Service (Harit Safar + Sanchaalan).

All outputs are explicitly labeled ESTIMATED (and SIMULATED when driven by demo fixtures).
No measured traffic-count congestion claims or fabricated telemetry are produced.
Missing emission factors fail closed with availability='UNAVAILABLE'.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence
from pydantic import BaseModel, Field

from backend.database import SessionLocal, DemandDB, RouteDB
from backend.routing.models import JourneyLeg, ProvenanceLabel
from backend.routing.network_loader import haversine_m, load_transit_network
from backend.runtime_config import is_production


# Documented, configurable emission factors in grams CO2e per passenger-km (g/pkm).
DEFAULT_EMISSION_FACTORS_G_PER_PKM: Dict[str, float] = {
    "BUS": 68.0,          # Urban diesel/CNG bus fleet average (~30 pax assumed occupancy)
    "METRO": 28.0,        # Electric metro rail traction grid-average intensity
    "WALK": 0.0,          # Zero tailpipe / traction emissions
    "PRIVATE_CAR": 142.0, # Equivalent urban passenger car baseline (~1.3 pax/vehicle)
}

DEFAULT_OCCUPANCY_ASSUMPTIONS: Dict[str, float] = {
    "PRIVATE_CAR": 1.3,
    "BUS": 30.0,
    "METRO": 180.0,
}

EMISSION_FACTOR_SOURCES: Dict[str, str] = {
    "BUS": "India Specific Transport Emission Factors / WRI India (2015) Urban Bus TTW benchmark (68 g CO2e/pkm at 30 pax assumed occupancy)",
    "METRO": "CEA CO2 Baseline Database v19.0 (2023) grid electricity Scope-2 traction benchmark (28 g CO2e/pkm at 180 pax assumed occupancy)",
    "WALK": "Zero direct tailpipe or traction emissions (0 g CO2e/pkm)",
    "PRIVATE_CAR": "WRI India (2015) / MoRTH Urban Passenger Car TTW baseline (142 g CO2e/pkm at 1.3 pax/vehicle assumed occupancy)",
}

SYSTEM_BOUNDARY_NOTE = (
    "Tank-to-Wheel (TTW) tailpipe boundary for Bus and Private Car; Scope-2 operational grid-electricity "
    "boundary for Electric Metro; upstream Well-to-Tank (WTT) refining/transmission losses excluded."
)


class JourneySustainabilityImpact(BaseModel):
    availability: str = "AVAILABLE"  # "AVAILABLE" | "UNAVAILABLE"
    is_estimated: bool = True
    bus_distance_km: float = 0.0
    metro_distance_km: float = 0.0
    walking_distance_km: float = 0.0
    public_transit_distance_km: float = 0.0
    total_distance_km: float = 0.0
    public_transport_co2_kg: Optional[float] = None
    baseline_private_co2_kg: Optional[float] = None
    co2_saved_kg: Optional[float] = None
    estimated_private_trips_avoided: Optional[float] = None
    estimated_vkt_avoided_km: Optional[float] = None
    avoided_trips_status: str = "AVAILABLE"  # "AVAILABLE" | "UNAVAILABLE"
    green_mobility_score: Optional[int] = None
    system_boundary: str = SYSTEM_BOUNDARY_NOTE
    emission_factors_g_per_pkm: Dict[str, float] = Field(default_factory=dict)
    occupancy_assumptions: Dict[str, float] = Field(default_factory=dict)
    assumptions_summary: str = ""
    message: str = ""


class RouteSustainabilitySummary(BaseModel):
    route_id: str
    route_name: str
    mode: str
    hourly_passengers: int
    avg_trip_km: float
    public_co2_kg_hr: float
    baseline_private_co2_kg_hr: float
    co2_saved_kg_hr: float
    estimated_private_trips_avoided_hr: float
    provenance: ProvenanceLabel = "SIMULATED"


class NetworkSustainabilityOverview(BaseModel):
    availability: str = "AVAILABLE"
    provenance: ProvenanceLabel = "SIMULATED"
    is_estimated: bool = True
    total_public_co2_kg_hr: Optional[float] = None
    total_baseline_co2_kg_hr: Optional[float] = None
    total_co2_saved_kg_hr: Optional[float] = None
    bus_passenger_trips_hr: int = 0
    metro_passenger_trips_hr: int = 0
    walking_contribution_km_hr: float = 0.0
    estimated_private_trips_avoided_hr: Optional[float] = None
    estimated_vkt_avoided_km_hr: Optional[float] = None
    mode_distribution: Dict[str, float] = Field(default_factory=dict)
    route_comparisons: List[RouteSustainabilitySummary] = Field(default_factory=list)
    emission_factors_g_per_pkm: Dict[str, float] = Field(default_factory=dict)
    occupancy_assumptions: Dict[str, float] = Field(default_factory=dict)
    system_boundary: str = SYSTEM_BOUNDARY_NOTE
    hourly_derivation_formula: str = (
        "sum_over_simulated_corridors(hourly_pax * avg_trip_km * (142 - mode_factor_g_per_pkm) / 1000)"
    )
    disclaimers: List[str] = Field(default_factory=list)
    message: str = ""


def _leg_distance_km(leg: JourneyLeg) -> float:
    if leg.distance_meters and leg.distance_meters > 0:
        return leg.distance_meters / 1000.0
    if leg.mode == "WALK":
        return 0.0
    d_m = haversine_m(
        leg.boarding_stop.latitude,
        leg.boarding_stop.longitude,
        leg.alighting_stop.latitude,
        leg.alighting_stop.longitude,
    )
    return max(0.0, d_m / 1000.0)


def compute_journey_sustainability(
    legs: Sequence[JourneyLeg],
    emission_factors: Optional[Dict[str, float]] = None,
    occupancy_assumptions: Optional[Dict[str, float]] = None,
) -> JourneySustainabilityImpact:
    """
    Computes per-journey CO2e, baseline private-car CO2e, savings, walking contribution,
    estimated private vehicle trips avoided, and Green Mobility Score (0-100).
    Sums each physical leg exactly once to prevent double-counting across transfers.
    Returns availability='UNAVAILABLE' if any required emission factor is missing.
    """
    factors = DEFAULT_EMISSION_FACTORS_G_PER_PKM if emission_factors is None else emission_factors
    occ = DEFAULT_OCCUPANCY_ASSUMPTIONS if occupancy_assumptions is None else occupancy_assumptions

    required_keys = ("BUS", "METRO", "WALK", "PRIVATE_CAR")
    missing = [k for k in required_keys if k not in factors or factors[k] is None or factors[k] < 0]
    car_occ = occ.get("PRIVATE_CAR")
    if missing or car_occ is None or car_occ <= 0:
        return JourneySustainabilityImpact(
            availability="UNAVAILABLE",
            is_estimated=True,
            message=f"Emission factor(s) or occupancy unavailable: {', '.join(missing) or 'PRIVATE_CAR occupancy'}.",
        )

    bus_km = 0.0
    metro_km = 0.0
    walk_km = 0.0
    for leg in legs:
        km = _leg_distance_km(leg)
        if leg.mode == "BUS":
            bus_km += km
        elif leg.mode == "METRO":
            metro_km += km
        elif leg.mode == "WALK":
            walk_km += km

    transit_km = bus_km + metro_km
    total_km = transit_km + walk_km

    public_co2_kg = ((bus_km * factors["BUS"]) + (metro_km * factors["METRO"]) + (walk_km * factors["WALK"])) / 1000.0

    # Zero-distance (same-stop) journey: 0 emissions, avoided-trip attribution UNAVAILABLE
    if total_km <= 0:
        return JourneySustainabilityImpact(
            availability="AVAILABLE",
            is_estimated=True,
            bus_distance_km=0.0,
            metro_distance_km=0.0,
            walking_distance_km=0.0,
            public_transit_distance_km=0.0,
            total_distance_km=0.0,
            public_transport_co2_kg=0.0,
            baseline_private_co2_kg=0.0,
            co2_saved_kg=0.0,
            estimated_private_trips_avoided=None,
            estimated_vkt_avoided_km=None,
            avoided_trips_status="UNAVAILABLE",
            green_mobility_score=0,
            system_boundary=SYSTEM_BOUNDARY_NOTE,
            emission_factors_g_per_pkm={k: factors[k] for k in required_keys},
            occupancy_assumptions=dict(occ),
            assumptions_summary="Zero-distance journey; no transit emissions or avoided car trips attributed.",
            message="Zero-distance journey.",
        )

    # Walking-only journey (no motorized transit leg): fail closed on avoided-car attribution
    if transit_km <= 0:
        return JourneySustainabilityImpact(
            availability="AVAILABLE",
            is_estimated=True,
            bus_distance_km=0.0,
            metro_distance_km=0.0,
            walking_distance_km=round(walk_km, 2),
            public_transit_distance_km=0.0,
            total_distance_km=round(total_km, 2),
            public_transport_co2_kg=0.0,
            baseline_private_co2_kg=None,
            co2_saved_kg=None,
            estimated_private_trips_avoided=None,
            estimated_vkt_avoided_km=None,
            avoided_trips_status="UNAVAILABLE",
            green_mobility_score=None,
            system_boundary=SYSTEM_BOUNDARY_NOTE,
            emission_factors_g_per_pkm={k: factors[k] for k in required_keys},
            occupancy_assumptions=dict(occ),
            assumptions_summary=(
                "Walking-only trip: 0 g direct CO2e. Private-car trip avoidance is UNAVAILABLE "
                "without mode-choice survey evidence."
            ),
            message="Walking-only journey; avoided private-car trip attribution is UNAVAILABLE.",
        )

    baseline_co2_kg = (total_km * factors["PRIVATE_CAR"]) / 1000.0
    saved_co2_kg = baseline_co2_kg - public_co2_kg

    trips_avoided = round(1.0 / car_occ, 2)
    vkt_avoided = round(transit_km / car_occ, 2)

    co2_ratio = max(0.0, min(1.0, saved_co2_kg / max(baseline_co2_kg, 1e-6)))
    walk_share = min(1.0, walk_km / total_km)
    low_emission_share = min(1.0, (metro_km + walk_km) / total_km)
    score = int(min(100, round(co2_ratio * 60.0 + walk_share * 20.0 + low_emission_share * 20.0)))

    return JourneySustainabilityImpact(
        availability="AVAILABLE",
        is_estimated=True,
        bus_distance_km=round(bus_km, 2),
        metro_distance_km=round(metro_km, 2),
        walking_distance_km=round(walk_km, 2),
        public_transit_distance_km=round(transit_km, 2),
        total_distance_km=round(total_km, 2),
        public_transport_co2_kg=round(public_co2_kg, 3),
        baseline_private_co2_kg=round(baseline_co2_kg, 3),
        co2_saved_kg=round(saved_co2_kg, 3),
        estimated_private_trips_avoided=trips_avoided,
        estimated_vkt_avoided_km=vkt_avoided,
        avoided_trips_status="AVAILABLE",
        green_mobility_score=score,
        system_boundary=SYSTEM_BOUNDARY_NOTE,
        emission_factors_g_per_pkm={k: factors[k] for k in required_keys},
        occupancy_assumptions=dict(occ),
        assumptions_summary=(
            f"ESTIMATED (TTW Bus/Car, Scope-2 Metro): {factors['BUS']:g} g/pkm Bus, {factors['METRO']:g} g/pkm Metro "
            f"vs {factors['PRIVATE_CAR']:g} g/pkm Private Car ({car_occ:g} pax/veh). No double-counting across transfers."
        ),
        message="Estimated journey emissions computed from leg distances and configured emission factors.",
    )


def compute_network_sustainability_overview(
    is_peak: bool = True,
    emission_factors: Optional[Dict[str, float]] = None,
) -> NetworkSustainabilityOverview:
    """
    Aggregates corridor-level estimated CO2e, mode split, and private vehicle trips potentially avoided.
    Fail-closed in production when verified demand/schedule records are absent.
    """
    factors = DEFAULT_EMISSION_FACTORS_G_PER_PKM if emission_factors is None else emission_factors
    required_keys = ("BUS", "METRO", "WALK", "PRIVATE_CAR")
    if any(k not in factors or factors[k] is None or factors[k] < 0 for k in required_keys):
        return NetworkSustainabilityOverview(
            availability="UNAVAILABLE",
            provenance="UNAVAILABLE",
            message="Required emission factors are missing or invalid.",
        )

    if is_production():
        return NetworkSustainabilityOverview(
            availability="UNAVAILABLE",
            provenance="UNAVAILABLE",
            message="Verified ridership and timetable telemetry are not connected in production mode.",
            disclaimers=["Production mode fails closed; simulated network totals are excluded."],
        )

    net = load_transit_network()
    session = SessionLocal()
    try:
        routes = {r.route_id: r for r in session.query(RouteDB).all()}
        demands = {d.route_id: d for d in session.query(DemandDB).all()}
    finally:
        session.close()

    if not routes and not net.routes:
        return NetworkSustainabilityOverview(
            availability="UNAVAILABLE",
            provenance="UNAVAILABLE",
            message="No transit routes available to model sustainability impact.",
        )

    car_occ = DEFAULT_OCCUPANCY_ASSUMPTIONS["PRIVATE_CAR"]
    comparisons: List[RouteSustainabilitySummary] = []
    bus_trips = 0
    metro_trips = 0
    total_pub_co2 = 0.0
    total_base_co2 = 0.0
    total_vkt_avoided = 0.0

    for rid, r in routes.items():
        d = demands.get(rid)
        base_demand = int(d.hourly_passenger_demand) if d else 0
        pax = int(round(base_demand * (1.0 if is_peak else 0.7)))
        avg_km = round(max(3.5, min(14.0, (getattr(r, "distance_km", 10.0) or 10.0) * 0.55)), 2)
        pub_co2 = (pax * avg_km * factors["BUS"]) / 1000.0
        base_co2 = (pax * avg_km * factors["PRIVATE_CAR"]) / 1000.0
        saved = base_co2 - pub_co2
        trips_av = pax / car_occ

        bus_trips += pax
        total_pub_co2 += pub_co2
        total_base_co2 += base_co2
        total_vkt_avoided += (pax * avg_km) / car_occ

        comparisons.append(
            RouteSustainabilitySummary(
                route_id=rid,
                route_name=r.name,
                mode="BUS",
                hourly_passengers=pax,
                avg_trip_km=avg_km,
                public_co2_kg_hr=round(pub_co2, 2),
                baseline_private_co2_kg_hr=round(base_co2, 2),
                co2_saved_kg_hr=round(saved, 2),
                estimated_private_trips_avoided_hr=round(trips_av, 1),
                provenance="SIMULATED",
            )
        )

    # Include Simulated Lucknow Metro North-South corridor contribution in demo mode
    if "METRO-LKO-NS" in net.routes:
        metro_pax = 280 if is_peak else 170
        metro_avg_km = 7.2
        m_pub = (metro_pax * metro_avg_km * factors["METRO"]) / 1000.0
        m_base = (metro_pax * metro_avg_km * factors["PRIVATE_CAR"]) / 1000.0
        metro_trips += metro_pax
        total_pub_co2 += m_pub
        total_base_co2 += m_base
        total_vkt_avoided += (metro_pax * metro_avg_km) / car_occ
        comparisons.append(
            RouteSustainabilitySummary(
                route_id="METRO-LKO-NS",
                route_name=net.routes["METRO-LKO-NS"].route_name,
                mode="METRO",
                hourly_passengers=metro_pax,
                avg_trip_km=metro_avg_km,
                public_co2_kg_hr=round(m_pub, 2),
                baseline_private_co2_kg_hr=round(m_base, 2),
                co2_saved_kg_hr=round(m_base - m_pub, 2),
                estimated_private_trips_avoided_hr=round(metro_pax / car_occ, 1),
                provenance="SIMULATED",
            )
        )

    total_pax = bus_trips + metro_trips
    # Assumed average first/last-mile walking access of 0.45 km per multimodal passenger trip (ESTIMATED)
    walk_km_hr = round(total_pax * 0.45, 1)
    total_trips_avoided = round(total_pax / car_occ, 1)

    return NetworkSustainabilityOverview(
        availability="AVAILABLE",
        provenance="SIMULATED",
        is_estimated=True,
        total_public_co2_kg_hr=round(total_pub_co2, 2),
        total_baseline_co2_kg_hr=round(total_base_co2, 2),
        total_co2_saved_kg_hr=round(total_base_co2 - total_pub_co2, 2),
        bus_passenger_trips_hr=bus_trips,
        metro_passenger_trips_hr=metro_trips,
        walking_contribution_km_hr=walk_km_hr,
        estimated_private_trips_avoided_hr=total_trips_avoided,
        estimated_vkt_avoided_km_hr=round(total_vkt_avoided, 1),
        mode_distribution={
            "BUS_PCT": round((bus_trips / total_pax) * 100.0, 1) if total_pax > 0 else 0.0,
            "METRO_PCT": round((metro_trips / total_pax) * 100.0, 1) if total_pax > 0 else 0.0,
        },
        route_comparisons=comparisons,
        emission_factors_g_per_pkm={k: factors[k] for k in required_keys},
        occupancy_assumptions=dict(DEFAULT_OCCUPANCY_ASSUMPTIONS),
        disclaimers=[
            "All passenger volumes, emissions, and avoided-trip counts are SIMULATED / ESTIMATED.",
            "Does not claim measured traffic-count or congestion reduction.",
            "First/last-mile walking contribution assumes 0.45 km/passenger unless an OSM pedestrian survey is provided.",
        ],
        message="Estimated network sustainability overview computed from simulated corridor demand.",
    )
