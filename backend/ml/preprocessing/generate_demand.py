"""
Day 2 — Reproducible Synthetic Passenger Demand Generator for Rathniti ML v1.0.

Reads routes, stops, trips, and stop_times via load_gtfs, builds configurable
stop-level demand profiles, and generates 15-minute interval arrivals,
boardings, alightings, and conserved passenger_load records.

All generated records are explicitly labelled provenance="SIMULATED" and must
never be represented as observed LCTSL passenger counts.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.ml.preprocessing.load_gtfs import (
    DEFAULT_GTFS_DIR,
    DEV_FIXTURE_DIR,
    export_dev_gtfs_fixture,
    load_gtfs,
)

OUTPUT_DIR = ML_DIR / "data" / "synthetic_demand"
DEFAULT_CSV_PATH = OUTPUT_DIR / "synthetic_demand_15min.csv"
ASSUMPTIONS_PATH = OUTPUT_DIR / "generation_assumptions.json"


@dataclass(frozen=True)
class StopDemandProfile:
    stop_id: str
    stop_name: str
    archetype: str  # "HUB" | "COMMERCIAL" | "RESIDENTIAL"
    base_rate_15m: float
    morning_boarding_bias: float
    evening_alighting_bias: float
    alighting_fraction: float


@dataclass(frozen=True)
class DemandScenarioConfig:
    start_date: str = "2026-09-01"
    num_days: int = 30
    start_hour: int = 6
    end_hour: int = 21  # inclusive -> 06:00 through 21:45 (64 intervals/day)
    seed: int = 42
    weekend_multiplier: float = 0.72
    holiday_multiplier: float = 0.55
    holiday_dates: tuple[str, ...] = ("2026-09-14", "2026-09-25")
    special_event_dates: tuple[str, ...] = ("2026-09-19",)
    special_event_multiplier: float = 1.60


def build_stop_profiles(stops_df: pd.DataFrame) -> dict[str, StopDemandProfile]:
    """Assign deterministic, configurable demand archetypes from stop metadata."""
    profiles: dict[str, StopDemandProfile] = {}
    for _, row in stops_df.iterrows():
        stop_id = str(row["stop_id"])
        name = str(row["stop_name"])
        lower = name.lower()
        if any(k in lower for k in ("charbagh", "hazratganj", "alambagh", "gomti nagar", "munshi pulia")):
            profiles[stop_id] = StopDemandProfile(
                stop_id=stop_id,
                stop_name=name,
                archetype="HUB",
                base_rate_15m=7.5,
                morning_boarding_bias=1.15,
                evening_alighting_bias=1.15,
                alighting_fraction=0.35,
            )
        elif any(k in lower for k in ("hospital", "university", "college", "polytechnic", "stadium", "chowk", "chauraha")):
            profiles[stop_id] = StopDemandProfile(
                stop_id=stop_id,
                stop_name=name,
                archetype="COMMERCIAL",
                base_rate_15m=5.0,
                morning_boarding_bias=0.90,
                evening_alighting_bias=0.95,
                alighting_fraction=0.45,
            )
        else:
            profiles[stop_id] = StopDemandProfile(
                stop_id=stop_id,
                stop_name=name,
                archetype="RESIDENTIAL",
                base_rate_15m=3.4,
                morning_boarding_bias=1.25,
                evening_alighting_bias=1.20,
                alighting_fraction=0.30,
            )
    return profiles


def _time_of_day_multiplier(hour: int, minute: int) -> tuple[float, int]:
    """Smooth bimodal commute curve with morning (~08:45) and evening (~18:00) peaks."""
    t_hr = hour + minute / 60.0
    morning_peak = 1.35 * math.exp(-((t_hr - 8.75) ** 2) / (2 * 1.35**2))
    evening_peak = 1.45 * math.exp(-((t_hr - 18.0) ** 2) / (2 * 1.45**2))
    midday_base = 0.70 + 0.25 * math.exp(-((t_hr - 13.5) ** 2) / (2 * 2.5**2))
    is_peak = int((8 <= hour <= 10) or (17 <= hour <= 19))
    return midday_base + morning_peak + evening_peak, is_peak


def _compute_route_stop_sequences_and_headways(
    trips_df: pd.DataFrame, stop_times_df: pd.DataFrame
) -> tuple[dict[str, list[str]], dict[tuple[str, int], float]]:
    """Extract ordered stop sequence per route and scheduled headway per (route_id, hour)."""
    merged = stop_times_df.merge(trips_df[["trip_id", "route_id"]], on="trip_id", how="inner")

    # Representative stop order per route (longest trip)
    trip_lengths = merged.groupby(["route_id", "trip_id"]).size().reset_index(name="cnt")
    rep_trips = trip_lengths.sort_values("cnt", ascending=False).drop_duplicates("route_id")

    route_stops: dict[str, list[str]] = {}
    for _, row in rep_trips.iterrows():
        r_id = str(row["route_id"])
        t_id = str(row["trip_id"])
        seq_df = merged[merged["trip_id"].astype(str) == t_id].sort_values("stop_sequence")
        route_stops[r_id] = [str(s) for s in seq_df["stop_id"].tolist()]

    # Scheduled headway (minutes) from first-stop trip starts per (route_id, hour)
    first_stops = (
        merged.sort_values("stop_sequence")
        .groupby("trip_id", as_index=False)
        .first()
    )
    first_stops["hour"] = first_stops["departure_time"].astype(str).str.split(":").str[0].astype(int)
    hourly_counts = first_stops.groupby(["route_id", "hour"])["trip_id"].nunique()

    headways: dict[tuple[str, int], float] = {}
    for (r_id, hr), cnt in hourly_counts.items():
        headways[(str(r_id), int(hr))] = round(60.0 / max(1, int(cnt)), 1)

    return route_stops, headways


def generate_synthetic_demand(
    gtfs_dir: Path | None = None,
    config: DemandScenarioConfig | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Generate deterministic 15-minute synthetic demand dataset from GTFS metadata."""
    cfg = config or DemandScenarioConfig()
    rng = np.random.default_rng(cfg.seed)

    if gtfs_dir is None:
        gtfs_dir = DEFAULT_GTFS_DIR if (DEFAULT_GTFS_DIR / "routes.txt").exists() else DEV_FIXTURE_DIR
    if not (gtfs_dir / "routes.txt").exists():
        gtfs_dir = export_dev_gtfs_fixture(DEV_FIXTURE_DIR)

    tables = load_gtfs(gtfs_dir)
    stops_df = tables["stops"]
    trips_df = tables["trips"]
    stop_times_df = tables["stop_times"]

    profiles = build_stop_profiles(stops_df)
    route_stops, headways = _compute_route_stop_sequences_and_headways(trips_df, stop_times_df)

    start_dt = date.fromisoformat(cfg.start_date)
    holiday_set = set(cfg.holiday_dates)
    event_set = set(cfg.special_event_dates)

    # Persistent waiting queue per (route_id, stop_id) across 15-min intervals
    waiting_queue: dict[tuple[str, str], int] = {}
    records: list[dict] = []

    for day_offset in range(cfg.num_days):
        svc_date = start_dt + timedelta(days=day_offset)
        svc_date_str = svc_date.isoformat()
        dow = svc_date.weekday()
        is_weekend = int(dow >= 5)

        day_mult = cfg.weekend_multiplier if is_weekend else 1.0
        if svc_date_str in holiday_set:
            day_mult *= cfg.holiday_multiplier
        if svc_date_str in event_set:
            day_mult *= cfg.special_event_multiplier

        for hour in range(cfg.start_hour, cfg.end_hour + 1):
            for minute in (0, 15, 30, 45):
                ts_iso = datetime(
                    svc_date.year, svc_date.month, svc_date.day, hour, minute, 0
                ).isoformat()
                tod_mult, is_peak = _time_of_day_multiplier(hour, minute)

                for route_id, ordered_stops in sorted(route_stops.items()):
                    headway_min = headways.get((route_id, hour), 15.0)
                    # Shorter headways serve waiting passengers faster
                    service_capacity_factor = min(0.96, max(0.65, 1.0 - (headway_min / 90.0)))
                    corridor_load = 0
                    n_stops = len(ordered_stops)

                    for idx, stop_id in enumerate(ordered_stops):
                        prof = profiles[stop_id]
                        # Slight directional bias along morning vs evening
                        dir_bias = prof.morning_boarding_bias if hour < 12 else prof.evening_alighting_bias
                        noise = float(rng.gamma(shape=16.0, scale=1.0 / 16.0))
                        expected_arrivals = max(
                            0.1, prof.base_rate_15m * tod_mult * day_mult * dir_bias * noise
                        )
                        arrivals = int(rng.poisson(expected_arrivals))

                        q_key = (route_id, stop_id)
                        available_waiting = waiting_queue.get(q_key, 0) + arrivals

                        # Terminal stop boards zero (everyone alights)
                        if idx == n_stops - 1:
                            alightings = corridor_load
                            boardings = 0
                            waiting_queue[q_key] = 0
                        else:
                            # Alightings cannot exceed incoming corridor load
                            alight_prob = prof.alighting_fraction if idx > 0 else 0.0
                            alightings = int(rng.binomial(corridor_load, alight_prob)) if corridor_load > 0 else 0
                            boardings = int(round(available_waiting * service_capacity_factor))
                            boardings = max(0, min(available_waiting, boardings))
                            waiting_queue[q_key] = available_waiting - boardings

                        corridor_load = max(0, corridor_load - alightings) + boardings

                        records.append(
                            {
                                "timestamp": ts_iso,
                                "service_date": svc_date_str,
                                "stop_id": stop_id,
                                "route_id": route_id,
                                "hour": hour,
                                "day_of_week": dow,
                                "is_weekend": is_weekend,
                                "is_peak": is_peak,
                                "scheduled_headway_minutes": headway_min,
                                "passenger_arrivals": arrivals,
                                "passenger_boardings": boardings,
                                "passenger_alightings": alightings,
                                "passenger_load": corridor_load,
                                "provenance": "SIMULATED",
                            }
                        )

    df = pd.DataFrame(records)
    assumptions = {
        "provenance": "SIMULATED",
        "warning": "Synthetic demand generated from assumed commute profiles; NOT observed LCTSL data.",
        "gtfs_source_dir": str(gtfs_dir),
        "config": asdict(cfg),
        "stop_profiles": {k: asdict(v) for k, v in profiles.items()},
    }
    return df, assumptions


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Day 2 synthetic 15-min demand dataset.")
    parser.add_argument("--days", type=int, default=30, help="Number of service days to generate.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = DemandScenarioConfig(num_days=args.days, seed=args.seed)
    df, assumptions = generate_synthetic_demand(config=cfg)

    df.to_csv(DEFAULT_CSV_PATH, index=False)
    ASSUMPTIONS_PATH.write_text(json.dumps(assumptions, indent=2), encoding="utf-8")

    print(f"\nSaved synthetic demand dataset: {DEFAULT_CSV_PATH}")
    print(f"Saved generation assumptions:   {ASSUMPTIONS_PATH}")
    print(f"Shape: {df.shape}")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
