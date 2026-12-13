# Rathniti AI — Prioritized Remediation Roadmap (Top 20 Items)

1. **Review & commit local working tree (`GAP-001`)** on `feat/opportunistic-multimodal-routing` and sync to `origin/main` after user approval.
2. **Verify Vercel + Railway deployment** with updated `VITE_API_BASE_URL` and `CORS_ORIGINS` after push.
3. **Import a bounded Lucknow `.osm.pbf` pedestrian extract (`BUG-005`)** via `POST /api/walking/import` once a verified local extract is obtained.
4. **Gate `WeatherPanel.tsx` in demo mode (`P3-001`)** (or allowlist `/api/weather/lucknow` in `demo` mode) to eliminate `403` browser console errors.
5. **Add `role="region"` and `aria-label="Lucknow Transit Map"` (`P3-002`)** to `.leaflet-container` in `MapPanel.tsx`.
6. **Code-split heavy vendor chunks (`recharts` / `leaflet`) (`GAP-006`)** in Vite to reduce `946.85 kB` main bundle below `500 kB`.
7. **Wire RF v2 forecasts optionally into `/api/optimize` (`GAP-004`)** so operators can toggle `"Include ML Demand Forecast"` in `OptimizationPanel.tsx`.
8. **Run `axe-core` + Lighthouse CLI audits (`GAP-007`)** against local `vite preview` and record scores.
9. **Add SQLite-backed journey session persistence (`BUG-002`)** with TTL cleanup if cross-restart session continuity is required.
10. **Deprecate or remove unused legacy endpoints (`GAP-005`)** (e.g., `/api/passenger/journey-plan` superseded by `/api/journeys/recommend`).
11. **Normalize `gtfs_dev_fixture` Route 101 headways (`9 min`, `06:15–20:00`)** if closer alignment with `citybus.upgov.net/time-table` is desired for demo.
12. **Add stop-sequence coordinates for remaining official LCTSL routes (`2–22`)** only when verified from official GIS/GTFS sources.
13. **Import GTFS `shapes.txt`** (when official shapes exist) so Bus/Metro polylines follow road/track curves instead of stop-to-stop straight segments.
14. **Build SafeComm phone GPS test client (Milestone 7)** with explicit consent & offline queue deduplication.
15. **Pursue authorized LCTSL / eCityBus / UPMRC data partnership (Milestone 9)** for real-time GPS & official Metro GTFS.
16. **Add OR-Tools MILP solver benchmark (Milestone 6)** alongside `FleetOptimizer` once verified fleet/depot constraints are defined.
17. **Calibrate emission factors (`68`/`28`/`142 g/pkm`)** with local LCTSL fuel-efficiency & UPMRC traction energy records when available.
18. **Replace synthetic ML RF v2 training split** with empirical boarding/ticketing counts once authorized data exists.
19. **Add backend `mypy` / `ruff` CI checks** to match frontend `tsc -b` + `oxlint` strictness.
20. **Add automated Playwright CI workflow** running against ephemeral SQLite demo instances on PRs.
