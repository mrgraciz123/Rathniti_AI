# Day 8 — Static Transport Data Source Inventory

## 1. Official LCTSL Published Timetable (`OFFICIAL_STATIC`)
- **URL**: `https://citybus.upgov.net/time-table`
- **Retrieved (UTC)**: `2026-11-29T16:46:30.094854+00:00`
- **SHA-256**: `11669f72d98ee79c3983cc1c78678178c15bf7c278fdb2d59f0a1d41f23ffda8`
- **Routes Parsed**: `22`
- **Depots**: `['Dubagga', 'Gomti Nagar']`

## 2. Community Lucknow GTFS (`UNVERIFIED`)
- **Repository**: `https://github.com/reclaimchennai/India_GTFS` (`uttar-pradesh/lucknow/bus.zip`)
- **SHA-256**: `f74c0d8082f9ef0207002ccc2dbeae29fcf686d859b7b8c7bcf315978eb2336c` (Matches README: `True`)
- **License**: `None stated by source (Chalo public scheduler via reclaimchennai/India_GTFS)`
- **Service Validity**: `2026-11-02 to 2027-11-02`
- **Agencies**: `['DIGITAL BUS', 'LCTSL']`
- **Routes / Stops / Trips / Stop Times**: `32 / 707 / 444 / 14058`

## 3. Existing Development Fixture (`SIMULATED` — Preserved Untouched)
- **Path**: `backend/ml/data/gtfs_dev_fixture/` (4 routes, 22 stops, 364 trips, 2,002 stop_times)
