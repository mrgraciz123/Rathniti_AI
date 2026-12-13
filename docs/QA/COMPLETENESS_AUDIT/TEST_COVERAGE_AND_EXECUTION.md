# Rathniti AI — Test Coverage & Execution Evidence

**Status:** `COMPLETE` (All automated backend, frontend unit, lint, build, and Playwright E2E suites executed and passing on `2026-12-13`).

| Suite | Command | Executed Result | Coverage Scope |
| :--- | :--- | :---: | :--- |
| **Backend Pytest** | `.venv\Scripts\python.exe -m pytest backend/tests/ -q` | **`297 passed, 1 warning in 36.60s`** | Security, production isolation, vehicles, GPS, ETA, optimizer (`12`), walking M3 (`43`), RAPTOR regressions (`7`), multimodal & sustainability (`4`), ML |
| **Frontend Lint** | `npm --prefix frontend exec oxlint` | **`0 warnings, 0 errors` (`34` files)** | React hooks (`set-state-in-effect`), TypeScript & JS rules |
| **Frontend Unit Tests** | `npm --prefix frontend test` | **`11/11 passed` (`113.69 ms`)** | `dataAvailability.test.mjs`, `mapVehicleEligibility.test.mjs`, `journeyMapGeometry.test.mjs` |
| **Frontend Build** | `npm --prefix frontend run build` | **`tsc -b && vite build` (`1.58s`)** | Strict TypeScript compilation + Vite production bundle (`946.85 kB`) |
| **Playwright E2E (All Specs)** | `npm --prefix frontend exec playwright -- test --config=frontend/playwright.config.ts` | **`7 passed (58.8s)`** | `multimodal_acceptance.spec.ts` (`3/3`: Explore, 10 Journey cases, Harit Safar, Sanchaalan Sustainability, 7 viewports) + `phase3_qa.spec.ts` (`4/4`) |
| **Lighthouse / `axe-core`** | — | `NOT TESTED` | `lighthouse` CLI and `axe-core` not installed |
