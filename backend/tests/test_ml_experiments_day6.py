"""
Day 6 Tests — Controlled ML Experiments Artifact & Protocol Verification.
"""

import json
import pandas as pd

from backend.ml.experiments.run_day6_experiments import DAY6_DIR, VAL_SPLIT_DATE


def test_day6_artifacts_exist_and_non_empty():
    expected = [
        "day6_preflight_summary.json",
        "day6_experiment_metrics.csv",
        "day6_peak_and_route_metrics.csv",
        "day6_ablation_comparison.png",
        "day6_rf_config_tradeoff.png",
        "day6_model_comparison.png",
        "day6_experiment_report.md",
    ]
    for fname in expected:
        fpath = DAY6_DIR / fname
        assert fpath.exists(), f"Missing Day 6 artifact: {fpath}"
        assert fpath.stat().st_size > 0, f"Empty Day 6 artifact: {fpath}"


def test_day6_validation_split_and_experiment_metrics_schema():
    preflight = json.loads((DAY6_DIR / "day6_preflight_summary.json").read_text(encoding="utf-8"))
    assert preflight["provenance"] == "SIMULATED"
    assert preflight["val_split_date"] == VAL_SPLIT_DATE
    assert preflight["inner_train"]["date_range"][1] < preflight["inner_validation"]["date_range"][0]
    # Must stay strictly inside train_features_v2.csv (<= 2026-09-23)
    assert preflight["inner_validation"]["date_range"][1] <= "2026-09-23"

    metrics = pd.read_csv(DAY6_DIR / "day6_experiment_metrics.csv")
    assert set(metrics["horizon"]) == {"15m", "30m", "60m"}
    assert (metrics["provenance"] == "SIMULATED").all()
    assert (metrics["val_rows"] == preflight["inner_validation"]["rows"]).all()
    assert len(metrics["exp_id"].unique()) == 10
    for col in ("mae", "rmse", "r2", "mean_bias", "q4_high_demand_mae", "zero_demand_mae"):
        assert col in metrics.columns
