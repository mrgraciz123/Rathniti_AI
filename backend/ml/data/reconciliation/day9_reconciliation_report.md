# Rathniti AI — Day 9: Lucknow Transport Network Reconciliation Report

## 1. Executive Summary & Readiness Classification

- **Routes**: `VERIFIED_STATIC: 0`, `PROVISIONAL_STATIC: 28` (12 directional GTFS candidates + 16 official-only routes), `UNVERIFIED: 20` (20 community-only GTFS routes).
- **Community GTFS Stops (`707` total)**: `PROVISIONAL_STATIC: 338`, `UNVERIFIED: 369`, `REJECTED_PENDING_INVESTIGATION: 0`.
- **Licensing Blocker**: Community GTFS lists no explicit license; all community records remain isolated (`UNVERIFIED` provenance) and are **not** promoted to production RAPTOR.

## 2. Ambiguous Route Mappings (6 Official Codes -> 12 Directional GTFS Routes)

Each of the 6 matched official route codes (`101`, `202`, `402`, `105`, `106`, `301`) maps to **two distinct community GTFS `route_id`s** representing opposite travel directions. Notably, `202`, `105`, and `301` have `direction_id=0` on both directions in `trips.txt`, requiring manual confirmation.

## 3. Real GTFS Stop Reconciliation (Excluding Simulated Dev Fixture)

- Evaluated real GTFS stops serving provisional routes against all 707 real GTFS stops (total candidate pairs flagged for manual review: `243`).
- Duplicate-name pairs: `243`.
- Near-identical coordinate pairs (<=25 m, different names): `0`.

## 4. Geographic Investigation (52 Outlying Stops)

- Total outlying stops outside `LUCKNOW_BOUNDS` (`26.60..27.20`, `80.70..81.30`): `52`.
- Plausible regional route extensions: `52` (along northwest Balamau/Rahimabad/Sandila corridor, `lat 26.93..27.34`, `lon 80.18..80.67`).
- Malformed coordinates: `0`.
- None of these regional stops were deleted.

## 5. Service Calendar Audit

- `calendar_dates.txt` is absent.
- `WK` (`444` trips) claims 7-day daily service from `20261102` to `20271102`, despite originating from **48 half-hourly sweeps of one Monday (Nov 2026)**.
- `NOTIME` (`0` trips) defines 0 active operating days.

## 6. Timetable Discrepancies

- Community GTFS trips are sampled at ~30-minute intervals (`48` sweeps), under-representing official high-frequency routes (e.g., Route `101` published 9 min vs GTFS ~30 min gap; Route `202` published 3 min vs 6/5 GTFS trips).
- Official routes `1001` and `PMI-03(A)` have no published numeric frequency on the LCTSL portal and are preserved as blank/`NaN` without fabrication.

## 7. Remaining Manual Decisions

- Confirm UP vs DOWN direction mapping for the 6 matched official route codes (101, 202, 402, 105, 106, 301), especially where direction_id=0 on both directions (202, 105, 301).
- Review duplicate-name and near-coordinate stop candidates in stop_reconciliation.csv before merging any stop IDs.
- Confirm whether the 52 regional stops outside LUCKNOW_BOUNDS are valid peri-urban extensions (Balamau/Sandila/Rahimabad corridor) and adjust regional bounds if approved.
- Confirm whether routes 1001 and PMI-03(A) have published headways from LCTSL.
- Clarify licensing/redistribution status of the community GTFS feed before any production promotion.
