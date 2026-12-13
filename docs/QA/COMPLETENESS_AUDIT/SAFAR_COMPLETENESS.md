# Rathniti AI — Safar (Passenger Application) Completeness Audit

**Overall Dimension Status:** `FUNCTIONAL` (Demo-ready with `SIMULATED` data; `7/7` Playwright E2E specs pass).

| Screen (`frontend/src/components/passenger/`) | Controls & API Integration | Loading / Empty / Error States | Known Gaps / Defects |
| :--- | :--- | :--- | :--- |
| **`PassengerHome.tsx`** | Quick-plan search (`onQuickPlan`), preset corridors, `WeatherPanel` | Handles `isProduction` & empty arrays cleanly | `WeatherPanel` calls `/api/weather/lucknow` which returns `403 DEMO_READ_ONLY` in demo mode (`P3-001`). |
| **`Explore.tsx`** | Fetches `/api/network/multimodal` + `/api/routes` + `/api/passenger/nearby`; `All`/`Stops`/`Corridors` chips & search box | Clean `"No Matching Stops or Routes"` empty state; `isProduction` fallback | Metro coverage is `1` simulated corridor (`8` stations), not full UPMRC network. |
| **`JourneyPlanner.tsx`** | Mode filters (`All Multimodal`, `Bus Only`, `Metro Only`, `Bus + Metro`), `<datalist>` stop autocomplete, `Swap`, `Find Journeys`, scenario recalculation, per-leg CO₂e strip | Loading spinner, `503` error state, `UNAVAILABLE` state, missing OSM graph banner | `.leaflet-container` lacks `role`/`aria-label` (`P3-002`); sessions lost on backend restart (`BUG-002`). |
| **`LiveBusTracking.tsx`** | Fetches `/api/passenger/bus/{id}`, shows simulated ETA & occupancy bar, `Save Corridor` | Handles unavailable/stopped vehicles (`"Stationary — live arrival ETA unavailable"`) | Shows simulated fleet (`RTH-101..105`) only; live GPS is `UNAVAILABLE`. |
| **`MyMobility.tsx`** | Saved corridors & recent searches | Empty state when no saved routes | Persisted in browser `localStorage` only (no user accounts/backend sync). |
| **`HaritSafar.tsx`** | Session cumulative impact cards + Corridor Impact Explorer (`POST /api/journeys/recommend`) | Honest `"No Evaluated Journeys Yet"` empty state; reload resets session; `isProduction` fail-closed | Shows `SIMULATED SESSION ESTIMATES` only; no verified personal commuter trip history. |
| **`WeatherPanel.tsx`** | Fetches `/api/weather/lucknow` when enabled | Degrades cleanly to `Offline` | Triggers `403` console error in demo mode (`P3-001`) because `/api/weather/lucknow` is excluded from `allowed_demo_gets`. |
