# Rathniti AI — Render Deployment Guide

## 1. Backend Web Service (`rathniti-api`)
- **Repository**: `https://github.com/mrgraciz123/Rathniti_AI` (branch `main`, after pushing approved changes)
- **Runtime**: `Python 3` (`PYTHON_VERSION=3.12.10`)
- **Root Directory**: *(leave blank — repository root)*
- **Build Command**:
  ```bash
  pip install -r backend/requirements-deploy.txt
  ```
- **Start Command**:
  ```bash
  uvicorn backend.main:app --host 0.0.0.0 --port $PORT
  ```
- **Health Check Path**: `/health`
- **Database Behaviour**: `RATHNITI_ENV=demo` uses `backend/rathniti-demo.db` and automatically runs `init_db()` on a clean ephemeral filesystem with no pre-existing DB file, seeding only `SIMULATED` demo corridors and vehicles (`RTH-101`..`RTH-105`).
- **Memory Note**: The three v2 Random Forest bundles (`demand_rf_{15m,30m,60m}_v2.joblib`, ~61.3 MB combined on disk) load once at startup. Monitor Render Free tier (`512 MB` RAM) during startup.

## 2. Frontend Static Site (`rathniti-web`)
- **Root Directory**: `frontend`
- **Build Command**:
  ```bash
  npm ci && npm run build
  ```
- **Publish Directory**: `dist`
- **Build Environment Variable**:
  - `VITE_API_BASE_URL=https://<your-backend-service>.onrender.com` (embedded at Vite build time; production builds never fall back to `localhost`).

## 3. Post-Deploy CORS Wiring
Once `rathniti-web` has its Render URL, set `CORS_ORIGINS=https://<your-frontend-service>.onrender.com` on `rathniti-api` and redeploy/restart.
