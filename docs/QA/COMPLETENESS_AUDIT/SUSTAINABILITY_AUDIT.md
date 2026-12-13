# Rathniti AI — Green Mobility & Environmental Intelligence Audit

**Status:** `SIMULATED` (Transparent, mathematically consistent, fail-closed estimator; benchmark factors only, no measured telemetry).

- **Emission Factors & System Boundaries (`backend/sustainability_service.py`, `docs/QA/EMISSIONS_METHODOLOGY.md`):**
  - `BUS`: `68.0 g CO₂e/pkm` (`30` pax assumed, TTW tailpipe, WRI India 2015 benchmark).
  - `METRO`: `28.0 g CO₂e/pkm` (`180` pax assumed, Scope-2 grid electricity, CEA v19.0 2023 context).
  - `WALK`: `0.0 g CO₂e/pkm`.
  - `PRIVATE_CAR`: `142.0 g CO₂e/pkm` (`1.3` pax/veh assumed, TTW tailpipe, WRI India 2015 / MoRTH).
- **Integrity Controls Verified:**
  - Sums each physical `JourneyLeg` once (zero double-counting across Bus ↔ Metro transfers).
  - Fails closed (`availability="UNAVAILABLE"`) if any required emission factor or car occupancy is missing/invalid.
  - Walking-only and zero-distance journeys fail closed on avoided-car attribution (`avoided_trips_status="UNAVAILABLE"`, `estimated_private_trips_avoided=None`, `estimated_vkt_avoided_km=None`).
- **Consistency Across Harit Safar & Sanchaalan:**
  - Both use `sustainability_service.py` with identical factors (`68`/`28`/`142` @ `1.3` car occ).
  - `Harit Safar` labels totals `SIMULATED SESSION ESTIMATES` and resets cleanly on reload.
  - `Sustainability.tsx` discloses the exact hourly derivation formula (`sum(hourly_pax * avg_trip_km * (142 - mode_factor) / 1000)` = `694.97 kg/hr` in demo peak mode) and states it is not a measured citywide reduction.
- **Limitation:** Factors are configurable prototype benchmarks, not measured Lucknow LCTSL/UPMRC telemetry; no OBD/fuel sensor feed is connected.
