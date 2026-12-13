# Day 8 — Static Data Discrepancy & Reconciliation Report

## Summary Counts
- **Official LCTSL Timetable Routes (`OFFICIAL_STATIC`)**: `22`
- **Community GTFS Routes (`UNVERIFIED`)**: `32` (plus 32 routes without timetable in `bus.routes_without_timetable.csv`)
- **Route Crosswalk Matches**: `12` rows (`EXACT_ROUTE_CODE`: `0`, `AMBIGUOUS`: `12`)
- **Unmatched Routes**: `36` rows (Official unmatched: `16`, GTFS unmatched: `20`)
- **Stop Crosswalk Candidates (22 dev stops vs 707 GTFS stops)**: `16` candidate rows (all flagged `requires_manual_review=True`; never auto-merged)
- **Duplicate / Ambiguity Records**: `322`

## Key Discrepancies Observed
1. **Source Scope**: Community GTFS includes both `DIGITAL BUS` and `LCTSL` routes derived from Chalo public scheduler sweeps (Nov 2026), whereas `citybus.upgov.net/time-table` lists 22 LCTSL routes across Gomti Nagar, Dubagga, and Amausi depots.
2. **Timetable vs Sweep Trips**: Official LCTSL publishes first/last departure and headway minutes (e.g., Route 101 every 9 min, Route 202 every 3 min), while Community GTFS contains 444 sampled trips from 48 half-hourly Monday sweeps and excludes 32 routes without timetables.
3. **Dev Fixture Alignment**: `LCTSL-101` in `gtfs_dev_fixture` matches Official Route `101`, whereas `ROUTE-LKO-101`, `ROUTE-LKO-204`, `ROUTE-LKO-308` are synthetic development corridor IDs.
