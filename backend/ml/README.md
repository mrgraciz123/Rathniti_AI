# Rathniti AI — ML Workspace

Local-first, zero-budget machine learning workspace added alongside the existing `backend/` services.

## Structure
- `data/` — Local training/validation datasets (synthetic or explicitly provenance-tagged; never committed with PII/secrets).
- `notebooks/` — Exploratory analysis and feature-engineering notebooks.
- `preprocessing/` — Data cleaning, feature extraction, and time-window builders.
- `training/` — Reproducible model training scripts.
- `models/` — Model definitions and inference wrappers.
- `evaluation/` — Backtesting, MAE/RMSE metrics, and drift checks.
- `saved_models/` — Serialized model artifacts (`.joblib` / `.pkl`).

## Installing ML Dependencies (Virtual Environment Only)
```powershell
.venv\Scripts\Activate.ps1
pip install -r backend\requirements-ml.txt
```

---

## Day 7: ML Prediction API (`POST /ml/predict-demand`)

Inference-only FastAPI endpoint backed by the Day 4.3 v2 Random Forest models:
- `backend/ml/saved_models/demand_rf_15m_v2.joblib`
- `backend/ml/saved_models/demand_rf_30m_v2.joblib`
- `backend/ml/saved_models/demand_rf_60m_v2.joblib`

Models are loaded and validated once during FastAPI `lifespan` startup (`backend/main.py` -> `backend/ml/models/demand_predictor.py`). No retraining occurs at startup or request time.

> **Runtime Note**: `backend/runtime_config.py` defaults `RATHNITI_ENV` to `production`, which quarantines simulated endpoints with HTTP `503`. Run the API with `RATHNITI_ENV=development` (or `testing`) for local simulated ML inference.

### Request Schema (`MLPredictDemandRequest`)
- `stop_id` (`string`, non-empty)
- `route_id` (`string`, non-empty)
- `prediction_timestamp` (`string`, valid ISO-8601 timestamp)
- `features` (`object`, exact 21 numeric finite keys matching `FEATURE_COLUMNS` in `backend/ml/preprocessing/prepare_features.py`; missing, extra, `null`, `NaN`, or `Inf` values return `422`)
- Extra top-level fields (such as `source_provenance`) are rejected (`extra="forbid"`).

### Example Request
```json
{
  "stop_id": "LCTSL-101-1",
  "route_id": "LCTSL-101",
  "prediction_timestamp": "2026-09-24T07:00:00",
  "features": {
    "hour": 7.0,
    "minute": 0.0,
    "day_of_week": 3.0,
    "is_weekend": 0.0,
    "is_peak": 0.0,
    "sin_time_of_day": 0.9659258262890683,
    "cos_time_of_day": -0.25881904510252085,
    "scheduled_headway_minutes": 10.0,
    "arrivals_t": 23.0,
    "boardings_t": 21.0,
    "load_t": 21.0,
    "arrivals_lag_15m": 5.0,
    "arrivals_lag_30m": 11.0,
    "arrivals_lag_45m": 13.0,
    "arrivals_lag_60m": 11.0,
    "rolling_mean_1h": 13.0,
    "rolling_std_1h": 6.48074069840786,
    "arrivals_delta_15m": 18.0,
    "arrivals_same_slot_prev_day": 12.0,
    "stop_hist_mean_arrivals": 11.146341463414634,
    "stop_hist_std_arrivals": 6.057000599538238
  }
}
```

### Example Response (`200 OK`, `RATHNITI_ENV=development`)
```json
{
  "stop_id": "LCTSL-101-1",
  "route_id": "LCTSL-101",
  "prediction_timestamp": "2026-09-24T07:00:00",
  "prediction_15m": 14.046,
  "prediction_30m": 16.947,
  "prediction_60m": 17.3111,
  "model_version": "rf_demand_v1.0 (v2)",
  "target_interval_semantics": "Each horizon predicts passenger arrivals in a single future 15-minute interval at t + horizon (15m, 30m, 60m), not cumulative passengers across the horizon.",
  "source_provenance": "SIMULATED"
}
```

### Prediction Semantics, Provenance & Known Limitations
- **Target Semantics**: `prediction_15m`, `prediction_30m`, and `prediction_60m` each represent predicted passenger arrivals in **one future 15-minute interval** at `t + horizon` (not cumulative arrivals). Outputs are clipped to `>= 0.0`.
- **Provenance Handling**: `source_provenance` is derived strictly from trusted server-side model metadata (`"SIMULATED"`). Callers cannot override or spoof provenance labels.
- **Known Limitations**:
  - Models were trained exclusively on synthetic (`SIMULATED`) 30-day data and must not be interpreted as real-world transit accuracy.
  - Callers must supply pre-computed 21-feature vectors matching `prepare_features.py` semantics (the endpoint does not query live GPS or recompute historical windows).
  - High-demand surges (Q4) are compressed toward the mean, and `scheduled_headway_minutes` is constant (`10.0`) in the dev fixture.
