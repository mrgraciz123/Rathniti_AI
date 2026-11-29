"""
Day 4 — Baseline Models & Random Forest Training for Rathniti ML v1.0.

Trains three independent RandomForestRegressor models (15m, 30m, 60m) strictly
on Day 3 train_features.csv and evaluates them against three baselines on the
untouched chronological test_features.csv split:
1. Mean baseline (DummyRegressor(strategy="mean"))
2. Persistence baseline (arrivals_t)
3. Previous-day same-slot baseline (arrivals_same_slot_prev_day)
4. Random Forest Regressor (n_estimators=100, max_depth=12, min_samples_leaf=2, random_state=42)

Day 4.3 addition:
  --v2 flag loads point-in-time corrected datasets (_v2.csv) and saves models
  as demand_rf_{horizon}_v2.joblib.  v1 artefacts are NEVER overwritten.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ML_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ML_DIR / "data" / "processed"
TRAIN_CSV = PROCESSED_DIR / "train_features.csv"
TEST_CSV = PROCESSED_DIR / "test_features.csv"
METADATA_JSON = PROCESSED_DIR / "feature_metadata.json"

# v2 paths — Day 4.3 point-in-time corrected artefacts (v1 is NEVER overwritten)
TRAIN_CSV_V2 = PROCESSED_DIR / "train_features_v2.csv"
TEST_CSV_V2 = PROCESSED_DIR / "test_features_v2.csv"
METADATA_JSON_V2 = PROCESSED_DIR / "feature_metadata_v2.json"

SAVED_MODELS_DIR = ML_DIR / "saved_models"
EVAL_DIR = ML_DIR / "evaluation"

HORIZONS = {
    "15m": "target_arrivals_15m",
    "30m": "target_arrivals_30m",
    "60m": "target_arrivals_60m",
}

MODEL_VERSION = "rf_demand_v1.0"
RF_PARAMS = {
    "n_estimators": 100,
    "max_depth": 12,
    "min_samples_leaf": 2,
    "random_state": 42,
    "n_jobs": -1,
}


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and R2."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(mean_squared_error(y_true, y_pred) ** 0.5)
    r2 = float(r2_score(y_true, y_pred))
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4)}


def predict_with_bundle(bundle: dict, features_df: pd.DataFrame) -> np.ndarray:
    """Enforce exact training feature column order and non-negative predictions."""
    expected_cols: list[str] = bundle["feature_columns"]
    missing = [c for c in expected_cols if c not in features_df.columns]
    if missing:
        raise ValueError(f"Missing required feature columns: {missing}")
    ordered_x = features_df[expected_cols]
    raw_pred = bundle["model"].predict(ordered_x)
    return np.clip(raw_pred, 0.0, None)


def load_saved_model(horizon: str, version: str = "v1") -> dict:
    """Load persisted model bundle (.joblib) for a given horizon ('15m', '30m', '60m').

    Args:
        horizon: One of '15m', '30m', '60m'.
        version: 'v1' (default) loads demand_rf_{horizon}.joblib,
                 'v2' loads demand_rf_{horizon}_v2.joblib.
    """
    if version == "v2":
        path = SAVED_MODELS_DIR / f"demand_rf_{horizon}_v2.joblib"
    else:
        path = SAVED_MODELS_DIR / f"demand_rf_{horizon}.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Saved model not found: {path}")
    return joblib.load(path)


def train_and_evaluate(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_columns: list[str],
    train_date_range: list[str],
    save_artifacts: bool = True,
    model_suffix: str = "",
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, dict]]:
    """Fit baselines and Random Forest for all three horizons on train_df, evaluate on test_df.

    Args:
        model_suffix: Appended to saved model/metric filenames.
                      '' for v1 (demand_rf_15m.joblib),
                      '_v2' for v2 (demand_rf_15m_v2.joblib).
    """
    """Fit baselines and Random Forest for all three horizons on train_df, evaluate on test_df.

    Args:
        model_suffix: Appended to saved model/metric filenames.
                      '' for v1 (demand_rf_15m.joblib),
                      '_v2' for v2 (demand_rf_15m_v2.joblib).
    """
    if train_df["service_date"].max() >= test_df["service_date"].min():
        raise ValueError("Train/test chronological leakage detected!")

    X_train = train_df[feature_columns]
    X_test = test_df[feature_columns]

    overall_rows: list[dict] = []
    route_rows: list[dict] = []
    bundles: dict[str, dict] = {}

    if save_artifacts:
        SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        EVAL_DIR.mkdir(parents=True, exist_ok=True)

    for horizon, target_col in HORIZONS.items():
        y_train = train_df[target_col].to_numpy()
        y_test = test_df[target_col].to_numpy()

        # 1. Mean baseline
        dummy = DummyRegressor(strategy="mean")
        dummy.fit(X_train, y_train)
        pred_mean = np.clip(dummy.predict(X_test), 0.0, None)

        # 2. Persistence baseline (arrivals_t)
        pred_persist = np.clip(test_df["arrivals_t"].to_numpy(dtype=float), 0.0, None)

        # 3. Previous-day same-slot baseline
        pred_prev_day = np.clip(
            test_df["arrivals_same_slot_prev_day"].to_numpy(dtype=float), 0.0, None
        )

        # 4. Random Forest Regressor
        rf = RandomForestRegressor(**RF_PARAMS)
        rf.fit(X_train, y_train)
        bundle = {
            "model": rf,
            "model_version": MODEL_VERSION,
            "training_date_range": train_date_range,
            "feature_columns": list(feature_columns),
            "prediction_horizon": horizon,
            "target_column": target_col,
            "random_seed": RF_PARAMS["random_state"],
            "provenance": "SIMULATED",
        }
        pred_rf = predict_with_bundle(bundle, X_test)
        bundles[horizon] = bundle

        model_preds = {
            "mean_baseline": pred_mean,
            "persistence_baseline": pred_persist,
            "prev_day_baseline": pred_prev_day,
            "random_forest": pred_rf,
        }

        for model_name, preds in model_preds.items():
            m = compute_metrics(y_test, preds)
            overall_rows.append(
                {
                    "horizon": horizon,
                    "target_column": target_col,
                    "model": model_name,
                    "mae": m["mae"],
                    "rmse": m["rmse"],
                    "r2": m["r2"],
                    "test_rows": len(y_test),
                    "provenance": "SIMULATED",
                }
            )

            # Route-wise breakdown
            for route_id, idx in test_df.groupby("route_id").groups.items():
                pos = test_df.index.get_indexer(idx)
                rm = compute_metrics(y_test[pos], preds[pos])
                route_rows.append(
                    {
                        "horizon": horizon,
                        "route_id": str(route_id),
                        "model": model_name,
                        "mae": rm["mae"],
                        "rmse": rm["rmse"],
                        "r2": rm["r2"],
                        "rows": len(pos),
                    }
                )

        if save_artifacts:
            model_path = SAVED_MODELS_DIR / f"demand_rf_{horizon}{model_suffix}.joblib"
            meta_path = SAVED_MODELS_DIR / f"demand_rf_{horizon}{model_suffix}_meta.json"
            joblib.dump(bundle, model_path)
            meta_only = {k: v for k, v in bundle.items() if k != "model"}
            meta_only["rf_params"] = RF_PARAMS
            meta_path.write_text(json.dumps(meta_only, indent=2), encoding="utf-8")

    metrics_df = pd.DataFrame(overall_rows)
    route_df = pd.DataFrame(route_rows)

    if save_artifacts:
        metrics_df.to_csv(EVAL_DIR / f"day4_model_metrics{model_suffix}.csv", index=False)
        route_df.to_csv(EVAL_DIR / f"day4_route_metrics{model_suffix}.csv", index=False)

    return metrics_df, route_df, bundles


def main() -> None:
    import sys

    use_v2 = "--v2" in sys.argv
    if use_v2:
        # Day 4.3: load point-in-time corrected datasets; save v2 model artefacts
        meta = json.loads(METADATA_JSON_V2.read_text(encoding="utf-8"))
        train_df = pd.read_csv(TRAIN_CSV_V2)
        test_df = pd.read_csv(TEST_CSV_V2)
        model_suffix = "_v2"
        label = "v2 (point-in-time corrected)"
    else:
        # Original v1 behaviour
        meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
        train_df = pd.read_csv(TRAIN_CSV)
        test_df = pd.read_csv(TEST_CSV)
        model_suffix = ""
        label = "v1 (original)"

    metrics_df, route_df, bundles = train_and_evaluate(
        train_df=train_df,
        test_df=test_df,
        feature_columns=meta["feature_columns"],
        train_date_range=meta["train_date_range"],
        save_artifacts=True,
        model_suffix=model_suffix,
    )

    print(f"=== Day 4 Model Evaluation [{label}] (Test Split: SIMULATED) ===")
    print(metrics_df.to_string(index=False))

    print(f"\n=== Top 8 Feature Importances (15m Random Forest) [{label}] ===")
    rf_15 = bundles["15m"]["model"]
    imp = pd.Series(rf_15.feature_importances_, index=meta["feature_columns"]).sort_values(ascending=False)
    print(imp.head(8).round(4).to_string())

    print(f"\n=== Route-wise Random Forest Performance [{label}] ===")
    print(route_df[route_df["model"] == "random_forest"].to_string(index=False))


if __name__ == "__main__":
    main()
