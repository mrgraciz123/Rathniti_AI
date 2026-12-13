"""
Day 2 Visualization Runner — Generates:
- backend/ml/evaluation/day2_demand_profile.png
- backend/ml/evaluation/day2_stop_heatmap.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ML_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = ML_DIR / "data" / "synthetic_demand" / "synthetic_demand_15min.csv"
EVAL_DIR = ML_DIR / "evaluation"


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Demand profile (15-min Weekday vs Weekend + Boardings/Alightings)
    df["time_slot"] = df["timestamp"].astype(str).str.slice(11, 16)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

    prof = df.groupby(["is_weekend", "time_slot"])["passenger_arrivals"].mean().unstack(0)
    prof.columns = ["Weekday", "Weekend"]
    prof.plot(ax=axes[0], color=["#315B46", "#E58A27"], linewidth=2)
    axes[0].set_title("SIMULATED 15-Min Arrivals: Weekday vs Weekend")
    axes[0].set_xlabel("Time of Day")
    axes[0].set_ylabel("Mean Arrivals / Stop")
    axes[0].grid(alpha=0.3)

    flows = df.groupby("hour")[["passenger_arrivals", "passenger_boardings", "passenger_alightings"]].mean()
    flows.plot(ax=axes[1], color=["#172B40", "#315B46", "#E58A27"], linewidth=2)
    axes[1].set_title("SIMULATED Mean Hourly Flow Components")
    axes[1].set_xlabel("Hour of Day")
    axes[1].set_ylabel("Mean Passengers / 15-Min")
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    profile_path = EVAL_DIR / "day2_demand_profile.png"
    plt.savefig(profile_path, dpi=150)
    plt.close(fig)

    # 2. Stop x Hour Heatmap
    piv = df.pivot_table(
        index="stop_id", columns="hour", values="passenger_arrivals", aggfunc="mean"
    )
    plt.figure(figsize=(12, 6.5))
    sns.heatmap(piv, cmap="YlGn", linewidths=0.2)
    plt.title("SIMULATED Mean 15-Min Passenger Arrivals by Stop & Hour")
    plt.xlabel("Hour of Day")
    plt.ylabel("Stop ID")
    plt.tight_layout()
    heatmap_path = EVAL_DIR / "day2_stop_heatmap.png"
    plt.savefig(heatmap_path, dpi=150)
    plt.close()

    print(f"Saved: {profile_path}")
    print(f"Saved: {heatmap_path}")
    print("\n=== Distribution Summary (SIMULATED) ===")
    print(df[["passenger_arrivals", "passenger_boardings", "passenger_alightings", "passenger_load"]].describe().round(2).to_string())


if __name__ == "__main__":
    main()
