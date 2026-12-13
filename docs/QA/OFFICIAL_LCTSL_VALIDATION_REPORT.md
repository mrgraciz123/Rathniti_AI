# Rathniti AI — Official LCTSL Static Data Validation Report

**Date:** `2026-12-12`  
**Scope:** Static route/timetable validation against official public portals and `BUG-004` verification (no live API scraping, no inferred GTFS stop times/coordinates).

---

## 1. Sources Inspected (Retrieval Date: `2026-12-12`)

| Source URL | HTTP | Accessibility & Extracted Fields | Confidence / Provenance |
| :--- | :---: | :--- | :--- |
| `http://lctsl.co.in/en/page/route-map` | `200` | **No route map table, image, or PDF found** (page contains only CMS layout/template assets). Documented as inaccessible for route-map extraction. | `UNAVAILABLE` (for map geometry) |
| `http://lctsl.co.in/en/page/routes` | `200` | Extracted **8** route rows (`Sl. No.`, `Route Code`, `Route Details`, `Depot`: all `DUBAGGA`): `801-E`, `1201-E`, `PMI-04`, `PMI-10`, `PMI-12`, `PMI-12 (AIRPORT)`, `PMI-14`, `PMI-15`. Saved to `backend/ml/data/normalized/lctsl_routes_page.csv`. | `OFFICIAL_STATIC` (`PUBLISHED_ROUTE_LIST_NO_TIMETABLE`) |
| `https://citybus.upgov.net/time-table` | `200` | Extracted **22** route entries (`Route Code`, `Route Details`, UP & DOWN `Early/Last Departure`, `Frequency`, `Depot`: `Gomti Nagar` & `Dubagga`). Matches `backend/ml/data/normalized/official_timetable_routes.csv`. | `OFFICIAL_STATIC` (High for route codes, endpoints, UP/DOWN windows, depot; **not** a GTFS feed) |
| `https://play.google.com/store/apps/details?id=com.up.eCitybus` | `200` | Public Play Store listing for **eCityBus UP** (Directorate of Urban Transport, UP). Advertises GPS tracking, ETA, M-Tickets/M-Passes, QR validation, SOS, payments. **Product benchmark only** — no public API spec or integration permission. | Benchmark only (not integrated) |

---

## 2. Comparison: Official Static vs `gtfs_dev_fixture` vs Community GTFS

| Aspect | Official `citybus.upgov.net` (22 routes) | Official `lctsl.co.in/en/page/routes` (8 routes) | `gtfs_dev_fixture` (4 routes) | Community GTFS (`timetable_discrepancies.csv`) |
| :--- | :--- | :--- | :--- | :--- |
| **Route Count** | `22` routes (`101`..`PMI-12`) | `8` Dubagga routes (includes `PMI-04`, `PMI-10`, `PMI-12 (AIRPORT)`, `PMI-14`, `PMI-15` not in the 22-route timetable) | `4` simulated corridors (`ROUTE-LKO-101`, `204`, `308`, `LCTSL-101`) | Partial route coverage (`48` half-hourly sweeps) |
| **Bidirectional Operation** | **All 22 routes** publish both UP and DOWN `Early/Last Departure` | Corridors only (no departure times) | Fixed in `BUG-004`: all 4 routes now have `direction_id=0` and `direction_id=1` | Several routes (`202`, `105`, `301`) had `direction_id=0` only across split route IDs |
| **Route 101 / `LCTSL-101` Metadata** | UP `06:15–20:00`, DOWN `06:40–19:50`, `9 min` freq, `Gomti Nagar` | Not listed on `/en/page/routes` | `06:00–21:00` every `10 min` (`SIMULATED_DEV_FIXTURE` synthetic stop coords) | `lucknow-XdDTCAHP` (`0`, `30.5 min` median gap) & `lucknow-ZAswHhae` (`1`, `31.0 min` gap) |
| **1201-E Terminus** | `Dubagga ... Mohanlalganj` | `DUBAGGA ... S.G.P.G.I.-PURSAINI` (`PMI-14` covers `Mohanlal Ganj`) | Not in dev fixture | — |
| **801-E / PMI-04** | Listed as `801/801-E` | Listed separately as both `801-E` and `PMI-04` with identical corridor text | Not in dev fixture | — |

---

## 3. `BUG-004` Validation Outcome & Boundaries
- **Confirmed:** Official `citybus.upgov.net/time-table` establishes that all 22 published LCTSL routes operate in both UP and DOWN directions, validating the addition of `direction_id=1` return trips to `gtfs_dev_fixture`.
- **Preserved Boundaries:** Neither `citybus.upgov.net/time-table` nor `lctsl.co.in/en/page/routes` provides stop coordinates or intermediate stop arrival times; therefore they are stored strictly as `OFFICIAL_STATIC` reference CSVs (`official_timetable_routes.csv` and `lctsl_routes_page.csv`), **not** labeled as GTFS, and no stop coordinates or intermediate times were inferred. Live GPS, M-Tickets, payments, and SOS remain outside current implementation scope.
