# Rathniti AI — Deployment & Release Readiness Audit

**Status:** `PARTIAL` (Deployment configs are valid, but latest local working tree is **not** committed or deployed to `origin/main`).

- **Git State vs `origin/main`:**
  - Current branch: `feat/opportunistic-multimodal-routing` @ `97ddf60` (`0` commits ahead of `origin/main`).
  - **Working Tree:** `116` uncommitted status lines (includes all post-`97ddf60` data-integrity fixes, QA bug fixes, official LCTSL static validation, Metro exposure, Harit Safar, Sustainability APIs, and `ACC-BUG-001..003` fixes).
  - **Impact:** Public Vercel/Railway deployments built from `origin/main` do **not** reflect the current verified local application.
- **Container & PaaS Configuration:**
  - `Dockerfile`: `python:3.12-slim`, `RATHNITI_ENV=demo`, installs `backend/requirements-deploy.txt`, runs `uvicorn backend.main:app --host 0.0.0.0 --port 8000`, healthcheck `/health`.
  - `render.yaml`: `rathniti-demo-api` (`free` plan, `singapore`, `RATHNITI_ENV=demo`, `CORS_ORIGINS` `sync: false`) + `rathniti-demo-frontend` (`static`, `VITE_API_BASE_URL` `sync: false`).
  - `backend/requirements-deploy.txt`: Minimal runtime + ML inference deps (`fastapi`, `uvicorn`, `sqlalchemy`, `networkx`, `numpy`, `scipy`, `pandas`, `scikit-learn`, `joblib`). `osmium` is intentionally excluded (meaning live `.osm.pbf` parsing is not bundled in the slim deploy container).
- **Release Gate:** Do not deploy until the `116` local changes are reviewed, committed, pushed, and `CORS_ORIGINS` / `VITE_API_BASE_URL` are verified against the deployed URLs.
