"""
Day 2 Tests — Reproducible Synthetic Demand Generation & Validation.
"""

from pathlib import Path
import pandas as pd

from backend.ml.preprocessing.generate_demand import (
    DemandScenarioConfig,
    generate_synthetic_demand,
)
from backend.ml.preprocessing.validate_demand import validate_demand_dataframe


def test_deterministic_generation_with_same_seed():
    cfg = DemandScenarioConfig(num_days=3, seed=42)
    df1, _ = generate_synthetic_demand(config=cfg)
    df2, _ = generate_synthetic_demand(config=cfg)
    pd.testing.assert_frame_equal(df1, df2)


def test_demand_validation_passes_all_checks():
    cfg = DemandScenarioConfig(num_days=5, seed=42)
    df, assumptions = generate_synthetic_demand(config=cfg)
    report = validate_demand_dataframe(df)
    assert report["valid"] is True, f"Validation errors: {report['errors']}"
    assert report["provenance_values"] == ["SIMULATED"]
    assert assumptions["provenance"] == "SIMULATED"
    assert (df["passenger_load"] >= 0).all()
    assert (df["passenger_arrivals"] >= 0).all()


def test_peak_exceeds_offpeak_and_weekday_exceeds_weekend():
    cfg = DemandScenarioConfig(num_days=14, seed=42)
    df, _ = generate_synthetic_demand(config=cfg)
    assert df[df["is_peak"] == 1]["passenger_arrivals"].mean() > df[df["is_peak"] == 0]["passenger_arrivals"].mean()
    assert df[df["is_weekend"] == 0]["passenger_arrivals"].mean() > df[df["is_weekend"] == 1]["passenger_arrivals"].mean()
