"""
Day 7 — ML Demand Prediction Loader & Inference Service (Inference-Only).

Loads the three Day 4.3 v2 Random Forest model bundles:
- demand_rf_15m_v2.joblib
- demand_rf_30m_v2.joblib
- demand_rf_60m_v2.joblib

Validates metadata, feature names, and exact 21-feature ordering, rejects
NaN/Inf/missing/extra features, enforces non-negative outputs, and derives
provenance strictly from trusted server-side model metadata ("SIMULATED").
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.ml.preprocessing.prepare_features import FEATURE_COLUMNS
from backend.ml.training.train_demand import (
    HORIZONS,
    SAVED_MODELS_DIR,
    load_saved_model,
    predict_with_bundle,
)

TARGET_INTERVAL_SEMANTICS = (
    "Each horizon predicts passenger arrivals in a single future 15-minute interval "
    "at t + horizon (15m, 30m, 60m), not cumulative passengers across the horizon."
)


class ModelLoadError(RuntimeError):
    """Raised when one or more v2 ML model bundles are missing or incompatible."""


class FeatureValidationError(ValueError):
    """Raised when input features fail schema, finiteness, or ordering checks."""


class MLDemandPredictor:
    """Reusable inference-only service for v2 Random Forest demand models."""

    def __init__(self, models_dir: Path | None = None) -> None:
        self.models_dir = models_dir or SAVED_MODELS_DIR
        self.bundles: dict[str, dict[str, Any]] = {}
        self.loaded: bool = False
        self.load_error: str | None = None
        self.model_version: str | None = None
        self.provenance: str = "SIMULATED"

    def load_models(self) -> None:
        """Load and validate all three v2 Random Forest bundles once at startup."""
        loaded_bundles: dict[str, dict[str, Any]] = {}
        versions: set[str] = set()
        provenances: set[str] = set()

        try:
            for horizon, target_col in HORIZONS.items():
                if self.models_dir == SAVED_MODELS_DIR:
                    bundle = load_saved_model(horizon, version="v2")
                else:
                    import joblib

                    path = self.models_dir / f"demand_rf_{horizon}_v2.joblib"
                    if not path.exists():
                        raise FileNotFoundError(f"Saved model not found: {path}")
                    bundle = joblib.load(path)

                self._validate_bundle(bundle, horizon=horizon, expected_target=target_col)

                # Cross-check companion _meta.json if present
                meta_path = self.models_dir / f"demand_rf_{horizon}_v2_meta.json"
                if meta_path.exists():
                    meta_json = json.loads(meta_path.read_text(encoding="utf-8"))
                    if meta_json.get("feature_columns") != FEATURE_COLUMNS:
                        raise ModelLoadError(
                            f"Metadata feature_columns mismatch in {meta_path.name}"
                        )
                    if meta_json.get("provenance") != "SIMULATED":
                        raise ModelLoadError(
                            f"Untrusted provenance in {meta_path.name}: {meta_json.get('provenance')}"
                        )

                loaded_bundles[horizon] = bundle
                versions.add(str(bundle["model_version"]))
                provenances.add(str(bundle["provenance"]))

            if len(versions) != 1 or len(provenances) != 1:
                raise ModelLoadError("Inconsistent model_version or provenance across horizons.")

            self.bundles = loaded_bundles
            self.model_version = next(iter(versions))
            self.provenance = next(iter(provenances))
            self.loaded = True
            self.load_error = None
        except Exception as exc:
            self.bundles = {}
            self.loaded = False
            self.load_error = str(exc)
            raise ModelLoadError(f"Failed to load v2 ML models: {exc}") from exc

    @staticmethod
    def _validate_bundle(bundle: Any, horizon: str, expected_target: str) -> None:
        if not isinstance(bundle, dict):
            raise ModelLoadError(f"Model bundle for {horizon} is not a dict.")

        required_keys = {
            "model",
            "model_version",
            "feature_columns",
            "prediction_horizon",
            "target_column",
            "provenance",
        }
        missing = required_keys - set(bundle.keys())
        if missing:
            raise ModelLoadError(f"Bundle for {horizon} missing keys: {sorted(missing)}")

        if not hasattr(bundle["model"], "predict"):
            raise ModelLoadError(f"Bundle model for {horizon} does not implement predict().")

        if bundle["prediction_horizon"] != horizon:
            raise ModelLoadError(
                f"Horizon mismatch: expected {horizon}, got {bundle['prediction_horizon']}"
            )

        if bundle["target_column"] != expected_target:
            raise ModelLoadError(
                f"Target mismatch for {horizon}: expected {expected_target}, got {bundle['target_column']}"
            )

        if list(bundle["feature_columns"]) != list(FEATURE_COLUMNS):
            raise ModelLoadError(
                f"Feature schema/order mismatch for {horizon}."
            )

        if bundle["provenance"] != "SIMULATED":
            raise ModelLoadError(
                f"Unexpected provenance for {horizon}: {bundle['provenance']}"
            )

    @staticmethod
    def validate_features(features: dict[str, Any]) -> pd.DataFrame:
        """Validate exact 21-feature schema, finiteness, and ordering."""
        if not isinstance(features, dict):
            raise FeatureValidationError("features must be a key-value mapping.")

        expected_set = set(FEATURE_COLUMNS)
        provided_set = set(features.keys())

        missing = sorted(expected_set - provided_set)
        extra = sorted(provided_set - expected_set)
        if missing or extra:
            parts = []
            if missing:
                parts.append(f"missing={missing}")
            if extra:
                parts.append(f"unexpected={extra}")
            raise FeatureValidationError(
                f"Invalid feature set (expected {len(FEATURE_COLUMNS)} features, got {len(features)}): "
                + ", ".join(parts)
            )

        ordered_row: dict[str, float] = {}
        for col in FEATURE_COLUMNS:
            raw_val = features[col]
            if raw_val is None or isinstance(raw_val, bool):
                raise FeatureValidationError(f"Feature '{col}' has invalid value: {raw_val!r}")
            try:
                num = float(raw_val)
            except (TypeError, ValueError) as exc:
                raise FeatureValidationError(
                    f"Feature '{col}' must be numeric, got {raw_val!r}"
                ) from exc
            if not math.isfinite(num):
                raise FeatureValidationError(
                    f"Feature '{col}' must be finite (no NaN or Inf), got {raw_val!r}"
                )
            ordered_row[col] = num

        # Construct DataFrame strictly in FEATURE_COLUMNS order
        return pd.DataFrame([ordered_row], columns=FEATURE_COLUMNS)

    def predict(self, features: dict[str, Any]) -> dict[str, Any]:
        """Run all three horizon predictions on a validated 21-feature vector."""
        if not self.loaded:
            raise ModelLoadError(self.load_error or "v2 ML models are not loaded.")

        feature_df = self.validate_features(features)

        preds: dict[str, float] = {}
        for horizon in HORIZONS:
            bundle = self.bundles[horizon]
            arr = predict_with_bundle(bundle, feature_df)
            val = float(np.clip(arr[0], 0.0, None))
            preds[horizon] = round(val, 4)

        return {
            "prediction_15m": preds["15m"],
            "prediction_30m": preds["30m"],
            "prediction_60m": preds["60m"],
            "model_version": f"{self.model_version} (v2)",
            "target_interval_semantics": TARGET_INTERVAL_SEMANTICS,
            "source_provenance": self.provenance,
        }


ml_demand_predictor = MLDemandPredictor()
