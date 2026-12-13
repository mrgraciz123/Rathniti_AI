"""
Day 4 Tests — Baseline Comparison, Random Forest Training, Feature Alignment & Persistence.
"""

import json
import numpy as np
import pandas as pd

from backend.ml.training.train_demand import (
    HORIZONS,
    METADATA_JSON,
    SAVED_MODELS_DIR,
    TEST_CSV,
    TRAIN_CSV,
    load_saved_model,
    predict_with_bundle,
    train_and_evaluate,
)


def test_day4_training_beats_baselines_and_saves_models():
    meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
    train_df = pd.read_csv(TRAIN_CSV)
    test_df = pd.read_csv(TEST_CSV)

    assert train_df["service_date"].max() < test_df["service_date"].min()

    metrics_df, route_df, bundles = train_and_evaluate(
        train_df=train_df,
        test_df=test_df,
        feature_columns=meta["feature_columns"],
        train_date_range=meta["train_date_range"],
        save_artifacts=True,
    )

    assert set(bundles.keys()) == {"15m", "30m", "60m"}
    assert len(route_df) > 0

    for h in HORIZONS:
        h_rows = metrics_df[metrics_df["horizon"] == h].set_index("model")
        rf_mae = h_rows.loc["random_forest", "mae"]
        assert rf_mae < h_rows.loc["mean_baseline", "mae"]
        assert rf_mae < h_rows.loc["persistence_baseline", "mae"]
        assert rf_mae < h_rows.loc["prev_day_baseline", "mae"]


def test_saved_model_reload_alignment_determinism_and_non_negativity():
    test_df = pd.read_csv(TEST_CSV).head(50)

    for h in HORIZONS:
        bundle = load_saved_model(h)
        assert bundle["provenance"] == "SIMULATED"
        assert bundle["prediction_horizon"] == h
        assert bundle["random_seed"] == 42

        preds_1 = predict_with_bundle(bundle, test_df)
        # Reorder columns deliberately to verify bundle enforces exact feature ordering
        reversed_df = test_df[list(reversed(bundle["feature_columns"]))]
        preds_2 = predict_with_bundle(bundle, reversed_df)

        assert preds_1.shape == (50,)
        assert np.all(preds_1 >= 0.0)
        np.testing.assert_allclose(preds_1, preds_2)

        meta_file = SAVED_MODELS_DIR / f"demand_rf_{h}_meta.json"
        assert meta_file.exists()
