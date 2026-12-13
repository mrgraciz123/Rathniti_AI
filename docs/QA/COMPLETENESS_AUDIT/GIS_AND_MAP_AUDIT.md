# Rathniti AI — GIS & Map Intelligence Audit

**Status:** `PARTIAL` (Leaflet rendering & polyline geometry verified; real pedestrian street graph blocked by missing `.osm.pbf`).

- **Map Initialization & CRS:** `frontend/src/components/ui/MapPanel.tsx` uses Leaflet (`1.9.4`) over OpenStreetMap raster tiles (`WGS84` lat/lon).
- **Markers & Escaping:** Simulated vehicles (`RTH-101..105`) and stops render via `mapVehicleEligibility` + `escapeMapText` (XSS-safe HTML escaping verified in `mapVehicleEligibility.test.mjs`).
- **Journey Geometry (`frontend/src/utils/journeyMapGeometry.mjs`):**
  - `BUS` legs render solid green (`#315B46`) polylines following stop sequences.
  - `METRO` legs render solid saffron (`#E58A27`) polylines with `SIMULATED` provenance.
  - `WALK` legs render dashed connectors explicitly labeled approximate straight-line when `walking_graph_imported=false`.
  - Missing/invalid coordinates return `null` without fabricating geometry (`journeyMapGeometry.test.mjs`).
- **Limitations:**
  - `BUS` / `METRO` polylines connect ordered stop coordinates straight-line (GTFS `shapes.txt` is not imported in `gtfs_dev_fixture`).
  - `.leaflet-container` lacks `role="region"` and `aria-label` (`P3-002`).
  - Tile loading depends on external `tile.openstreetmap.org` availability.
