# Rathniti AI — Emissions & Traffic-Impact Methodology

**Document Status:** Prototype Estimation Specification (`ESTIMATED` / `SIMULATED` — not measured tailpipe, traction-meter, or traffic-count telemetry).

---

## 1. System Boundaries (TTW vs WTW / Scope-2)
- **Bus (`BUS`) & Private Car Baseline:** **Tank-to-Wheel (TTW)** operational tailpipe boundary. Upstream Well-to-Tank (WTT) fuel extraction, refining, and transport losses are excluded.
- **Electric Metro (`METRO`):** **Scope-2 operational grid-electricity** boundary (traction electricity generation emissions). Upstream power-plant fuel supply and T&D losses beyond the grid factor are excluded.
- **Walking (`WALK`):** Zero direct tailpipe or traction emissions (`0.0 g CO₂e/pkm`).

---

## 2. Configured Emission Factors & Dated Reference Benchmarks

| Mode / Baseline | Factor (`g CO₂e/pkm`) | Occupancy Assumption | Dated Reference Benchmark (`CONFIGURABLE_ESTIMATE`) |
| :--- | :---: | :---: | :--- |
| **Bus (`BUS`)** | `68.0` | `30.0` pax / bus | India Specific Transport Emission Factors / WRI India (2015) urban bus TTW benchmark |
| **Metro (`METRO`)** | `28.0` | `180.0` pax / train | CEA *CO₂ Baseline Database for the Indian Power Sector* v19.0 (2023) grid factor context |
| **Walking (`WALK`)** | `0.0` | — | Zero direct operational emissions |
| **Private Car Baseline** | `142.0` | `1.3` pax / vehicle | WRI India (2015) / MoRTH urban passenger car TTW baseline |

> **Important:** These are configurable prototype benchmark values, **not** independently measured LCTSL fleet tailpipe or UPMRC traction-meter telemetry.

---

## 3. Per-Journey CO₂e Accounting & Avoided-Trip Fail-Closed Rules
- Physical leg distances (`km`) are summed **once per leg** (`bus_km`, `metro_km`, `walk_km`). Transfers never double-count transit distance or trip counts.
- **Motorized Transit Journeys (`bus_km + metro_km > 0`):**
  - `public_transport_co2_kg = (bus_km * 68.0 + metro_km * 28.0) / 1000.0`
  - `baseline_private_co2_kg = ((bus_km + metro_km + walk_km) * 142.0) / 1000.0`
  - `co2_saved_kg = baseline_private_co2_kg - public_transport_co2_kg`
  - `estimated_private_trips_avoided = 1.0 / 1.3 ≈ 0.77` vehicle trips; `estimated_vkt_avoided_km = transit_km / 1.3`.
- **Walking-Only Journeys (`bus_km + metro_km == 0`):**
  - `public_transport_co2_kg = 0.0`, while `baseline_private_co2_kg`, `co2_saved_kg`, `estimated_private_trips_avoided`, and `estimated_vkt_avoided_km` return **`UNAVAILABLE`** (`None`). Short pedestrian trips are **not** credited as replaced private car trips without mode-choice survey data.
- **Zero-Distance Journeys:** `public_transport_co2_kg = 0.0`, `co2_saved_kg = 0.0`, and `avoided_trips_status = "UNAVAILABLE"`.
- **Missing Emission Factors:** Returns `availability = "UNAVAILABLE"` instead of fabricating figures.

---

## 4. Operator Network Hourly Derivation (`GET /api/sustainability/overview`)
- The aggregate hourly CO₂e avoided figure (e.g. `694.97 kg/hr` in demo peak mode) is derived as:  
  `sum_over_simulated_corridors(hourly_pax * avg_trip_km * (142 - mode_factor_g_per_pkm) / 1000)`
- It is a **simulated corridor estimate**, **not** a measured citywide emissions or congestion reduction.
