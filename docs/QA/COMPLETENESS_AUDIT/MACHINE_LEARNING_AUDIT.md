# Rathniti AI — Machine Learning Completeness Audit

**Status:** `SIMULATED` (End-to-end inference pipeline verified; trained on synthetic data; isolated from live operations).

- **Model Artifacts (`backend/ml/saved_models/`):**
  - Three Random Forest v2 bundles (`demand_rf_15m_v2.joblib`, `30m`, `60m`) + companion `_meta.json` files (`n_estimators=100`, `max_depth=12`, `min_samples_leaf=2`, `random_state=42`).
  - **Training Dataset:** Synthetic dataset spanning `2026-09-02` to `2026-09-23` (`provenance="SIMULATED"`).
- **Feature Engineering (`21` features):** `hour`, `minute`, `day_of_week`, `is_weekend`, `is_peak`, `sin_time_of_day`, `cos_time_of_day`, `scheduled_headway_minutes`, `arrivals_t`, `boardings_t`, `load_t`, `arrivals_lag_15m..60m`, `rolling_mean_1h`, `rolling_std_1h`, `arrivals_delta_15m`, `arrivals_same_slot_prev_day`, `stop_hist_mean_arrivals`, `stop_hist_std_arrivals`.
- **Runtime Loading & Validation (`demand_predictor.py`):**
  - Loaded once at FastAPI `lifespan` startup; cross-checks `FEATURE_COLUMNS`, `provenance == "SIMULATED"`, finiteness (rejects `NaN`/`Inf`), and non-negative predictions.
- **API & Frontend Integration (`router.py`, `DemandAnalytics.tsx`):**
  - `GET /ml/demo-catalog` & `POST /ml/demo-forecast` replay rows from `test_features_v2.csv` in `DemandAnalytics.tsx`.
  - `POST /ml/predict-demand` exists for raw 21-feature inference (blocked `403` in demo mode; unused by frontend).
  - **Gap:** Predictions are historical synthetic replays and are not automatically fed into `/api/optimize` UI runs.
