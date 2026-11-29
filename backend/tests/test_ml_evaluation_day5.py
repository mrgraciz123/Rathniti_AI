"""
Day 5 Tests — Read-Only Error Analysis Deliverables & Invariant Verification.
"""

from pathlib import Path
import pandas as pd

from backend.ml.evaluation.run_day5_error_analysis import (
    DAY5_DIR,
    DEMAND_BUCKET_ORDER,
    TIME_BUCKET_ORDER,
)


def test_day5_csv_and_report_deliverables_exist():
    expected_files = [
        "day5_overall_metrics.csv",
        "day5_route_metrics.csv",
        "day5_time_analysis.csv",
        "day5_demand_analysis.csv",
        "day5_route_mae_comparison.png",
        "day5_time_of_day_error.png",
        "day5_actual_vs_predicted.png",
        "day5_residual_distribution.png",
        "day5_demand_quantile_error.png",
        "day5_bias_heatmap_route_hour.png",
        "day5_evaluation_report.md",
    ]
    for fname in expected_files:
        fpath = DAY5_DIR / fname
        assert fpath.exists(), f"Missing Day 5 deliverable: {fpath}"
        assert fpath.stat().st_size > 0, f"Empty Day 5 deliverable: {fpath}"


def test_day5_overall_and_breakdown_schemas_and_provenance():
    overall = pd.read_csv(DAY5_DIR / "day5_overall_metrics.csv")
    route = pd.read_csv(DAY5_DIR / "day5_route_metrics.csv")
    time_df = pd.read_csv(DAY5_DIR / "day5_time_analysis.csv")
    demand_df = pd.read_csv(DAY5_DIR / "day5_demand_analysis.csv")

    assert set(overall["horizon"]) == {"15m", "30m", "60m"}
    assert set(overall["model"]) == {
        "mean_baseline",
        "persistence_baseline",
        "prev_day_baseline",
        "random_forest_v2",
    }
    assert (overall["test_rows"] == 8624).all()
    assert (overall["provenance"] == "SIMULATED").all()

    for col in ("mae", "rmse", "r2", "mean_bias", "mean_residual", "median_ae", "p90_ae"):
        assert col in overall.columns

    assert set(route["route_id"]) == {"LCTSL-101", "ROUTE-LKO-101", "ROUTE-LKO-204", "ROUTE-LKO-308"}
    assert set(time_df["time_bucket"]) == set(TIME_BUCKET_ORDER)
    assert set(demand_df["demand_quantile"]) == set(DEMAND_BUCKET_ORDER)

    # Verify RF v2 beats all baselines on MAE across all 3 horizons
    for h in ("15m", "30m", "60m"):
        sub = overall[overall["horizon"] == h].set_index("model")
        rf_mae = sub.loc["random_forest_v2", "mae"]
        assert rf_mae < sub.loc["mean_baseline", "mae"]
        assert rf_mae < sub.loc["persistence_baseline", "mae"]
        assert rf_mae < sub.loc["prev_day_baseline", "mae"]
