# Rathniti AI — Sanchaalan (Operator Application) Completeness Audit

**Overall Dimension Status:** `FUNCTIONAL` (Advisory demo dashboard with explicit `SIMULATED` / `ESTIMATED` provenance).

| Screen (`frontend/src/components/operator/`) | Backend APIs | Controls Functional vs Read-Only Blocked | Known Gaps |
| :--- | :--- | :--- | :--- |
| **`OperatorOverview.tsx`** | `/api/vehicles`, `/api/routes`, `/api/demand`, `/api/optimize` | `Auto-Advance` & `Step` (`POST /api/simulation/tick`) work; `Reset` disabled in demo (`403`) | Uses simulated fleet & demand; `Step` in demo mode advances positions in-memory without persisting to SQLite. |
| **`LiveFleet.tsx`** | `/api/vehicles` | Filter & vehicle inspection work; vehicle status/route edits blocked (`403`) in demo mode | No real vehicle telemetry feed connected. |
| **`OptimizationPanel.tsx`** | `POST /api/optimize`, `POST /api/optimize/apply` | `Run Optimization` works; `Apply Plan` blocked (`403`) in demo mode | Uses deterministic rule-based heuristic; `/api/optimize` does not automatically pass RF v2 forecasts. |
| **`DemandAnalytics.tsx`** | `/api/demand`, `GET /ml/demo-catalog`, `POST /ml/demo-forecast` | Replays `15m`/`30m`/`60m` RF v2 predictions & renders Recharts bar charts cleanly | Replays historical **simulated** test split (`test_features_v2.csv`), not live passenger counters. |
| **`Sustainability.tsx`** | `GET /api/sustainability/overview` | Displays `694.97 kg/hr` CO₂e avoided, `72.8%` Bus / `27.2%` Metro split, avoided VKT/trips, `5` route rows, & hourly derivation note | `Fuel / Idle Telemetry: Unavailable` (no OBD sensor feed); benchmark factors only. |
| **`DataSources.tsx`** | `/api/health`, `/api/chalo/status`, `/api/walking/data-status`, `/api/road/data-status` | Inspects provenance & adapter states; `Configure`/`Sync` blocked (`403`) in demo mode | Chalo & official GPS adapters remain `NOT_CONFIGURED`. |
| **`HowItWorks.tsx`** | Static documentation view | Readable architecture, provenance, and feature-status tables | None (sprint jargon previously removed). |
