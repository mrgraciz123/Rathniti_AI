# Routing Data Provenance

Every response carries explicit provenance metadata:

| Label | Meaning | Where Used |
| :--- | :--- | :--- |
| `OFFICIAL_STATIC` | Published agency timetables (`LCTSL-101` or verified GTFS) | `RouteDB`, `TimetableDB`, verified `TransitRouteDB` |
| `AUTHORIZED_LIVE` | Verified live partner AVL/GPS telemetry | `gps_service.py` (when provider credentials active) |
| `MANUAL_VERIFIED` | Field-surveyed ground truth | Stop-level boarding tallies (`DemandSurveyDB`) |
| `SIMULATED` | Synthetic prototype fixtures | `RTH-101..105`, `gtfs_dev_fixture`, `METRO-LKO-NS`, RF v2 replay |
| `UNVERIFIED` | Unlicensed / unvalidated external datasets | Quarantined community GTFS (`bus.zip`) |
| `UNAVAILABLE` | No reliable data or graph imported | Production without feeds, unimported OSM walking graph |
