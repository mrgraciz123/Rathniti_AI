"""
Day 3 Feature Analysis & Visualization Script.
Generates:
- backend/ml/evaluation/day3_feature_correlations.png
- backend/ml/evaluation/day3_lag_relationship.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
TRAIN_CSV = ML_DIR / "data" / "processed" / "train_features.csv"
EVAL_DIR = ML_DIR / "evaluation"


def main() -> None:
    train_df = pd.read_csv(TRAIN_CSV)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    feature_cols = [
        "hour",
        "is_weekend",
        "is_peak",
        "scheduled_headway_minutes",
        "arrivals_t",
        "arrivals_lag_15m",
        "arrivals_lag_30m",
        "arrivals_lag_60m",
        "rolling_mean_1h",
        "arrivals_same_slot_prev_day",
        "stop_hist_mean_arrivals",
    ]

    corrs = (
        train_df[feature_cols + ["target_arrivals_15m", "target_arrivals_30m", "target_arrivals_60m"]]
        .corr()[["target_arrivals_15m", "target_arrivals_30m", "target_arrivals_60m"]]
        .drop(["target_arrivals_15m", "target_arrivals_30m", "target_arrivals_60m"])
        .sort_values("target_arrivals_15m")
    )

    print("\n=== Training Feature Correlations with Future Arrivals (SIMULATED) ===")
    print(corrs.round(3).to_string())

    # 1. Feature correlation bar chart
    fig, ax = plt.subplots(figsize=(10, 5.5))
    corrs.plot(kind="barh", ax=ax, color=["#315B46", "#527D8A", "#E58A27"])
    ax.set_title("SIMULATED Feature Correlations with Future Arrivals (15m / 30m / 60m)")
    ax.set_xlabel("Pearson Correlation (Train Split Only)")
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    corr_path = EVAL_DIR / "day3_feature_correlations.png"
    plt.savefig(corr_path, dpi=150)
    plt.close(fig)

    # 2. Lag vs Target scatter/binned relationship
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sample = train_df.sample(n=min(3000, len(train_df)), random_state=42)
    axes[0].scatter(sample["rolling_mean_1h"], sample["target_arrivals_15m"], alpha=0.25, s=12, color="#315B46")
    axes[0].set_title("SIMULATED: 1h Rolling Mean vs Target (t + 15m)")
    axes[0].set_xlabel("rolling_mean_1h")
    axes[0].set_ylabel("target_arrivals_15m")
    axes[0].grid(alpha=0.3)

    axes[1].scatter(sample["arrivals_same_slot_prev_day"], sample["target_arrivals_30m"], alpha=0.25, s=12, color="#E58A27")
    axes[1].set_title("SIMULATED: Prev-Day Same Slot vs Target (t + 30m)")
    axes[1].set_xlabel("arrivals_same_slot_prev_day")
    axes[1].set_ylabel("target_arrivals_30m")
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    lag_path = EVAL_DIR / "day3_lag_relationship.png"
    plt.savefig(lag_path, dpi=150)
    plt.close(fig)

    print(f"\nSaved: {corr_path}")
    print(f"Saved: {lag_path}")


if __name__ == "__main__":
    main()
