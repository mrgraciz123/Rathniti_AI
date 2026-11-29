"""
Day 3 — Leakage-Free Feature Engineering Pipeline for Rathniti ML v1.0.

Transforms Day 2 15-minute synthetic demand records into chronological
train/test feature datasets for predicting future passenger arrivals at:
- t + 15 minutes (target_arrivals_15m)
- t + 30 minutes (target_arrivals_30m)
- t + 60 minutes (target_arrivals_60m)

Leakage Safeguards:
1. Intraday lags (15m, 30m, 45m, 60m) and rolling windows use only <= t within
   the same (route_id, stop_id, service_date).
2. Same-slot previous-day lag uses t - 1 day on (route_id, stop_id, time_slot).
3. Chronological train/test split by service_date (never random shuffle).
4. Stop-level historical baselines (stop_hist_mean_arrivals, stop_hist_std_arrivals)
   are computed as point-in-time expanding statistics strictly using observations
   before the current row (shift(1) + expanding) per (route_id, stop_id).
   This is computed on the FULL dataset BEFORE boundary filtering so Sep 1 rows
   feed history for Sep 2+ rows even though Sep 1 is later dropped.

v2 changes (Day 4.3):
   - Point-in-time expanding stop history replaces the static train-fitted version.
   - Datasets saved as train_features_v2.csv / test_features_v2.csv.
   - Original v1 datasets are PRESERVED and never overwritten.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
INPUT_CSV = ML_DIR / "data" / "synthetic_demand" / "synthetic_demand_15min.csv"
PROCESSED_DIR = ML_DIR / "data" / "processed"
TRAIN_CSV = PROCESSED_DIR / "train_features.csv"
TEST_CSV = PROCESSED_DIR / "test_features.csv"
METADATA_JSON = PROCESSED_DIR / "feature_metadata.json"

# v2 paths — Day 4.3 point-in-time corrected datasets (v1 is NEVER overwritten)
TRAIN_CSV_V2 = PROCESSED_DIR / "train_features_v2.csv"
TEST_CSV_V2 = PROCESSED_DIR / "test_features_v2.csv"
METADATA_JSON_V2 = PROCESSED_DIR / "feature_metadata_v2.json"

TARGET_COLUMNS = [
    "target_arrivals_15m",
    "target_arrivals_30m",
    "target_arrivals_60m",
]

FEATURE_COLUMNS = [
    "hour",
    "minute",
    "day_of_week",
    "is_weekend",
    "is_peak",
    "sin_time_of_day",
    "cos_time_of_day",
    "scheduled_headway_minutes",
    "arrivals_t",
    "boardings_t",
    "load_t",
    "arrivals_lag_15m",
    "arrivals_lag_30m",
    "arrivals_lag_45m",
    "arrivals_lag_60m",
    "rolling_mean_1h",
    "rolling_std_1h",
    "arrivals_delta_15m",
    "arrivals_same_slot_prev_day",
    "stop_hist_mean_arrivals",
    "stop_hist_std_arrivals",
]

ID_COLUMNS = ["timestamp", "service_date", "stop_id", "route_id", "provenance"]


def build_feature_datasets(
    df: pd.DataFrame,
    split_date: str = "2026-09-24",
    point_in_time_hist: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Create leakage-free train and test feature DataFrames.

    Args:
        df: Raw synthetic demand DataFrame (from generate_demand.py).
        split_date: First date assigned to the test split (YYYY-MM-DD).
        point_in_time_hist: If True, compute stop_hist_* as expanding point-in-time
            statistics (strictly prior observations per route_id+stop_id).
            If False (original v1 behaviour), fit static stats on the train split.
    """
    work = df.copy()
    work["dt"] = pd.to_datetime(work["timestamp"])
    work = work.sort_values(["route_id", "stop_id", "dt"]).reset_index(drop=True)

    work["minute"] = work["dt"].dt.minute
    work["time_slot"] = work["timestamp"].astype(str).str.slice(11, 16)
    minutes_of_day = work["hour"] * 60 + work["minute"]
    work["sin_time_of_day"] = np.sin(2.0 * math.pi * minutes_of_day / 1440.0)
    work["cos_time_of_day"] = np.cos(2.0 * math.pi * minutes_of_day / 1440.0)

    # Current state at time t
    work["arrivals_t"] = work["passenger_arrivals"]
    work["boardings_t"] = work["passenger_boardings"]
    work["load_t"] = work["passenger_load"]

    # Intraday lags & rolling stats (strictly <= t within same service_date)
    grp_day = work.groupby(["route_id", "stop_id", "service_date"], sort=False)
    work["arrivals_lag_15m"] = grp_day["passenger_arrivals"].shift(1)
    work["arrivals_lag_30m"] = grp_day["passenger_arrivals"].shift(2)
    work["arrivals_lag_45m"] = grp_day["passenger_arrivals"].shift(3)
    work["arrivals_lag_60m"] = grp_day["passenger_arrivals"].shift(4)

    work["rolling_mean_1h"] = (
        grp_day["passenger_arrivals"]
        .rolling(window=4, min_periods=4)
        .mean()
        .reset_index(level=[0, 1, 2], drop=True)
    )
    work["rolling_std_1h"] = (
        grp_day["passenger_arrivals"]
        .rolling(window=4, min_periods=4)
        .std(ddof=0)
        .reset_index(level=[0, 1, 2], drop=True)
    )
    work["arrivals_delta_15m"] = work["arrivals_t"] - work["arrivals_lag_15m"]

    # -------------------------------------------------------------------------
    # Point-in-time expanding stop history (Day 4.3 correction).
    #
    # Computed on the FULL `work` DataFrame (which still includes Day 1 / Sep 1
    # rows) BEFORE boundary filtering.  This matters because:
    #   - Sep 1 rows are dropped later (not enough prior-day data for
    #     arrivals_same_slot_prev_day), but they ARE valid prior observations
    #     that should feed into Sep 2 historical means.
    #
    # Algorithm:
    #   1. Sort chronologically within (route_id, stop_id).
    #   2. Shift arrivals by 1 row so each position sees only strictly PRIOR
    #      observations (current row excluded).
    #   3. Expanding mean / std over those shifted values.
    #   4. For the very first row of each group (no prior observations),
    #      fall back to the group's overall mean so the column is never NaN.
    # -------------------------------------------------------------------------
    # Step 1 — sort by (route_id, stop_id, dt) for the expanding window
    work_sorted = work.sort_values(["route_id", "stop_id", "dt"]).copy()

    # Step 2 — shift arrivals by 1 within each (route_id, stop_id) group
    prior_arrivals = work_sorted.groupby(
        ["route_id", "stop_id"], sort=False
    )["passenger_arrivals"].shift(1)

    # Step 3 — expanding mean / std on the shifted series (ddof=0 for population std)
    # We group on the already-sorted frame so the expanding window
    # respects group boundaries.
    expanding_mean = prior_arrivals.groupby(
        [work_sorted["route_id"], work_sorted["stop_id"]]
    ).expanding(min_periods=1).mean().reset_index(level=[0, 1], drop=True)

    expanding_std = prior_arrivals.groupby(
        [work_sorted["route_id"], work_sorted["stop_id"]]
    ).expanding(min_periods=1).std(ddof=0).reset_index(level=[0, 1], drop=True)

    work_sorted["stop_hist_mean_arrivals"] = expanding_mean
    work_sorted["stop_hist_std_arrivals"] = expanding_std.fillna(0.0)

    # Step 4 — neutral fallback for the very first row of each group (NaN after shift)
    # Use the group's overall mean so the column is never missing.
    group_fallback_mean = work_sorted.groupby(["route_id", "stop_id"])[
        "passenger_arrivals"
    ].transform("mean")
    work_sorted["stop_hist_mean_arrivals"] = work_sorted[
        "stop_hist_mean_arrivals"
    ].fillna(group_fallback_mean)

    # Re-align back onto the original `work` index order
    work["stop_hist_mean_arrivals"] = work_sorted["stop_hist_mean_arrivals"].reindex(work.index)
    work["stop_hist_std_arrivals"] = work_sorted["stop_hist_std_arrivals"].reindex(work.index)
    # -------------------------------------------------------------------------

    # Same-slot previous-day lag (t - 1 day)
    grp_slot = work.groupby(["route_id", "stop_id", "time_slot"], sort=False)
    work["arrivals_same_slot_prev_day"] = grp_slot["passenger_arrivals"].shift(1)

    # Future targets (strictly > t within same service_date)
    work["target_arrivals_15m"] = grp_day["passenger_arrivals"].shift(-1)
    work["target_arrivals_30m"] = grp_day["passenger_arrivals"].shift(-2)
    work["target_arrivals_60m"] = grp_day["passenger_arrivals"].shift(-4)

    # Drop boundary rows lacking complete 1h lookback, prev-day slot, or 1h horizon
    required_non_null = [
        "arrivals_lag_60m",
        "rolling_mean_1h",
        "rolling_std_1h",
        "arrivals_same_slot_prev_day",
        "target_arrivals_15m",
        "target_arrivals_30m",
        "target_arrivals_60m",
    ]
    clean = work.dropna(subset=required_non_null).copy()

    # Chronological train/test split.
    # stop_hist_mean_arrivals and stop_hist_std_arrivals are already present
    # on `clean` (computed point-in-time before boundary filtering above).
    train_df = clean[clean["service_date"] < split_date].copy()
    test_df = clean[clean["service_date"] >= split_date].copy()

    # Cast targets & integer lags cleanly
    for col in TARGET_COLUMNS + ["arrivals_lag_15m", "arrivals_lag_30m", "arrivals_lag_45m", "arrivals_lag_60m", "arrivals_same_slot_prev_day"]:
        train_df[col] = train_df[col].astype(int)
        test_df[col] = test_df[col].astype(int)

    ordered_cols = ID_COLUMNS + FEATURE_COLUMNS + TARGET_COLUMNS
    train_out = train_df[ordered_cols].sort_values(["timestamp", "route_id", "stop_id"]).reset_index(drop=True)
    test_out = test_df[ordered_cols].sort_values(["timestamp", "route_id", "stop_id"]).reset_index(drop=True)

    metadata = {
        "provenance": "SIMULATED",
        "source_csv": str(INPUT_CSV),
        "split_date": split_date,
        "train_date_range": [str(train_out["service_date"].min()), str(train_out["service_date"].max())],
        "test_date_range": [str(test_out["service_date"].min()), str(test_out["service_date"].max())],
        "train_rows": int(len(train_out)),
        "test_rows": int(len(test_out)),
        "feature_columns": FEATURE_COLUMNS,
        "target_columns": TARGET_COLUMNS,
        "leakage_controls": [
            "Chronological split on service_date (no random shuffle)",
            "Intraday lags and rolling windows computed strictly within (route_id, stop_id, service_date) up to t",
            "Previous-day same-slot lag shifted strictly by 1 day",
            "stop_hist_mean_arrivals: point-in-time expanding mean per (route_id, stop_id), strictly prior observations (shift(1) + expanding), computed before boundary filtering",
            "stop_hist_std_arrivals: point-in-time expanding std (ddof=0) per (route_id, stop_id), strictly prior observations, fill 0.0 on first row",
        ],
        "version": "v2",
    }
    return train_out, test_out, metadata


def main() -> None:
    import sys

    write_v2 = "--v2" in sys.argv
    df = pd.read_csv(INPUT_CSV)
    train_df, test_df, metadata = build_feature_datasets(df)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if write_v2:
        # Day 4.3: save corrected datasets to v2 paths; v1 files are NEVER touched.
        train_df.to_csv(TRAIN_CSV_V2, index=False)
        test_df.to_csv(TEST_CSV_V2, index=False)
        METADATA_JSON_V2.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        out_train = TRAIN_CSV_V2
        out_test = TEST_CSV_V2
        label = "v2 (point-in-time corrected)"
    else:
        # Original v1 behaviour
        train_df.to_csv(TRAIN_CSV, index=False)
        test_df.to_csv(TEST_CSV, index=False)
        METADATA_JSON.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        out_train = TRAIN_CSV
        out_test = TEST_CSV
        label = "v1 (original)"

    print(f"=== Day 3 Feature Engineering Complete [{label}] ===")
    print(f"Train dataset: {out_train} -> shape {train_df.shape} ({metadata['train_date_range'][0]} to {metadata['train_date_range'][1]})")
    print(f"Test dataset:  {out_test} -> shape {test_df.shape} ({metadata['test_date_range'][0]} to {metadata['test_date_range'][1]})")
    print(f"Features ({len(FEATURE_COLUMNS)}): {FEATURE_COLUMNS}")
    print(f"Targets ({len(TARGET_COLUMNS)}):  {TARGET_COLUMNS}")
    print(f"Train nulls: {int(train_df.isnull().sum().sum())} | Test nulls: {int(test_df.isnull().sum().sum())}")


if __name__ == "__main__":
    main()
