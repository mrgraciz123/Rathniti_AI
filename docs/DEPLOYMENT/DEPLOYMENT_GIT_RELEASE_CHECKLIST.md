# Rathniti AI — Git Release Checklist (Pre-Render Push)

**Safety Verification:**
- `.gitignore` excludes `.env`, `.env.*`, `*.db`, `*.sqlite3`, `*.sqlite`, `.venv/`, `node_modules/`, and `dist/`.
- No secrets, credentials, or local `.db` files are staged.
- Do **not** use `git add .` blindly — stage only the reviewed paths below.

## Exact Files to Commit Before Connecting Render

### Modified Tracked Files
- `backend/main.py`
- `backend/database.py`
- `backend/runtime_config.py`
- `backend/optimizer.py`
- `backend/tests/test_walking_m3.py`
- `frontend/src/apiConfig.ts`
- `frontend/src/App.tsx`
- `frontend/src/components/DemandAnalytics.tsx`
- `frontend/src/components/OptimizationPanel.tsx`

### New Deployment, ML API, Data & Documentation Files
- `backend/requirements-deploy.txt`
- `render.yaml`
- `Dockerfile`
- `frontend/vercel.json`
- `frontend/src/components/operator/HowItWorks.tsx`
- `backend/ml/README.md`
- `backend/ml/models/demand_predictor.py`
- `backend/ml/models/router.py`
- `backend/ml/data/processed/test_features_v2.csv` *(already on `main`)* & `backend/ml/saved_models/demand_rf_{15m,30m,60m}_v2.joblib` *(already on `main`)*
- `backend/ml/preprocessing/ingest_static_lucknow.py`
- `backend/ml/preprocessing/reconcile_lucknow_network.py`
- `backend/ml/preprocessing/observation_schema.py`
- `backend/ml/preprocessing/ingest_observations.py`
- `backend/tests/test_ml_api_day7.py`
- `backend/tests/test_ml_static_data_day8.py`
- `backend/tests/test_ml_reconciliation_day9.py`
- `backend/tests/test_ml_observation_schema_day10.py`
- `backend/tests/test_ml_observation_ingestion_day11.py`
- `backend/tests/test_reviewer_demo_api.py`
- `docs/REVIEWER_DEMO/`
- `docs/DEPLOYMENT/`

*(Note: Review any unrelated UI styling edits in `frontend/src/design/` or `docs/screenshots/` separately before deciding whether to include them in the same commit.)*
