"""
Day 9 — Lucknow Transport Network Reconciliation (Audit & Evidence Only).

Strictly read-only with respect to raw sources, gtfs_dev_fixture, synthetic
demand, v1/v2 ML models, DataProvenance enum, and production RAPTOR behaviour.

Outputs saved under backend/ml/data/reconciliation/:
- route_reconciliation.csv
- stop_reconciliation.csv
- geographic_anomalies.csv
- service_calendar_audit.csv
- timetable_discrepancies.csv
- canonical_network_readiness.json
- day9_reconciliation_report.md
"""

from __future__ import annotations

import json
import math
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ML_DIR / "data"
RAW_GTFS_DIR = DATA_DIR / "raw" / "community_gtfs" / "lucknow" / "extracted"
NORMALIZED_DIR = DATA_DIR / "normalized"
RECON_DIR = DATA_DIR / "reconciliation"

LUCKNOW_BOUNDS = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
}
LUCKNOW_CENTER = (26.8467, 80.9462)  # Hazratganj / central Lucknow


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _norm_name(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def _name_similarity(a: str, b: str) -> float:
    return round(SequenceMatcher(None, _norm_name(a), _norm_name(b)).ratio(), 4)


def _gtfs_time_to_min(ts: str) -> float:
    parts = str(ts).split(":")
    if len(parts) != 3:
        return float("nan")
    return int(parts[0]) * 60 + int(parts[1]) + int(parts[2]) / 60.0


def run_day9_reconciliation() -> dict[str, Any]:
    """Execute Phases 1-7 and write all Day 9 deliverables."""
    RECON_DIR.mkdir(parents=True, exist_ok=True)

    official_df = pd.read_csv(NORMALIZED_DIR / "official_timetable_routes.csv", dtype={"official_route_code": str})
    rcw_df = pd.read_csv(NORMALIZED_DIR / "route_crosswalk.csv", dtype=str)

    routes = pd.read_csv(RAW_GTFS_DIR / "routes.txt", dtype=str)
    stops = pd.read_csv(RAW_GTFS_DIR / "stops.txt", dtype={"stop_id": str})
    trips = pd.read_csv(RAW_GTFS_DIR / "trips.txt", dtype=str)
    stop_times = pd.read_csv(RAW_GTFS_DIR / "stop_times.txt", dtype={"trip_id": str, "stop_id": str})
    calendar = pd.read_csv(RAW_GTFS_DIR / "calendar.txt", dtype=str)
    shapes_path = RAW_GTFS_DIR / "shapes.txt"
    shapes = pd.read_csv(shapes_path, dtype={"shape_id": str}) if shapes_path.exists() else pd.DataFrame()

    has_calendar_dates = (RAW_GTFS_DIR / "calendar_dates.txt").exists()

    # Map stop_id -> stop_name
    stop_name_map = dict(zip(stops["stop_id"].astype(str), stops["stop_name"].astype(str)))

    # Map gtfs_route_id -> official_route_code (from Day 8 crosswalk)
    gtfs_to_official = dict(zip(rcw_df["gtfs_route_id"], rcw_df["official_route_code"]))

    # Precompute stop -> routes serving it
    trip_route_map = dict(zip(trips["trip_id"], trips["route_id"]))
    st_with_route = stop_times[["trip_id", "stop_id", "stop_sequence", "departure_time"]].copy()
    st_with_route["route_id"] = st_with_route["trip_id"].map(trip_route_map)

    stop_routes_map: dict[str, list[str]] = (
        st_with_route.groupby("stop_id")["route_id"]
        .apply(lambda s: sorted(s.dropna().unique().tolist()))
        .to_dict()
    )

    # -------------------------------------------------------------------------
    # PHASE 1: Route identity investigation
    # -------------------------------------------------------------------------
    route_rows: list[dict[str, Any]] = []
    for _, r in routes.iterrows():
        rid = str(r["route_id"])
        r_trips = trips[trips["route_id"] == rid]
        r_dirs = sorted(r_trips["direction_id"].dropna().unique().tolist()) if "direction_id" in r_trips else []
        r_headsigns = sorted(r_trips["trip_headsign"].dropna().unique().tolist()) if "trip_headsign" in r_trips else []
        r_svcs = sorted(r_trips["service_id"].dropna().unique().tolist())
        r_shape_ids = sorted(r_trips["shape_id"].dropna().unique().tolist()) if "shape_id" in r_trips else []
        shape_pts = int(shapes[shapes["shape_id"].isin(r_shape_ids)].shape[0]) if len(shapes) and r_shape_ids else 0

        # Representative trip for stop sequence
        origin_stop = ""
        dest_stop = ""
        stop_count = 0
        seq_sample = ""
        if len(r_trips) > 0:
            rep_trip_id = str(r_trips.iloc[0]["trip_id"])
            rep_st = stop_times[stop_times["trip_id"] == rep_trip_id].sort_values("stop_sequence")
            stop_count = int(len(rep_st))
            if stop_count > 0:
                seq_ids = rep_st["stop_id"].astype(str).tolist()
                origin_stop = stop_name_map.get(seq_ids[0], seq_ids[0])
                dest_stop = stop_name_map.get(seq_ids[-1], seq_ids[-1])
                if stop_count <= 6:
                    seq_sample = " -> ".join(stop_name_map.get(sid, sid) for sid in seq_ids)
                else:
                    seq_sample = (
                        f"{stop_name_map.get(seq_ids[0], seq_ids[0])} -> "
                        f"{stop_name_map.get(seq_ids[1], seq_ids[1])} -> ... -> "
                        f"{stop_name_map.get(seq_ids[-2], seq_ids[-2])} -> "
                        f"{stop_name_map.get(seq_ids[-1], seq_ids[-1])}"
                    )

        off_code = gtfs_to_official.get(rid, "")
        if off_code:
            recon_status = "DIRECTIONAL_PAIR_CANDIDATE"
            readiness_tier = "PROVISIONAL_STATIC"
            provenance = "UNVERIFIED"
            review = True
        else:
            recon_status = "COMMUNITY_ONLY_NO_OFFICIAL_TIMETABLE_MATCH"
            readiness_tier = "UNVERIFIED"
            provenance = "UNVERIFIED"
            review = True

        route_rows.append(
            {
                "official_route_code": off_code,
                "community_route_id": rid,
                "route_short_name": r.get("route_short_name", ""),
                "route_long_name": r.get("route_long_name", ""),
                "agency_id": r.get("agency_id", ""),
                "direction_id": ";".join(r_dirs),
                "trip_headsign": ";".join(r_headsigns),
                "origin_stop": origin_stop,
                "destination_stop": dest_stop,
                "stop_count": stop_count,
                "stop_sequence_sample": seq_sample,
                "trip_count": int(len(r_trips)),
                "service_calendar": ";".join(r_svcs),
                "shape_available": shape_pts > 0,
                "shape_points_count": shape_pts,
                "source_provenance": provenance,
                "readiness_tier": readiness_tier,
                "reconciliation_status": recon_status,
                "requires_manual_review": review,
            }
        )

    # Also include official-only routes (no community GTFS match)
    matched_off_codes = set(rcw_df["official_route_code"].dropna().unique().tolist())
    for _, off in official_df.iterrows():
        code = str(off["official_route_code"])
        if code not in matched_off_codes:
            route_rows.append(
                {
                    "official_route_code": code,
                    "community_route_id": "",
                    "route_short_name": code,
                    "route_long_name": off["route_description"],
                    "agency_id": "LCTSL",
                    "direction_id": "UP/DOWN",
                    "trip_headsign": "",
                    "origin_stop": off["origin_stop_hint"],
                    "destination_stop": off["destination_stop_hint"],
                    "stop_count": 0,
                    "stop_sequence_sample": "",
                    "trip_count": 0,
                    "service_calendar": "OFFICIAL_PUBLISHED_HEADWAY_ONLY",
                    "shape_available": False,
                    "shape_points_count": 0,
                    "source_provenance": "OFFICIAL_STATIC",
                    "readiness_tier": "PROVISIONAL_STATIC",
                    "reconciliation_status": "OFFICIAL_ONLY_NO_GTFS_MATCH",
                    "requires_manual_review": True,
                }
            )

    route_recon_df = pd.DataFrame(route_rows)
    route_recon_df.to_csv(RECON_DIR / "route_reconciliation.csv", index=False)

    # -------------------------------------------------------------------------
    # PHASE 2: Real GTFS Stop Reconciliation (NO simulated dev stops used)
    # -------------------------------------------------------------------------
    provisional_route_ids = set(rcw_df["gtfs_route_id"].dropna().unique().tolist())
    stops_copy = stops.copy()
    stops_copy["norm_name"] = stops_copy["stop_name"].map(_norm_name)
    stops_copy["routes_serving"] = stops_copy["stop_id"].map(
        lambda sid: ";".join(stop_routes_map.get(str(sid), []))
    )
    stops_copy["in_provisional_routes"] = stops_copy["stop_id"].map(
        lambda sid: any(rid in provisional_route_ids for rid in stop_routes_map.get(str(sid), []))
    )

    stop_recon_rows: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    # A. Duplicate normalized names with different coordinates
    for norm_n, grp in stops_copy.groupby("norm_name"):
        if len(grp) < 2:
            continue
        grp_list = grp.to_dict(orient="records")
        for i in range(len(grp_list)):
            for j in range(i + 1, len(grp_list)):
                a, b = grp_list[i], grp_list[j]
                if not (a["in_provisional_routes"] or b["in_provisional_routes"]):
                    continue
                dist_m = round(_haversine_m(float(a["stop_lat"]), float(a["stop_lon"]), float(b["stop_lat"]), float(b["stop_lon"])), 2)
                pair_key = (str(a["stop_id"]), str(b["stop_id"]), "DUPLICATE_NAME")
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)
                conf = "HIGH" if dist_m <= 100.0 else ("MEDIUM" if dist_m <= 400.0 else "LOW")
                stop_recon_rows.append(
                    {
                        "source_stop_id": str(a["stop_id"]),
                        "source_stop_name": str(a["stop_name"]),
                        "candidate_counterpart_id": str(b["stop_id"]),
                        "candidate_counterpart_name": str(b["stop_name"]),
                        "reconciliation_type": "DUPLICATE_NAME_DIFFERENT_COORDS" if dist_m > 0 else "DUPLICATE_NAME_IDENTICAL_COORDS",
                        "geographic_distance_m": dist_m,
                        "name_similarity": _name_similarity(a["stop_name"], b["stop_name"]),
                        "source_route_context": a["routes_serving"],
                        "counterpart_route_context": b["routes_serving"],
                        "confidence_level": conf,
                        "manual_review_status": "PENDING_MANUAL_REVIEW",
                    }
                )

    # B. Identical / near-identical coordinates (<= 25 m) with different normalized names
    prov_stops = stops_copy[stops_copy["in_provisional_routes"]].to_dict(orient="records")
    all_stops_list = stops_copy.to_dict(orient="records")
    for a in prov_stops:
        alat, alon = float(a["stop_lat"]), float(a["stop_lon"])
        for b in all_stops_list:
            if str(a["stop_id"]) >= str(b["stop_id"]):
                continue
            if a["norm_name"] == b["norm_name"]:
                continue
            blat, blon = float(b["stop_lat"]), float(b["stop_lon"])
            if abs(alat - blat) > 0.0005 or abs(alon - blon) > 0.0005:
                continue
            dist_m = round(_haversine_m(alat, alon, blat, blon), 2)
            if dist_m <= 25.0:
                pair_key = (str(a["stop_id"]), str(b["stop_id"]), "PROXIMITY")
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)
                nsim = _name_similarity(a["stop_name"], b["stop_name"])
                conf = "MEDIUM" if dist_m <= 5.0 and nsim >= 0.5 else "LOW"
                stop_recon_rows.append(
                    {
                        "source_stop_id": str(a["stop_id"]),
                        "source_stop_name": str(a["stop_name"]),
                        "candidate_counterpart_id": str(b["stop_id"]),
                        "candidate_counterpart_name": str(b["stop_name"]),
                        "reconciliation_type": "NEAR_IDENTICAL_COORDS_DIFFERENT_NAME",
                        "geographic_distance_m": dist_m,
                        "name_similarity": nsim,
                        "source_route_context": a["routes_serving"],
                        "counterpart_route_context": b["routes_serving"],
                        "confidence_level": conf,
                        "manual_review_status": "PENDING_MANUAL_REVIEW",
                    }
                )

    stop_recon_df = pd.DataFrame(stop_recon_rows)
    stop_recon_df.to_csv(RECON_DIR / "stop_reconciliation.csv", index=False)

    # -------------------------------------------------------------------------
    # PHASE 3: Geographic Investigation (52 outlying stops)
    # -------------------------------------------------------------------------
    geo_rows: list[dict[str, Any]] = []
    outlying = stops_copy[
        (stops_copy["stop_lat"] < LUCKNOW_BOUNDS["min_lat"])
        | (stops_copy["stop_lat"] > LUCKNOW_BOUNDS["max_lat"])
        | (stops_copy["stop_lon"] < LUCKNOW_BOUNDS["min_lon"])
        | (stops_copy["stop_lon"] > LUCKNOW_BOUNDS["max_lon"])
    ]
    for _, s in outlying.iterrows():
        slat, slon = float(s["stop_lat"]), float(s["stop_lon"])
        dist_km = round(_haversine_m(LUCKNOW_CENTER[0], LUCKNOW_CENTER[1], slat, slon) / 1000.0, 2)
        malformed = not (-90.0 <= slat <= 90.0 and -180.0 <= slon <= 180.0) or (slat == 0.0 and slon == 0.0)
        # Regional UP / Lucknow peri-urban plausible box: 26.2..27.6 N, 79.8..81.8 E
        plausible_regional = (26.2 <= slat <= 27.6) and (79.8 <= slon <= 81.8)
        if malformed:
            classification = "MALFORMED_COORDINATE"
            readiness = "REJECTED_PENDING_INVESTIGATION"
        elif plausible_regional and s["routes_serving"]:
            classification = "PLAUSIBLE_REGIONAL_ROUTE_EXTENSION"
            readiness = "UNVERIFIED"
        else:
            classification = "REQUIRES_MANUAL_VERIFICATION"
            readiness = "REJECTED_PENDING_INVESTIGATION"

        geo_rows.append(
            {
                "stop_id": str(s["stop_id"]),
                "stop_name": str(s["stop_name"]),
                "stop_lat": slat,
                "stop_lon": slon,
                "distance_from_lucknow_center_km": dist_km,
                "routes_serving": s["routes_serving"],
                "geographically_plausible": bool(plausible_regional and not malformed),
                "malformed": bool(malformed),
                "classification": classification,
                "readiness_tier": readiness,
                "manual_review_status": "PENDING_MANUAL_REVIEW",
            }
        )

    geo_df = pd.DataFrame(geo_rows)
    geo_df.to_csv(RECON_DIR / "geographic_anomalies.csv", index=False)

    # -------------------------------------------------------------------------
    # PHASE 4: GTFS Service Calendar Audit
    # -------------------------------------------------------------------------
    valid_cal_ids = set(calendar["service_id"].astype(str))
    cal_rows: list[dict[str, Any]] = []
    for _, c in calendar.iterrows():
        sid = str(c["service_id"])
        days_active = sum(int(c[d]) for d in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])
        trip_cnt = int((trips["service_id"] == sid).sum())
        if days_active == 0:
            finding = "ZERO_OPERATING_DAYS_DEFINED"
            note = "service_id defines 0 active weekdays; any referencing trips have no valid operating days."
        else:
            finding = "SINGLE_MONDAY_SWEEP_EXTRAPOLATED_TO_DAILY_YEAR"
            note = (
                "calendar.txt marks all 7 days active for 20261102-20271102, but feed_info/README "
                "documents trips came from 48 half-hourly sweeps of ONE Monday (Nov 2026). "
                "Do NOT infer genuine 7-day weekly service without multi-day verification."
            )
        cal_rows.append(
            {
                "service_id": sid,
                "active_days_per_week": days_active,
                "start_date": c["start_date"],
                "end_date": c["end_date"],
                "calendar_dates_present": has_calendar_dates,
                "referencing_trips": trip_cnt,
                "audit_finding": finding,
                "notes": note,
            }
        )

    orphan_svc_trips = int((~trips["service_id"].isin(valid_cal_ids)).sum())
    if orphan_svc_trips > 0:
        cal_rows.append(
            {
                "service_id": "ORPHAN_UNDEFINED",
                "active_days_per_week": 0,
                "start_date": "",
                "end_date": "",
                "calendar_dates_present": has_calendar_dates,
                "referencing_trips": orphan_svc_trips,
                "audit_finding": "ORPHAN_SERVICE_ID",
                "notes": "Trips reference service_id absent from calendar.txt.",
            }
        )

    cal_df = pd.DataFrame(cal_rows)
    cal_df.to_csv(RECON_DIR / "service_calendar_audit.csv", index=False)

    # -------------------------------------------------------------------------
    # PHASE 5: Timetable Consistency (Official vs Community GTFS)
    # -------------------------------------------------------------------------
    tt_rows: list[dict[str, Any]] = []
    for _, cw in rcw_df.iterrows():
        off_code = str(cw["official_route_code"])
        gid = str(cw["gtfs_route_id"])
        off_row = official_df[official_df["official_route_code"] == off_code].iloc[0]
        g_route = routes[routes["route_id"] == gid].iloc[0]
        r_trips = trips[trips["route_id"] == gid]

        # Compute first departure of each trip (stop_sequence == min)
        trip_starts = (
            stop_times[stop_times["trip_id"].isin(r_trips["trip_id"])]
            .sort_values("stop_sequence")
            .groupby("trip_id")
            .first()["departure_time"]
            .tolist()
        )
        start_mins = sorted([_gtfs_time_to_min(t) for t in trip_starts if pd.notna(t)])
        gtfs_first = sorted(trip_starts)[0] if trip_starts else ""
        gtfs_last = sorted(trip_starts)[-1] if trip_starts else ""
        diffs = [b - a for a, b in zip(start_mins, start_mins[1:]) if b > a]
        median_gap = round(float(np.median(diffs)), 1) if diffs else float("nan")

        # Match direction hint (UP/DOWN vs route_long_name)
        pub_freq = off_row["published_frequency_minutes"]
        tt_rows.append(
            {
                "official_route_code": off_code,
                "official_depot": off_row["depot"],
                "official_up_first": off_row["up_first_departure"],
                "official_up_last": off_row["up_last_departure"],
                "official_down_first": off_row["down_first_departure"],
                "official_down_last": off_row["down_last_departure"],
                "official_published_freq_min": pub_freq if pd.notna(pub_freq) else "",
                "community_gtfs_route_id": gid,
                "community_route_long_name": g_route.get("route_long_name", ""),
                "community_direction_id": ";".join(sorted(r_trips["direction_id"].dropna().unique().tolist())),
                "community_trip_count": int(len(r_trips)),
                "community_earliest_departure": gtfs_first,
                "community_latest_departure": gtfs_last,
                "community_median_gap_min": median_gap if not math.isnan(median_gap) else "",
                "discrepancy_note": (
                    "GTFS trips reflect 48 half-hourly sweeps (~30 min sampling), "
                    "under-sampling high-frequency official headways (e.g. 3-14 min)."
                ),
            }
        )

    tt_df = pd.DataFrame(tt_rows)
    tt_df.to_csv(RECON_DIR / "timetable_discrepancies.csv", index=False)

    # -------------------------------------------------------------------------
    # PHASE 6: Canonical Network Readiness Classification
    # -------------------------------------------------------------------------
    prov_stop_ids = set(stops_copy[stops_copy["in_provisional_routes"]]["stop_id"].astype(str))
    rejected_stop_ids = set(geo_df[geo_df["readiness_tier"] == "REJECTED_PENDING_INVESTIGATION"]["stop_id"].astype(str))

    readiness = {
        "provenance_separation_note": (
            "Readiness tiers classify operational network fitness separately from DataProvenance "
            "(OFFICIAL_STATIC, UNVERIFIED, SIMULATED). DataProvenance enum was NOT modified."
        ),
        "classification_counts": {
            "routes": {
                "VERIFIED_STATIC": 0,  # None yet — directional pairs & community license need human sign-off
                "PROVISIONAL_STATIC": int((route_recon_df["readiness_tier"] == "PROVISIONAL_STATIC").sum()),
                "UNVERIFIED": int((route_recon_df["readiness_tier"] == "UNVERIFIED").sum()),
                "REJECTED_PENDING_INVESTIGATION": int((route_recon_df["readiness_tier"] == "REJECTED_PENDING_INVESTIGATION").sum()),
            },
            "community_gtfs_stops": {
                "VERIFIED_STATIC": 0,
                "PROVISIONAL_STATIC": int(len(prov_stop_ids - rejected_stop_ids)),
                "UNVERIFIED": int(len(stops) - len(prov_stop_ids | rejected_stop_ids)),
                "REJECTED_PENDING_INVESTIGATION": int(len(rejected_stop_ids)),
            },
        },
        "licensing_blocker": (
            "Community GTFS (reclaimchennai/India_GTFS) states 'Licence: none stated by the source'. "
            "Records remain isolated and cannot be promoted to VERIFIED_STATIC production routing."
        ),
        "remaining_manual_decisions": [
            "Confirm UP vs DOWN direction mapping for the 6 matched official route codes (101, 202, 402, 105, 106, 301), especially where direction_id=0 on both directions (202, 105, 301).",
            "Review duplicate-name and near-coordinate stop candidates in stop_reconciliation.csv before merging any stop IDs.",
            "Confirm whether the 52 regional stops outside LUCKNOW_BOUNDS are valid peri-urban extensions (Balamau/Sandila/Rahimabad corridor) and adjust regional bounds if approved.",
            "Confirm whether routes 1001 and PMI-03(A) have published headways from LCTSL.",
            "Clarify licensing/redistribution status of the community GTFS feed before any production promotion.",
        ],
    }
    (RECON_DIR / "canonical_network_readiness.json").write_text(
        json.dumps(readiness, indent=2), encoding="utf-8"
    )

    _write_day9_report(route_recon_df, stop_recon_df, geo_df, cal_df, tt_df, readiness)

    return {
        "route_recon_df": route_recon_df,
        "stop_recon_df": stop_recon_df,
        "geo_df": geo_df,
        "cal_df": cal_df,
        "tt_df": tt_df,
        "readiness": readiness,
    }


def _write_day9_report(
    route_recon_df: pd.DataFrame,
    stop_recon_df: pd.DataFrame,
    geo_df: pd.DataFrame,
    cal_df: pd.DataFrame,
    tt_df: pd.DataFrame,
    readiness: dict[str, Any],
) -> None:
    lines = [
        "# Rathniti AI — Day 9: Lucknow Transport Network Reconciliation Report",
        "",
        "## 1. Executive Summary & Readiness Classification",
        "",
        f"- **Routes**: `VERIFIED_STATIC: 0`, `PROVISIONAL_STATIC: {readiness['classification_counts']['routes']['PROVISIONAL_STATIC']}` (12 directional GTFS candidates + 16 official-only routes), `UNVERIFIED: {readiness['classification_counts']['routes']['UNVERIFIED']}` (20 community-only GTFS routes).",
        f"- **Community GTFS Stops (`707` total)**: `PROVISIONAL_STATIC: {readiness['classification_counts']['community_gtfs_stops']['PROVISIONAL_STATIC']}`, `UNVERIFIED: {readiness['classification_counts']['community_gtfs_stops']['UNVERIFIED']}`, `REJECTED_PENDING_INVESTIGATION: {readiness['classification_counts']['community_gtfs_stops']['REJECTED_PENDING_INVESTIGATION']}`.",
        "- **Licensing Blocker**: Community GTFS lists no explicit license; all community records remain isolated (`UNVERIFIED` provenance) and are **not** promoted to production RAPTOR.",
        "",
        "## 2. Ambiguous Route Mappings (6 Official Codes -> 12 Directional GTFS Routes)",
        "",
        "Each of the 6 matched official route codes (`101`, `202`, `402`, `105`, `106`, `301`) maps to **two distinct community GTFS `route_id`s** representing opposite travel directions. Notably, `202`, `105`, and `301` have `direction_id=0` on both directions in `trips.txt`, requiring manual confirmation.",
        "",
        "## 3. Real GTFS Stop Reconciliation (Excluding Simulated Dev Fixture)",
        "",
        f"- Evaluated real GTFS stops serving provisional routes against all 707 real GTFS stops (total candidate pairs flagged for manual review: `{len(stop_recon_df)}`).",
        f"- Duplicate-name pairs: `{int((stop_recon_df['reconciliation_type'].str.startswith('DUPLICATE_NAME')).sum()) if len(stop_recon_df) else 0}`.",
        f"- Near-identical coordinate pairs (<=25 m, different names): `{int((stop_recon_df['reconciliation_type'] == 'NEAR_IDENTICAL_COORDS_DIFFERENT_NAME').sum()) if len(stop_recon_df) else 0}`.",
        "",
        "## 4. Geographic Investigation (52 Outlying Stops)",
        "",
        f"- Total outlying stops outside `LUCKNOW_BOUNDS` (`26.60..27.20`, `80.70..81.30`): `{len(geo_df)}`.",
        f"- Plausible regional route extensions: `{int((geo_df['classification'] == 'PLAUSIBLE_REGIONAL_ROUTE_EXTENSION').sum()) if len(geo_df) else 0}` (along northwest Balamau/Rahimabad/Sandila corridor, `lat 26.93..27.34`, `lon 80.18..80.67`).",
        f"- Malformed coordinates: `{int(geo_df['malformed'].sum()) if len(geo_df) else 0}`.",
        "- None of these regional stops were deleted.",
        "",
        "## 5. Service Calendar Audit",
        "",
        "- `calendar_dates.txt` is absent.",
        f"- `WK` (`{int(cal_df[cal_df['service_id'] == 'WK']['referencing_trips'].iloc[0])}` trips) claims 7-day daily service from `20261102` to `20271102`, despite originating from **48 half-hourly sweeps of one Monday (Nov 2026)**.",
        f"- `NOTIME` (`{int(cal_df[cal_df['service_id'] == 'NOTIME']['referencing_trips'].iloc[0]) if 'NOTIME' in cal_df['service_id'].values else 0}` trips) defines 0 active operating days.",
        "",
        "## 6. Timetable Discrepancies",
        "",
        "- Community GTFS trips are sampled at ~30-minute intervals (`48` sweeps), under-representing official high-frequency routes (e.g., Route `101` published 9 min vs GTFS ~30 min gap; Route `202` published 3 min vs 6/5 GTFS trips).",
        "- Official routes `1001` and `PMI-03(A)` have no published numeric frequency on the LCTSL portal and are preserved as blank/`NaN` without fabrication.",
        "",
        "## 7. Remaining Manual Decisions",
        "",
        *[f"- {item}" for item in readiness["remaining_manual_decisions"]],
        "",
    ]
    (RECON_DIR / "day9_reconciliation_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    res = run_day9_reconciliation()
    print("=== Day 9 Lucknow Network Reconciliation Complete ===")
    print("Readiness:", json.dumps(res["readiness"], indent=2))
    print(f"Stop reconciliation candidates: {len(res['stop_recon_df'])}")
    print(f"Geographic anomalies audited:   {len(res['geo_df'])}")
    print(f"Timetable discrepancies rows:   {len(res['tt_df'])}")


if __name__ == "__main__":
    main()
