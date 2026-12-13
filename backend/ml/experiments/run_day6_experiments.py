"""
Day 6 — Controlled ML Improvement Experiments for Rathniti ML v1.0.

Uses ONLY an inner chronological validation split within train_features_v2.csv:
- Inner Train:      2026-09-02 to 2026-09-17 (16 days, 19,712 rows)
- Inner Validation: 2026-09-18 to 2026-09-23 (6 days, 7,392 rows)

Never touches test_features_v2.csv (Sep 24-30), never overwrites v1/v2 models,
v1/v2 datasets, Day 4 metrics, or Day 5 evaluation artifacts.

Saves all outputs under backend/ml/experiments/day6/.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ML_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.ml.preprocessing.generate_demand import build_stop_profiles
from backend.ml.training.train_demand import (
    HORIZONS,
    METADATA_JSON_V2,
    RF_PARAMS,
    TRAIN_CSV_V2,
)

GTFS_STOPS_CSV = ML_DIR / "data" / "gtfs_dev_fixture" / "stops.txt"
DAY6_DIR = ML_DIR / "experiments" / "day6"
VAL_SPLIT_DATE = "2026-09-18"

HOLIDAY_DATES = ("2026-09-14", "2026-09-25")
SPECIAL_EVENT_DATES = ("2026-09-19",)


def _df_to_markdown(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = [
        "| " + " | ".join(str(v) for v in row) + " |"
        for row in df.itertuples(index=False, name=None)
    ]
    return "\n".join([header, sep, *rows])


def compute_experiment_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2, Mean Bias, Q4 High-Demand MAE, Q1 Low-Demand MAE, Zero-Demand MAE."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(mean_squared_error(y_true, y_pred) ** 0.5)
    r2 = float(r2_score(y_true, y_pred))
    mean_bias = float(np.mean(y_pred - y_true))  # Pred - Actual (+ = overpredict)

    q25, q75 = np.quantile(y_true, [0.25, 0.75])
    q1_mask = y_true <= q25
    q4_mask = y_true > q75
    zero_mask = y_true == 0

    q1_mae = float(mean_absolute_error(y_true[q1_mask], y_pred[q1_mask])) if np.any(q1_mask) else float("nan")
    q4_mae = float(mean_absolute_error(y_true[q4_mask], y_pred[q4_mask])) if np.any(q4_mask) else float("nan")
    q4_bias = float(np.mean(y_pred[q4_mask] - y_true[q4_mask])) if np.any(q4_mask) else float("nan")
    zero_mae = float(mean_absolute_error(y_true[zero_mask], y_pred[zero_mask])) if np.any(zero_mask) else float("nan")

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "mean_bias": round(mean_bias, 4),
        "q4_high_demand_mae": round(q4_mae, 4),
        "q4_high_demand_bias": round(q4_bias, 4),
        "q1_low_demand_mae": round(q1_mae, 4),
        "zero_demand_mae": round(zero_mae, 4),
        "zero_demand_rows": int(np.sum(zero_mask)),
    }


def run_preflight(inner_train: pd.DataFrame, inner_val: pd.DataFrame) -> dict:
    """Phase 1: Inspect calendar coverage, stop archetypes, and route distributions."""
    stops_df = pd.read_csv(GTFS_STOPS_CSV)
    profiles = build_stop_profiles(stops_df)

    def _counts(df: pd.DataFrame) -> dict:
        arch = df["stop_id"].map(lambda s: profiles[s].archetype).value_counts().to_dict()
        route_stats = (
            df.groupby("route_id")["target_arrivals_15m"]
            .agg(["count", "mean", "std", "min", "median", "max"])
            .round(4)
            .to_dict(orient="index")
        )
        return {
            "rows": int(len(df)),
            "date_range": [str(df["service_date"].min()), str(df["service_date"].max())],
            "unique_days": int(df["service_date"].nunique()),
            "holiday_rows": int(df["service_date"].isin(HOLIDAY_DATES).sum()),
            "special_event_rows": int(df["service_date"].isin(SPECIAL_EVENT_DATES).sum()),
            "stop_archetypes": {str(k): int(v) for k, v in arch.items()},
            "route_demand_15m": route_stats,
        }

    return {
        "provenance": "SIMULATED",
        "val_split_date": VAL_SPLIT_DATE,
        "inner_train": _counts(inner_train),
        "inner_validation": _counts(inner_val),
        "calendar_preflight_note": (
            "is_holiday has 1,232 rows in inner_train (2026-09-14) and 0 rows in inner_validation. "
            "is_special_event has 0 rows in inner_train and 1,232 rows in inner_validation (2026-09-19). "
            "Therefore neither indicator can be validly trained and evaluated in this split."
        ),
    }


def run_day6_experiments() -> dict:
    """Execute Phases 1-8 and write all Day 6 artifacts under backend/ml/experiments/day6/."""
    DAY6_DIR.mkdir(parents=True, exist_ok=True)

    meta = json.loads(METADATA_JSON_V2.read_text(encoding="utf-8"))
    base_features: list[str] = list(meta["feature_columns"])
    train_v2 = pd.read_csv(TRAIN_CSV_V2)

    inner_train = train_v2[train_v2["service_date"] < VAL_SPLIT_DATE].copy().reset_index(drop=True)
    inner_val = train_v2[train_v2["service_date"] >= VAL_SPLIT_DATE].copy().reset_index(drop=True)

    if inner_train["service_date"].max() >= inner_val["service_date"].min():
        raise ValueError("Inner train/validation chronological split violation!")

    preflight = run_preflight(inner_train, inner_val)
    (DAY6_DIR / "day6_preflight_summary.json").write_text(
        json.dumps(preflight, indent=2), encoding="utf-8"
    )

    # Feature subsets
    stop_hist_cols = {"stop_hist_mean_arrivals", "stop_hist_std_arrivals"}
    rolling_cols = {"rolling_mean_1h", "rolling_std_1h"}
    time_cols = {"hour", "minute", "sin_time_of_day", "cos_time_of_day", "is_peak"}
    calendar_cols = {"day_of_week", "is_weekend"}

    # Experiment specs
    experiments = [
        # E1: Feature ablation
        {
            "exp_group": "E1_ablation",
            "exp_id": "E1_ref_21feat",
            "description": "Reference v2 RF (all 21 features, depth=12, leaf=2)",
            "features": base_features,
            "model_type": "rf",
            "params": {**RF_PARAMS},
        },
        {
            "exp_group": "E1_ablation",
            "exp_id": "E1_no_stop_hist",
            "description": "Ablation: without stop_hist_mean_arrivals, stop_hist_std_arrivals (19 features)",
            "features": [c for c in base_features if c not in stop_hist_cols],
            "model_type": "rf",
            "params": {**RF_PARAMS},
        },
        {
            "exp_group": "E1_ablation",
            "exp_id": "E1_no_rolling",
            "description": "Ablation: without rolling_mean_1h, rolling_std_1h (19 features)",
            "features": [c for c in base_features if c not in rolling_cols],
            "model_type": "rf",
            "params": {**RF_PARAMS},
        },
        {
            "exp_group": "E1_ablation",
            "exp_id": "E1_no_time_of_day",
            "description": "Ablation: without hour, minute, sin/cos_time_of_day, is_peak (16 features)",
            "features": [c for c in base_features if c not in time_cols],
            "model_type": "rf",
            "params": {**RF_PARAMS},
        },
        # E2: Random Forest configuration
        {
            "exp_group": "E2_rf_config",
            "exp_id": "E2_d16_l2",
            "description": "RF max_depth=16, min_samples_leaf=2",
            "features": base_features,
            "model_type": "rf",
            "params": {**RF_PARAMS, "max_depth": 16, "min_samples_leaf": 2},
        },
        {
            "exp_group": "E2_rf_config",
            "exp_id": "E2_dNone_l2",
            "description": "RF max_depth=None, min_samples_leaf=2",
            "features": base_features,
            "model_type": "rf",
            "params": {**RF_PARAMS, "max_depth": None, "min_samples_leaf": 2},
        },
        {
            "exp_group": "E2_rf_config",
            "exp_id": "E2_d12_l1",
            "description": "RF max_depth=12, min_samples_leaf=1",
            "features": base_features,
            "model_type": "rf",
            "params": {**RF_PARAMS, "max_depth": 12, "min_samples_leaf": 1},
        },
        {
            "exp_group": "E2_rf_config",
            "exp_id": "E2_d12_l4",
            "description": "RF max_depth=12, min_samples_leaf=4",
            "features": base_features,
            "model_type": "rf",
            "params": {**RF_PARAMS, "max_depth": 12, "min_samples_leaf": 4},
        },
        # E3: Calendar features (day_of_week, is_weekend)
        {
            "exp_group": "E3_calendar",
            "exp_id": "E3_no_dow_wknd",
            "description": "Calendar ablation: without day_of_week, is_weekend (19 features)",
            "features": [c for c in base_features if c not in calendar_cols],
            "model_type": "rf",
            "params": {**RF_PARAMS},
        },
        # E4: Alternative regression model
        {
            "exp_group": "E4_alt_model",
            "exp_id": "E4_hist_gbr",
            "description": "HistGradientBoostingRegressor (default params, random_state=42, 21 features)",
            "features": base_features,
            "model_type": "hgbr",
            "params": {"random_state": 42},
        },
    ]

    metric_rows: list[dict] = []
    slice_rows: list[dict] = []

    morning_mask = ((inner_val["hour"] >= 8) & (inner_val["hour"] <= 10)).to_numpy()
    evening_mask = ((inner_val["hour"] >= 17) & (inner_val["hour"] <= 19)).to_numpy()
    routes = sorted(inner_val["route_id"].unique().tolist())

    for horizon, target_col in HORIZONS.items():
        y_train = inner_train[target_col].to_numpy(dtype=float)
        y_val = inner_val[target_col].to_numpy(dtype=float)

        for spec in experiments:
            feats = spec["features"]
            X_tr = inner_train[feats]
            X_va = inner_val[feats]

            if spec["model_type"] == "rf":
                est = RandomForestRegressor(**spec["params"])
            else:
                est = HistGradientBoostingRegressor(**spec["params"])

            est.fit(X_tr, y_train)
            preds = np.clip(est.predict(X_va), 0.0, None)

            m = compute_experiment_metrics(y_val, preds)
            metric_rows.append(
                {
                    "horizon": horizon,
                    "exp_group": spec["exp_group"],
                    "exp_id": spec["exp_id"],
                    "num_features": len(feats),
                    **m,
                    "val_rows": len(y_val),
                    "provenance": "SIMULATED",
                }
            )

            # Morning peak, Evening peak, and Route slices
            for slice_name, mask in [("morning_peak", morning_mask), ("evening_peak", evening_mask)]:
                slice_rows.append(
                    {
                        "horizon": horizon,
                        "exp_id": spec["exp_id"],
                        "slice_type": "time_peak",
                        "slice_value": slice_name,
                        "mae": round(float(mean_absolute_error(y_val[mask], preds[mask])), 4),
                        "rmse": round(float(mean_squared_error(y_val[mask], preds[mask]) ** 0.5), 4),
                        "mean_bias": round(float(np.mean(preds[mask] - y_val[mask])), 4),
                        "rows": int(np.sum(mask)),
                    }
                )
            for route_id in routes:
                rmask = (inner_val["route_id"] == route_id).to_numpy()
                slice_rows.append(
                    {
                        "horizon": horizon,
                        "exp_id": spec["exp_id"],
                        "slice_type": "route",
                        "slice_value": route_id,
                        "mae": round(float(mean_absolute_error(y_val[rmask], preds[rmask])), 4),
                        "rmse": round(float(mean_squared_error(y_val[rmask], preds[rmask]) ** 0.5), 4),
                        "mean_bias": round(float(np.mean(preds[rmask] - y_val[rmask])), 4),
                        "rows": int(np.sum(rmask)),
                    }
                )

    metrics_df = pd.DataFrame(metric_rows)
    slices_df = pd.DataFrame(slice_rows)
    metrics_df.to_csv(DAY6_DIR / "day6_experiment_metrics.csv", index=False)
    slices_df.to_csv(DAY6_DIR / "day6_peak_and_route_metrics.csv", index=False)

    _generate_day6_charts(metrics_df)
    _write_day6_report(preflight, metrics_df, slices_df, experiments)

    return {
        "preflight": preflight,
        "metrics_df": metrics_df,
        "slices_df": slices_df,
    }


def _generate_day6_charts(metrics_df: pd.DataFrame) -> None:
    """Create comparison plots saved under backend/ml/experiments/day6/."""
    # 1. Ablation (E1 + E3)
    ab_ids = ["E1_ref_21feat", "E1_no_stop_hist", "E1_no_rolling", "E1_no_time_of_day", "E3_no_dow_wknd"]
    ab_df = metrics_df[metrics_df["exp_id"].isin(ab_ids)]
    piv_ab = ab_df.pivot(index="exp_id", columns="horizon", values="mae").loc[ab_ids, ["15m", "30m", "60m"]]
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    piv_ab.plot(kind="bar", ax=ax, color=["#315B46", "#527D8A", "#E58A27"])
    ax.set_title("Day 6 E1 & E3: Feature Ablation Validation MAE (SIMULATED)")
    ax.set_ylabel("Validation MAE (passengers)")
    ax.set_xlabel("Experiment")
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(DAY6_DIR / "day6_ablation_comparison.png", dpi=150)
    plt.close(fig)

    # 2. RF Config Tradeoff (E2): Overall MAE vs Q4 High-Demand MAE vs Q1 Low-Demand MAE (15m)
    e2_ids = ["E1_ref_21feat", "E2_d16_l2", "E2_dNone_l2", "E2_d12_l1", "E2_d12_l4"]
    e2_15 = metrics_df[(metrics_df["horizon"] == "15m") & (metrics_df["exp_id"].isin(e2_ids))].set_index("exp_id").loc[e2_ids]
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    e2_15[["mae", "q4_high_demand_mae", "q1_low_demand_mae"]].plot(
        kind="bar", ax=ax, color=["#315B46", "#C83E37", "#527D8A"]
    )
    ax.set_title("Day 6 E2: RF Hyperparameter Tradeoff at 15m (SIMULATED)")
    ax.set_ylabel("Validation MAE (passengers)")
    ax.set_xlabel("RF Configuration")
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(DAY6_DIR / "day6_rf_config_tradeoff.png", dpi=150)
    plt.close(fig)

    # 3. E4 Model Comparison: Reference RF vs HistGradientBoostingRegressor
    e4_ids = ["E1_ref_21feat", "E4_hist_gbr"]
    e4_df = metrics_df[metrics_df["exp_id"].isin(e4_ids)]
    piv_mae = e4_df.pivot(index="horizon", columns="exp_id", values="mae").loc[["15m", "30m", "60m"], e4_ids]
    piv_q4 = e4_df.pivot(index="horizon", columns="exp_id", values="q4_high_demand_mae").loc[["15m", "30m", "60m"], e4_ids]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    piv_mae.plot(kind="bar", ax=axes[0], color=["#315B46", "#E58A27"])
    axes[0].set_title("E4: Overall Validation MAE (RF vs HistGBR)")
    axes[0].set_ylabel("MAE (passengers)")
    axes[0].tick_params(axis="x", rotation=0)
    axes[0].grid(axis="y", alpha=0.3)

    piv_q4.plot(kind="bar", ax=axes[1], color=["#315B46", "#E58A27"])
    axes[1].set_title("E4: Q4 High-Demand Validation MAE (RF vs HistGBR)")
    axes[1].set_ylabel("Q4 MAE (passengers)")
    axes[1].tick_params(axis="x", rotation=0)
    axes[1].grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(DAY6_DIR / "day6_model_comparison.png", dpi=150)
    plt.close(fig)


def _write_day6_report(
    preflight: dict,
    metrics_df: pd.DataFrame,
    slices_df: pd.DataFrame,
    experiments: list[dict],
) -> None:
    """Write structured Day 6 experiment report."""
    # Identify best validation candidate per horizon by MAE
    best_by_h = []
    for h in ("15m", "30m", "60m"):
        sub = metrics_df[metrics_df["horizon"] == h]
        best_row = sub.loc[sub["mae"].idxmin()]
        best_by_h.append(
            f"- **{h}**: `{best_row['exp_id']}` (MAE=`{best_row['mae']}`, RMSE=`{best_row['rmse']}`, R²=`{best_row['r2']}`, Q4 MAE=`{best_row['q4_high_demand_mae']}`)"
        )

    lines = [
        "# Rathniti AI — Day 6: Controlled ML Improvement Experiments Report",
        "",
        "> **Provenance & Scope**: All data and metrics are **SIMULATED**. Experiments were run strictly on an inner chronological split within `train_features_v2.csv`. `test_features_v2.csv` (Sep 24–30) was **not** used for model selection. No v1/v2 models or datasets were overwritten.",
        "",
        "## 1. Validation Protocol & Preflight Findings",
        "",
        f"- **Inner Train**: `{preflight['inner_train']['date_range'][0]}` to `{preflight['inner_train']['date_range'][1]}` (`{preflight['inner_train']['unique_days']}` days, `{preflight['inner_train']['rows']:,}` rows)",
        f"- **Inner Validation**: `{preflight['inner_validation']['date_range'][0]}` to `{preflight['inner_validation']['date_range'][1]}` (`{preflight['inner_validation']['unique_days']}` days, `{preflight['inner_validation']['rows']:,}` rows)",
        f"- **Holiday observations**: `{preflight['inner_train']['holiday_rows']}` in Inner Train (`2026-09-14`), `{preflight['inner_validation']['holiday_rows']}` in Inner Validation.",
        f"- **Special-event observations**: `{preflight['inner_train']['special_event_rows']}` in Inner Train, `{preflight['inner_validation']['special_event_rows']}` in Inner Validation (`2026-09-19`).",
        f"- **Stop archetype rows (Inner Train)**: `{preflight['inner_train']['stop_archetypes']}`.",
        "- **Calendar Limitation**: Because `is_holiday` has 0 validation rows and `is_special_event` has 0 training rows, neither flag can be validly trained and evaluated in this split. E3 instead tests removing the well-represented `day_of_week` + `is_weekend` features.",
        "",
        "## 2. Experiment Comparison Metrics (All Horizons)",
        "",
        _df_to_markdown(metrics_df),
        "",
        "## 3. Peak & Route Slice Metrics (15m Horizon)",
        "",
        _df_to_markdown(slices_df[slices_df["horizon"] == "15m"]),
        "",
        "## 4. Best Validation Candidates (Do Not Auto-Promote)",
        "",
        *best_by_h,
        "",
    ]
    (DAY6_DIR / "day6_experiment_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    results = run_day6_experiments()
    print("=== Day 6 Controlled Experiments Complete (Inner Validation | SIMULATED) ===")
    print("\n--- Preflight ---")
    print(json.dumps(results["preflight"], indent=2))
    print("\n--- Experiment Comparison Metrics ---")
    print(results["metrics_df"].to_string(index=False))
    print("\n--- 15m Peak & Route Slices (Reference vs Best Candidates) ---")
    s15 = results["slices_df"]
    print(s15[(s15["horizon"] == "15m") & (s15["exp_id"].isin(["E1_ref_21feat", "E2_d12_l4", "E4_hist_gbr"]))].to_string(index=False))
    print(f"\nSaved all Day 6 artifacts to: {DAY6_DIR}")


if __name__ == "__main__":
    main()
