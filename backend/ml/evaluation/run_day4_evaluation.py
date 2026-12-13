"""
Day 4 Explainability & Visualization Script.
Generates:
- backend/ml/evaluation/day4_horizon_comparison.png
- backend/ml/evaluation/day4_feature_importance.png
- backend/ml/evaluation/day4_actual_vs_predicted.png
- backend/ml/evaluation/day4_horizon_comparison.png       (v1)
- backend/ml/evaluation/day4_feature_importance.png       (v1)
- backend/ml/evaluation/day4_actual_vs_predicted.png      (v1)

Day 4.3 addition (--v2 flag):
- backend/ml/evaluation/day4_horizon_comparison_v2.png
- backend/ml/evaluation/day4_feature_importance_v2.png
- backend/ml/evaluation/day4_actual_vs_predicted_v2.png
- Prints v1 vs v2 side-by-side metrics comparison to stdout.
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

ML_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.ml.training.train_demand import (
    EVAL_DIR,
    HORIZONS,
    METADATA_JSON,
    METADATA_JSON_V2,
    TEST_CSV,
    TEST_CSV_V2,
    load_saved_model,
    predict_with_bundle,
)


def main() -> None:
    import sys

    use_v2 = "--v2" in sys.argv

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
    test_df = pd.read_csv(TEST_CSV)
    metrics_df = pd.read_csv(EVAL_DIR / "day4_model_metrics.csv")

    if use_v2:
        meta = json.loads(METADATA_JSON_V2.read_text(encoding="utf-8"))
        test_df = pd.read_csv(TEST_CSV_V2)
        metrics_df = pd.read_csv(EVAL_DIR / "day4_model_metrics_v2.csv")
        suffix = "_v2"
        model_ver = "v2"
        label = "v2 (point-in-time corrected)"
    else:
        meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
        test_df = pd.read_csv(TEST_CSV)
        metrics_df = pd.read_csv(EVAL_DIR / "day4_model_metrics.csv")
        suffix = ""
        model_ver = "v1"
        label = "v1 (original)"

    # 1. Horizon-wise performance comparison (MAE & RMSE)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    mae_piv = metrics_df.pivot(index="horizon", columns="model", values="mae").loc[["15m", "30m", "60m"]]
    rmse_piv = metrics_df.pivot(index="horizon", columns="model", values="rmse").loc[["15m", "30m", "60m"]]
    colors = ["#B69A6A", "#527D8A", "#E58A27", "#315B46"]

    mae_piv.plot(kind="bar", ax=axes[0], color=colors)
    axes[0].set_title("Test MAE by Horizon (SIMULATED)")
    axes[0].set_title(f"Test MAE by Horizon [{label}] (SIMULATED)")
    axes[0].set_ylabel("MAE (passengers)")
    axes[0].set_xlabel("Horizon")
    axes[0].grid(axis="y", alpha=0.3)

    rmse_piv.plot(kind="bar", ax=axes[1], color=colors)
    axes[1].set_title("Test RMSE by Horizon (SIMULATED)")
    axes[1].set_title(f"Test RMSE by Horizon [{label}] (SIMULATED)")
    axes[1].set_ylabel("RMSE (passengers)")
    axes[1].set_xlabel("Horizon")
    axes[1].grid(axis="y", alpha=0.3)

    plt.tight_layout()
    comp_path = EVAL_DIR / "day4_horizon_comparison.png"
    comp_path = EVAL_DIR / f"day4_horizon_comparison{suffix}.png"
    plt.savefig(comp_path, dpi=150)
    plt.close(fig)

    # 2. Random Forest Feature Importances (top 10 across 15m, 30m, 60m)
    imp_df = pd.DataFrame(index=meta["feature_columns"])
    for h in ("15m", "30m", "60m"):
        bundle = load_saved_model(h)
        bundle = load_saved_model(h, version=model_ver)
        imp_df[h] = bundle["model"].feature_importances_
    top_idx = imp_df.mean(axis=1).sort_values(ascending=True).tail(10).index

    fig, ax = plt.subplots(figsize=(10, 5.5))
    imp_df.loc[top_idx].plot(kind="barh", ax=ax, color=["#315B46", "#527D8A", "#E58A27"])
    ax.set_title("Random Forest Top 10 Feature Importances (SIMULATED)")
    ax.set_title(f"Random Forest Top 10 Feature Importances [{label}] (SIMULATED)")
    ax.set_xlabel("Gini Importance")
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    imp_path = EVAL_DIR / "day4_feature_importance.png"
    imp_path = EVAL_DIR / f"day4_feature_importance{suffix}.png"
    plt.savefig(imp_path, dpi=150)
    plt.close(fig)

    # 3. Actual vs Predicted + Residual Distribution for all 3 horizons
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 8.2))
    for col_idx, (h, target_col) in enumerate(HORIZONS.items()):
        bundle = load_saved_model(h)
        bundle = load_saved_model(h, version=model_ver)
        y_true = test_df[target_col].to_numpy()
        y_pred = predict_with_bundle(bundle, test_df)
        residuals = y_true - y_pred

        # Top row: Actual vs Predicted
        ax_sc = axes[0, col_idx]
        ax_sc.scatter(y_true, y_pred, alpha=0.22, s=10, color="#315B46")
        lim = max(float(y_true.max()), float(y_pred.max()), 1.0)
        ax_sc.plot([0, lim], [0, lim], "--", color="#E58A27", linewidth=1.5)
        ax_sc.set_title(f"Actual vs Predicted ({h}) [SIMULATED]")
        ax_sc.set_title(f"Actual vs Predicted ({h}) [{label}]")
        ax_sc.set_xlabel("Actual Arrivals")
        ax_sc.set_ylabel("Predicted Arrivals")
        ax_sc.grid(alpha=0.3)

        # Bottom row: Residual distribution
        ax_res = axes[1, col_idx]
        ax_res.hist(residuals, bins=35, color="#172B40", alpha=0.82, edgecolor="#F5F0E6")
        ax_res.axvline(0.0, color="#E58A27", linestyle="--", linewidth=1.5)
        ax_res.set_title(f"Residuals (Actual - Pred) ({h})")
        ax_res.set_xlabel("Residual (passengers)")
        ax_res.set_ylabel("Count")
        ax_res.grid(alpha=0.3)

    plt.tight_layout()
    avp_path = EVAL_DIR / "day4_actual_vs_predicted.png"
    avp_path = EVAL_DIR / f"day4_actual_vs_predicted{suffix}.png"
    plt.savefig(avp_path, dpi=150)
    plt.close(fig)

    print(f"Saved: {comp_path}")
    print(f"Saved: {imp_path}")
    print(f"Saved: {avp_path}")

    # 4. V1 vs V2 comparison table (only when running --v2)
    if use_v2:
        from pathlib import Path as _Path
        v1_metrics_path = EVAL_DIR / "day4_model_metrics.csv"
        if v1_metrics_path.exists():
            v1_df = pd.read_csv(v1_metrics_path)
            v2_df = metrics_df.copy()

            print("\n" + "=" * 80)
            print("V1 vs V2 Random Forest Comparison (SIMULATED data)")
            print("=" * 80)
            print(f"{'Horizon':<8} {'Metric':<8} {'V1 RF':>10} {'V2 RF':>10} {'Delta (V2-V1)':>14} {'Improved?':>10}")
            print("-" * 60)

            rf_v1 = v1_df[v1_df["model"] == "random_forest"].set_index("horizon")
            rf_v2 = v2_df[v2_df["model"] == "random_forest"].set_index("horizon")

            for h in ["15m", "30m", "60m"]:
                for metric in ["mae", "rmse", "r2"]:
                    v1_val = rf_v1.loc[h, metric]
                    v2_val = rf_v2.loc[h, metric]
                    delta = v2_val - v1_val
                    # Lower MAE/RMSE is better; higher R2 is better
                    improved = (delta < 0) if metric in ("mae", "rmse") else (delta > 0)
                    flag = "YES" if improved else "no"
                    print(f"{h:<8} {metric:<8} {v1_val:>10.4f} {v2_val:>10.4f} {delta:>+14.4f} {flag:>10}")
            print("=" * 80)
            print("NOTE: All results are SIMULATED. Do not interpret as real-world accuracy.")
        else:
            print("\n[INFO] V1 metrics file not found — cannot print comparison table.")


if __name__ == "__main__":
    main()
