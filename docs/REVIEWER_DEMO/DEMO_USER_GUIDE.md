# Rathniti AI — Reviewer Demo User Guide & 90-Second Script

## 90-Second Demonstration Script
1. **0:00–0:15 — Understand the System (`Operator -> How It Works`)**:
   - Switch to **Sanchaalan (Operator)** mode and open **How It Works** to see how transport data, ML demand forecasting, heuristic allocation, and provenance labels (`SIMULATED` vs `OFFICIAL_STATIC` vs `UNVERIFIED`) fit together.
2. **0:15–0:45 — Run ML Demand Forecast (`Operator -> Route Analytics`)**:
   - Select a **Simulated Transport Route** (e.g., `LCTSL-101`), a **Bus Stop** (e.g., `Charbagh Bus Station (LCTSL-101-1)`), and a **Historical Simulation Timestamp** (e.g., `2026-09-24 08:00:00`).
   - Click **Generate Demand Forecast** to view server-computed `t+15m`, `t+30m`, and `t+60m` single-interval predictions (`SIMULATED · HISTORICAL REPLAY`).
3. **0:45–1:05 — Inspect Simulated Fleet (`Operator -> Live Fleet` & `Network Map`)**:
   - Inspect the 5 simulated buses (`RTH-101`..`RTH-105`), their assigned routes, availability status, simulated coordinates, and utilization.
4. **1:05–1:30 — Compare Baseline vs Heuristic Allocation (`Operator -> Optimisation`)**:
   - Toggle **Peak** vs **Off-Peak** and click **Run Optimisation** to compare baseline vs projected wait times and corridor allocations (explicitly labelled **Prototype Heuristic Allocation**).
