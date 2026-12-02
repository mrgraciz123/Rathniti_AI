"""
Day 2 — Data Quality & Flow Consistency Validator for Synthetic Passenger Demand.

Checks:
1. Required columns & zero missing values.
2. All stop_ids and route_ids exist in the GTFS source.
3. Non-negative arrivals, boardings, alightings, and passenger_load.
4. Flow conservation along each (timestamp, route_id) stop sequence:
   load_after == load_before - alightings + boardings and alightings <= load_before.
5. Chronological consistency per (route_id, stop_id).
6. Explicit SIMULATED provenance on 100% of rows.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.ml.preprocessing.load_gtfs import DEFAULT_GTFS_DIR, DEV_FIXTURE_DIR, load_gtfs

REQUIRED_COLUMNS = [
    "timestamp",
    "service_date",
    "stop_id",
    "route_id",
    "hour",
    "day_of_week",
    "is_weekend",
    "is_peak",
    "scheduled_headway_minutes",
    "passenger_arrivals",
    "passenger_boardings",
    "passenger_alightings",
    "passenger_load",
    "provenance",
]


def validate_demand_dataframe(df: pd.DataFrame, gtfs_dir: Path | None = None) -> dict:
    """Validate schema, GTFS referential integrity, flow conservation, and provenance."""
    errors: list[str] = []

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")
        return {"valid": False, "errors": errors, "row_count": len(df)}

    null_counts = df[REQUIRED_COLUMNS].isnull().sum().to_dict()
    if any(v > 0 for v in null_counts.values()):
        errors.append(f"Null values detected: { {k: v for k, v in null_counts.items() if v > 0} }")

    if gtfs_dir is None:
        gtfs_dir = DEFAULT_GTFS_DIR if (DEFAULT_GTFS_DIR / "routes.txt").exists() else DEV_FIXTURE_DIR

    tables = load_gtfs(gtfs_dir)
    valid_stops = set(tables["stops"]["stop_id"].astype(str))
    valid_routes = set(tables["routes"]["route_id"].astype(str))

    bad_stops = set(df["stop_id"].astype(str)) - valid_stops
    bad_routes = set(df["route_id"].astype(str)) - valid_routes
    if bad_stops:
        errors.append(f"Unknown stop_ids not in GTFS: {sorted(bad_stops)}")
    if bad_routes:
        errors.append(f"Unknown route_ids not in GTFS: {sorted(bad_routes)}")

    for col in ("passenger_arrivals", "passenger_boardings", "passenger_alightings", "passenger_load"):
        if (df[col] < 0).any():
            errors.append(f"Negative values found in {col}")

    # Verify load conservation across each (timestamp, route_id)
    prev_load = 0
    prev_key = None
    for row in df.itertuples(index=False):
        key = (row.timestamp, row.route_id)
        if key != prev_key:
            prev_load = 0
            prev_key = key
        if row.passenger_alightings > prev_load:
            errors.append(
                f"Alightings ({row.passenger_alightings}) exceed incoming load ({prev_load}) "
                f"at {row.timestamp} {row.route_id} {row.stop_id}"
            )
            break
        expected_load = prev_load - row.passenger_alightings + row.passenger_boardings
        if row.passenger_load != expected_load:
            errors.append(
                f"Load conservation mismatch at {row.timestamp} {row.route_id} {row.stop_id}: "
                f"got {row.passenger_load}, expected {expected_load}"
            )
            break
        prev_load = row.passenger_load

    # Chronological monotonicity per (route_id, stop_id)
    for (r_id, s_id), grp in df.groupby(["route_id", "stop_id"], sort=False):
        ts = pd.to_datetime(grp["timestamp"])
        if not ts.is_monotonic_increasing:
            errors.append(f"Timestamps not monotonic for ({r_id}, {s_id})")
            break

    bad_prov = set(df["provenance"].astype(str).unique()) - {"SIMULATED"}
    if bad_prov:
        errors.append(f"Unexpected provenance values (must be SIMULATED): {bad_prov}")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "row_count": len(df),
        "null_counts": null_counts,
        "date_min": str(df["service_date"].min()),
        "date_max": str(df["service_date"].max()),
        "unique_stops": int(df["stop_id"].nunique()),
        "unique_routes": int(df["route_id"].nunique()),
        "provenance_values": sorted(df["provenance"].astype(str).unique().tolist()),
    }


def main() -> None:
    csv_path = ML_DIR / "data" / "synthetic_demand" / "synthetic_demand_15min.csv"
    df = pd.read_csv(csv_path)
    report = validate_demand_dataframe(df)
    print("\n=== Day 2 Demand Validation Report ===")
    for k, v in report.items():
        print(f"{k}: {v}")
    if not report["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
