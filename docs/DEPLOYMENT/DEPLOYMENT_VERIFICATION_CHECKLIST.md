# Rathniti AI — Deployment Verification Checklist

Run these checks after Render deploys both `rathniti-api` and `rathniti-web`:

- [ ] `https://<backend>.onrender.com/health` returns `HTTP 200` with `"mode": "demo"` and `"provider_connected": false`.
- [ ] `https://<backend>.onrender.com/docs` opens Swagger UI.
- [ ] `https://<backend>.onrender.com/api/providers` and `POST /api/optimize/apply` return `HTTP 403` (`DEMO_READ_ONLY`).
- [ ] `https://<frontend>.onrender.com` loads cleanly with zero `localhost` / `127.0.0.1` or CORS errors in browser DevTools Console.
- [ ] **How It Works** tab opens and renders the plain-language guide & feature completion matrix.
- [ ] **Route Analytics -> Stop-Level Demand Forecast**: selecting `LCTSL-101`, `LCTSL-101-1`, and a historical timestamp returns `15m`, `30m`, and `60m` forecasts tagged `SIMULATED · HISTORICAL_SIMULATED_REPLAY`.
- [ ] **Live Fleet & Network Map**: displays the 5 `SIMULATED` buses (`RTH-101`..`RTH-105`) with `SIMULATED` provenance labels.
- [ ] **Optimisation**: clicking **Run Optimisation** returns before/after wait comparison explicitly labelled as a prototype heuristic.
- [ ] Browser refresh on any tab works without a 404.
