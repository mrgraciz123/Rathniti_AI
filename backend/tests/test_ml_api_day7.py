"""
Day 7 Tests — ML Prediction API, Model Loading, Validation & Offline Parity.
"""

from pathlib import Path
import json
import math

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.ml.models.demand_predictor import (
    FeatureValidationError,
    MLDemandPredictor,
    ModelLoadError,
    TARGET_INTERVAL_SEMANTICS,
    ml_demand_predictor,
)
from backend.ml.preprocessing.prepare_features import FEATURE_COLUMNS
from backend.ml.training.train_demand import (
    HORIZONS,
    TEST_CSV_V2,
    load_saved_model,
    predict_with_bundle,
)


def _sample_row_payload(row_idx: int = 0) -> tuple[pd.Series, dict]:
    test_df = pd.read_csv(TEST_CSV_V2)
    row = test_df.iloc[row_idx]
    features = {col: float(row[col]) for col in FEATURE_COLUMNS}
    payload = {
        "stop_id": str(row["stop_id"]),
        "route_id": str(row["route_id"]),
        "prediction_timestamp": str(row["timestamp"]),
        "features": features,
    }
    return row, payload


def test_1_successful_model_loading():
    predictor = MLDemandPredictor()
    predictor.load_models()
    assert predictor.loaded is True
    assert predictor.load_error is None
    assert predictor.provenance == "SIMULATED"
    assert predictor.model_version == "rf_demand_v1.0"
    assert set(predictor.bundles.keys()) == {"15m", "30m", "60m"}


def test_2_missing_model_handling(tmp_path: Path):
    predictor = MLDemandPredictor(models_dir=tmp_path)
    with pytest.raises(ModelLoadError):
        predictor.load_models()
    assert predictor.loaded is False
    assert predictor.load_error is not None

    # API returns 503 safely if predictor is unloaded
    _, payload = _sample_row_payload(0)
    with TestClient(app) as client:
        orig_loaded = ml_demand_predictor.loaded
        orig_err = ml_demand_predictor.load_error
        try:
            ml_demand_predictor.loaded = False
            ml_demand_predictor.load_error = "Simulated missing model"
            resp = client.post("/ml/predict-demand", json=payload)
            assert resp.status_code == 503
        finally:
            ml_demand_predictor.loaded = orig_loaded
            ml_demand_predictor.load_error = orig_err


def test_3_incorrect_feature_count():
    _, payload = _sample_row_payload(0)
    # Too few features
    too_few = dict(payload["features"])
    too_few.pop("hour")
    with pytest.raises(FeatureValidationError):
        MLDemandPredictor.validate_features(too_few)

    # Too many features
    too_many = dict(payload["features"])
    too_many["extra_feature"] = 1.0
    with pytest.raises(FeatureValidationError):
        MLDemandPredictor.validate_features(too_many)

    with TestClient(app) as client:
        bad_payload = {**payload, "features": too_few}
        resp = client.post("/ml/predict-demand", json=bad_payload)
        assert resp.status_code == 422


def test_4_incorrect_feature_names():
    _, payload = _sample_row_payload(0)
    renamed = dict(payload["features"])
    renamed["wrong_name"] = renamed.pop("hour")
    with pytest.raises(FeatureValidationError):
        MLDemandPredictor.validate_features(renamed)

    with TestClient(app) as client:
        resp = client.post("/ml/predict-demand", json={**payload, "features": renamed})
        assert resp.status_code == 422


def test_5_missing_values():
    _, payload = _sample_row_payload(0)
    none_val = dict(payload["features"])
    none_val["arrivals_t"] = None
    with pytest.raises(FeatureValidationError):
        MLDemandPredictor.validate_features(none_val)

    with TestClient(app) as client:
        resp = client.post("/ml/predict-demand", json={**payload, "features": none_val})
        assert resp.status_code == 422


def test_6_infinite_and_nan_values():
    _, payload = _sample_row_payload(0)
    for bad in (float("nan"), float("inf"), float("-inf")):
        bad_feats = dict(payload["features"])
        bad_feats["rolling_mean_1h"] = bad
        with pytest.raises(FeatureValidationError):
            MLDemandPredictor.validate_features(bad_feats)

    # JSON serialization rejects raw NaN/Inf, or string "nan"/"inf" via Pydantic/validator
    with TestClient(app) as client:
        bad_feats = dict(payload["features"])
        bad_feats["rolling_mean_1h"] = "nan"
        resp = client.post("/ml/predict-demand", json={**payload, "features": bad_feats})
        assert resp.status_code == 422


def test_7_negative_prediction_handling():
    class _NegativeModel:
        def predict(self, X):
            return np.array([-4.25])

    predictor = MLDemandPredictor()
    predictor.load_models()
    # Replace in-memory model stub on a fresh instance only (never touches disk artifacts)
    for h in HORIZONS:
        predictor.bundles[h] = {**predictor.bundles[h], "model": _NegativeModel()}

    _, payload = _sample_row_payload(0)
    out = predictor.predict(payload["features"])
    assert out["prediction_15m"] == 0.0
    assert out["prediction_30m"] == 0.0
    assert out["prediction_60m"] == 0.0


def test_8_correct_output_and_no_provenance_spoofing():
    _, payload = _sample_row_payload(0)
    with TestClient(app) as client:
        resp = client.post("/ml/predict-demand", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["stop_id"] == payload["stop_id"]
        assert body["route_id"] == payload["route_id"]
        assert body["prediction_timestamp"] == payload["prediction_timestamp"]
        assert body["prediction_15m"] >= 0.0
        assert body["prediction_30m"] >= 0.0
        assert body["prediction_60m"] >= 0.0
        assert body["model_version"] == "rf_demand_v1.0 (v2)"
        assert body["target_interval_semantics"] == TARGET_INTERVAL_SEMANTICS
        assert body["source_provenance"] == "SIMULATED"

        # Caller cannot spoof provenance or inject extra top-level fields
        spoof_payload = {**payload, "source_provenance": "VERIFIED_LIVE"}
        spoof_resp = client.post("/ml/predict-demand", json=spoof_payload)
        assert spoof_resp.status_code == 422


def test_9_feature_order_consistency():
    _, payload = _sample_row_payload(5)
    reversed_features = {k: payload["features"][k] for k in reversed(FEATURE_COLUMNS)}

    with TestClient(app) as client:
        r1 = client.post("/ml/predict-demand", json=payload)
        r2 = client.post("/ml/predict-demand", json={**payload, "features": reversed_features})
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r1.json()["prediction_15m"] == r2.json()["prediction_15m"]
        assert r1.json()["prediction_30m"] == r2.json()["prediction_30m"]
        assert r1.json()["prediction_60m"] == r2.json()["prediction_60m"]


def test_10_offline_vs_api_prediction_parity():
    test_df = pd.read_csv(TEST_CSV_V2)
    bundles = {h: load_saved_model(h, version="v2") for h in HORIZONS}

    with TestClient(app) as client:
        for idx in (0, 25, 100):
            row_df = test_df.iloc[[idx]]
            row = test_df.iloc[idx]
            payload = {
                "stop_id": str(row["stop_id"]),
                "route_id": str(row["route_id"]),
                "prediction_timestamp": str(row["timestamp"]),
                "features": {col: float(row[col]) for col in FEATURE_COLUMNS},
            }
            resp = client.post("/ml/predict-demand", json=payload)
            assert resp.status_code == 200
            api_body = resp.json()

            for h in HORIZONS:
                offline_pred = round(float(predict_with_bundle(bundles[h], row_df)[0]), 4)
                assert api_body[f"prediction_{h}"] == pytest.approx(offline_pred, abs=1e-4)
