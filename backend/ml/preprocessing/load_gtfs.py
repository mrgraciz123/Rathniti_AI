"""
Day 1 — GTFS Loader & Reference Integrity Checker for Rathniti ML v1.0.

Loads GTFS static files (routes.txt, stops.txt, trips.txt, stop_times.txt)
from backend/ml/data/gtfs/ when present. If no licensed GTFS feed is placed
there yet, --dev-fixture can inspect an explicitly labelled SIMULATED fixture
exported from the local development corridors in backend/database.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ML_DIR.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_GTFS_DIR = ML_DIR / "data" / "gtfs"
DEV_FIXTURE_DIR = ML_DIR / "data" / "gtfs_dev_fixture"


def export_dev_gtfs_fixture(target_dir: Path = DEV_FIXTURE_DIR) -> Path:
    """Export existing development corridors as a clearly labelled SIMULATED GTFS fixture."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    import os
    os.environ.setdefault("RATHNITI_ENV", "development")
    from backend.database import SessionLocal, RouteDB, StopDB, init_db

    init_db()
    target_dir.mkdir(parents=True, exist_ok=True)
    session = SessionLocal()
    try:
        routes = session.query(RouteDB).all()
        stops = session.query(StopDB).order_by(StopDB.route_id, StopDB.sequence).all()
    finally:
        session.close()

    routes_df = pd.DataFrame(
        [
            {
                "route_id": r.route_id,
                "agency_id": "RATHNITI_SIMULATED",
                "route_short_name": r.route_id.replace("ROUTE-LKO-", "LKO-"),
                "route_long_name": f"{r.name} [SIMULATED_DEV_FIXTURE]",
                "route_type": 3,
            }
            for r in routes
        ]
    )

    stops_df = pd.DataFrame(
        [
            {
                "stop_id": s.stop_id,
                "stop_name": s.name,
                "stop_lat": s.latitude,
                "stop_lon": s.longitude,
            }
            for s in stops
        ]
    ).drop_duplicates(subset=["stop_id"])

    # Build synthetic scheduled trips across 06:00 - 21:00 using each route's scheduled frequency
    trips_rows = []
    stop_time_rows = []
    for r in routes:
        r_stops = [s for s in stops if s.route_id == r.route_id]
        if not r_stops:
            continue
        freq_min = max(10, int(getattr(r, "scheduled_frequency_min", 15) or 15))
        trip_idx = 0
        minute_of_day = 6 * 60
        while minute_of_day <= 21 * 60:
            trip_idx += 1
            trip_id = f"{r.route_id}_T{trip_idx:03d}"
            trips_rows.append(
                {
                    "route_id": r.route_id,
                    "service_id": "SIMULATED_DAILY",
                    "trip_id": trip_id,
                    "direction_id": 0,
                }
            )
            step_min = max(2, int(round((r.base_cycle_time_min / 2.0) / max(1, len(r_stops) - 1))))
            for seq, s in enumerate(r_stops, start=1):
                t_min = minute_of_day + (seq - 1) * step_min
                hh, mm = divmod(t_min, 60)
                ts = f"{hh:02d}:{mm:02d}:00"
                stop_time_rows.append(
                    {
                        "trip_id": trip_id,
                        "arrival_time": ts,
                        "departure_time": ts,
                        "stop_id": s.stop_id,
                        "stop_sequence": seq,
                    }
                )
            minute_of_day += freq_min

    routes_df.to_csv(target_dir / "routes.txt", index=False)
    stops_df.to_csv(target_dir / "stops.txt", index=False)
    pd.DataFrame(trips_rows).to_csv(target_dir / "trips.txt", index=False)
    pd.DataFrame(stop_time_rows).to_csv(target_dir / "stop_times.txt", index=False)
    return target_dir


def load_gtfs(gtfs_dir: Path = DEFAULT_GTFS_DIR) -> dict[str, pd.DataFrame]:
    """Load core GTFS tables and check cross-file ID matching."""
    required = ["routes.txt", "stops.txt", "trips.txt", "stop_times.txt"]
    missing = [f for f in required if not (gtfs_dir / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing GTFS files in {gtfs_dir}: {missing}. "
            "Place a licensed GTFS feed in backend/ml/data/gtfs/ or pass --dev-fixture."
        )

    routes = pd.read_csv(gtfs_dir / "routes.txt")
    stops = pd.read_csv(gtfs_dir / "stops.txt")
    trips = pd.read_csv(gtfs_dir / "trips.txt")
    stop_times = pd.read_csv(gtfs_dir / "stop_times.txt")

    print(f"GTFS directory: {gtfs_dir}")
    print(f"Routes:     {len(routes)}")
    print(f"Stops:      {len(stops)}")
    print(f"Trips:      {len(trips)}")
    print(f"Stop times: {len(stop_times)}")

    missing_stops = set(stop_times["stop_id"].astype(str)) - set(stops["stop_id"].astype(str))
    missing_trips = set(stop_times["trip_id"].astype(str)) - set(trips["trip_id"].astype(str))
    missing_routes = set(trips["route_id"].astype(str)) - set(routes["route_id"].astype(str))
    print(f"Unmatched stop_ids in stop_times:  {len(missing_stops)}")
    print(f"Unmatched trip_ids in stop_times:  {len(missing_trips)}")
    print(f"Unmatched route_ids in trips:      {len(missing_routes)}")
    print("\nSample stops:")
    print(stops.head().to_string(index=False))

    return {
        "routes": routes,
        "stops": stops,
        "trips": trips,
        "stop_times": stop_times,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load and verify GTFS files for Rathniti ML.")
    parser.add_argument(
        "--dev-fixture",
        action="store_true",
        help="Use explicitly labelled SIMULATED development fixture if data/gtfs/ is empty.",
    )
    args = parser.parse_args()

    target = DEFAULT_GTFS_DIR
    if args.dev_fixture or not (DEFAULT_GTFS_DIR / "routes.txt").exists():
        if not args.dev_fixture:
            print(
                f"No GTFS files found in {DEFAULT_GTFS_DIR}.\n"
                "Run with --dev-fixture to inspect the SIMULATED development corridor fixture, "
                "or place a licensed GTFS feed in backend/ml/data/gtfs/."
            )
            sys.exit(1)
        print("[SIMULATED_DEV_FIXTURE] Exporting local development corridors for ML pipeline check...")
        target = export_dev_gtfs_fixture()

    load_gtfs(target)
