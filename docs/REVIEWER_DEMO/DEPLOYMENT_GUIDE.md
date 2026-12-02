# Rathniti AI — Reviewer Demo Deployment Guide

## 1. Local Demo Startup (Windows PowerShell)
```powershell
# Terminal 1: FastAPI Backend in isolated read-only demo mode
$env:RATHNITI_ENV="demo"
$env:CORS_ORIGINS="http://127.0.0.1:5173,http://localhost:5173"
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2: React Frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

## 2. Cloud Deployment Configs Included
- **`Dockerfile`**: Containerized FastAPI backend (`RATHNITI_ENV=demo`, healthcheck on `/health`).
- **`render.yaml`**: Render Blueprint deploying `rathniti-demo-api` (FastAPI) and `rathniti-demo-frontend` (Vite static site).
- **`frontend/vercel.json`**: Vercel SPA rewrite config (set `VITE_API_BASE_URL` to your deployed backend URL, and set `CORS_ORIGINS` on the backend to your deployed frontend URL).

## 3. Current External Deployment Blocker
- **Exact Blocker**: No cloud hosting CLI (`vercel`, `netlify`, `flyctl`, `railway`, `docker`, `cloudflared`) or authenticated hosting account credentials are available in this local environment.
- **Required Setup**: Push the approved branch to GitHub and connect it to Render (`render.yaml`) or Vercel (`frontend/vercel.json`) + Docker host, setting `RATHNITI_ENV=demo`, `CORS_ORIGINS=<public-frontend-url>`, and `VITE_API_BASE_URL=<public-backend-url>`.
