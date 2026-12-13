# Bus Trajectory & Arrival Prediction

Implemented in `backend/routing/trajectory.py` (`BusTrajectoryPredictor`).

## Method
- Anchors the vehicle to its closest stop along `StopDB` (`order_by(StopDB.sequence)`) and predicts only upcoming stops (`stops[closest_idx:]`), preventing predictions beyond the known route.
- For moving vehicles (`speed_kmph > 0` and status not in `IDLE`, `STOPPED`, `MAINTENANCE`), computes cumulative segment distances along the stop sequence and derives `eta_minutes`, `predicted_arrival`, and `estimated_delay_seconds` relative to a `25.0 km/h` nominal corridor speed.
- Computes evidence-based `confidence` from telemetry provenance (`AUTHORIZED_LIVE`, `SIMULATED`, etc.) and age decay.
- For stationary or unmeasured vehicles, returns `predicted_arrival=None`, `confidence=None`, and `availability="UNAVAILABLE"`.
- Never labels `SIMULATED` vehicle positions as `AUTHORIZED_LIVE`.
