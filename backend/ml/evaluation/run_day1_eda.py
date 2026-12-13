"""
Day 1 EDA Runner — Generates route & hourly frequency summary + chart PNG.
"""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def main() -> None:
    gtfs_dir = DEFAULT_GTFS_DIR
    source_label = "GTFS_FEED"
    if not (gtfs_dir / "routes.txt").exists():
        gtfs_dir = export_dev_gtfs_fixture(DEV_FIXTURE_DIR)
        source_label = "SIMULATED_DEV_FIXTURE"

    tables = load_gtfs(gtfs_dir)
    routes = tables["routes"]
    trips = tables["trips"]
    stop_times = tables["stop_times"].copy()

    merged = stop_times.merge(trips[["trip_id", "route_id"]], on="trip_id", how="left")
    stops_per_route = merged.groupby("route_id")["stop_id"].nunique()
    trips_per_route = trips.groupby("route_id")["trip_id"].nunique()
    first_dep = merged.groupby("route_id")["departure_time"].min()
    last_dep = merged.groupby("route_id")["departure_time"].max()

    summary = pd.DataFrame(
        {
            "unique_stops": stops_per_route,
            "scheduled_trips": trips_per_route,
            "first_departure": first_dep,
            "last_departure": last_dep,
        }
    )
    print(f"\n=== Route Summary ({source_label}) ===")
    print(summary.to_string())

    first_stops = (
        stop_times
        .sort_values("stop_sequence")
        .groupby("trip_id")
        .first()
        .reset_index()
    )
    first_stops["hour"] = (
        first_stops["departure_time"]
        .astype(str)
        .str.split(":")
        .str[0]
        .astype(int)
    )
    hourly_departures = first_stops.groupby("hour")["trip_id"].nunique()

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    hourly_departures.plot(kind="bar", ax=axes[0], color="#315B46")
    axes[0].set_title(f"Scheduled Trip Starts by Hour ({source_label})")
    axes[0].set_xlabel("Departure Hour (Origin Stop)")
    axes[0].set_ylabel("Scheduled Trip Departures")

    trips_per_route.sort_values().plot(kind="barh", ax=axes[1], color="#E58A27")
    axes[1].set_title(f"Scheduled Trips per Route ({source_label})")
    axes[1].set_xlabel("Scheduled Trips")
    axes[1].set_ylabel("Route ID")

    plt.tight_layout()
    out_chart = ML_DIR / "evaluation" / "day1_route_frequency.png"
    plt.savefig(out_chart, dpi=150)
    print(f"\nSaved route-frequency chart to: {out_chart}")


if __name__ == "__main__":
    main()
