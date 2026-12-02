"""
Day 8 — Real Static Transport Data Integration for Rathniti AI.

Fetches (or reads cached immutable raw files) from two public sources:
1. Official LCTSL published timetable: https://citybus.upgov.net/time-table (OFFICIAL_STATIC)
2. Community Lucknow GTFS feed: reclaimchennai/India_GTFS uttar-pradesh/lucknow/bus.zip (UNVERIFIED)

Performs:
- Raw immutable storage + SHA-256 verification
- Official timetable HTML table parsing
- GTFS integrity, coordinate, sequence, time, and referential validation
- Route & Stop crosswalks + Unmatched + Duplicate/Ambiguity reports
  (NEVER auto-merges records merely because names look similar; preserves original IDs)
- Discrepancy report & provenance manifest

Never overwrites gtfs_dev_fixture, synthetic_demand, v1/v2 ML models, or Day 4-7 outputs.
"""

from __future__ import annotations

import hashlib
import json
import re
import ssl
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ML_DIR / "data"
DEV_FIXTURE_DIR = DATA_DIR / "gtfs_dev_fixture"

RAW_OFFICIAL_DIR = DATA_DIR / "raw" / "official_timetable"
RAW_GTFS_DIR = DATA_DIR / "raw" / "community_gtfs" / "lucknow"
NORMALIZED_DIR = DATA_DIR / "normalized"
MANIFESTS_DIR = DATA_DIR / "manifests"

LCTSL_TIMETABLE_URL = "https://citybus.upgov.net/time-table"
INDIA_GTFS_ZIP_URL = "https://raw.githubusercontent.com/reclaimchennai/India_GTFS/main/uttar-pradesh/lucknow/bus.zip"
INDIA_GTFS_NO_TT_URL = "https://raw.githubusercontent.com/reclaimchennai/India_GTFS/main/uttar-pradesh/lucknow/bus.routes_without_timetable.csv"
INDIA_GTFS_README_SHA256 = "f74c0d8082f9ef0207002ccc2dbeae29fcf686d859b7b8c7bcf315978eb2336c"

# Lucknow Metropolitan Bounding Box (matches backend/transit_data/constants.py)
LUCKNOW_BOUNDS = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
}

HHMM_RE = re.compile(r"^\d{1,2}:\d{2}$")
GTFS_TIME_RE = re.compile(r"^\d{1,2}:\d{2}:\d{2}$")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _download_bytes(url: str) -> bytes:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "Rathniti-AI-StaticIngestion/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
        return resp.read()


def fetch_raw_sources(force_download: bool = False) -> dict[str, Any]:
    """Download public static sources into immutable raw directories if not cached."""
    RAW_OFFICIAL_DIR.mkdir(parents=True, exist_ok=True)
    RAW_GTFS_DIR.mkdir(parents=True, exist_ok=True)

    retrieved_at = datetime.now(timezone.utc).isoformat()
    meta_path = RAW_OFFICIAL_DIR / "retrieval_metadata.json"

    html_path = RAW_OFFICIAL_DIR / "lctsl_timetable.html"
    zip_path = RAW_GTFS_DIR / "bus.zip"
    no_tt_path = RAW_GTFS_DIR / "bus.routes_without_timetable.csv"

    if force_download or not html_path.exists():
        html_bytes = _download_bytes(LCTSL_TIMETABLE_URL)
        html_path.write_bytes(html_bytes)
    if force_download or not zip_path.exists():
        zip_bytes = _download_bytes(INDIA_GTFS_ZIP_URL)
        zip_path.write_bytes(zip_bytes)
    if force_download or not no_tt_path.exists():
        no_tt_bytes = _download_bytes(INDIA_GTFS_NO_TT_URL)
        no_tt_path.write_bytes(no_tt_bytes)

    # Extract bus.zip into RAW_GTFS_DIR / "extracted"
    extracted_dir = RAW_GTFS_DIR / "extracted"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extracted_dir)

    zip_sha256 = _sha256_file(zip_path)
    meta = {
        "retrieved_at_utc": retrieved_at,
        "official_timetable": {
            "url": LCTSL_TIMETABLE_URL,
            "local_path": str(html_path),
            "sha256": _sha256_file(html_path),
            "size_bytes": html_path.stat().st_size,
            "provenance": "OFFICIAL_STATIC",
        },
        "community_gtfs": {
            "zip_url": INDIA_GTFS_ZIP_URL,
            "routes_without_timetable_url": INDIA_GTFS_NO_TT_URL,
            "local_zip_path": str(zip_path),
            "extracted_dir": str(extracted_dir),
            "sha256": zip_sha256,
            "expected_readme_sha256": INDIA_GTFS_README_SHA256,
            "sha256_matches_readme": zip_sha256 == INDIA_GTFS_README_SHA256,
            "size_bytes": zip_path.stat().st_size,
            "license": "None stated by source (Chalo public scheduler via reclaimchennai/India_GTFS)",
            "service_validity": "2026-11-02 to 2027-11-02",
            "provenance": "UNVERIFIED",
        },
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def parse_lctsl_timetable_html(html_text: str, retrieved_at_utc: str) -> pd.DataFrame:
    """Parse the public HTML table from citybus.upgov.net/time-table."""
    tables = re.findall(r"<table.*?>.*?</table>", html_text, flags=re.S | re.I)
    if not tables:
        raise ValueError("No <table> found in LCTSL timetable HTML.")

    rows = re.findall(r"<tr.*?>.*?</tr>", tables[0], flags=re.S | re.I)
    records: list[dict[str, Any]] = []
    for row_html in rows:
        cells = [
            re.sub(r"\s+", " ", re.sub(r"<.*?>", "", c, flags=re.S)).strip()
            for c in re.findall(r"<t[dh].*?>.*?</t[dh]>", row_html, flags=re.S | re.I)
        ]
        # Data rows have 9 columns:
        # [SlNo, RouteCode, RouteDetails, UpEarly, UpLast, DownEarly, DownLast, Frequency, Depot]
        if len(cells) != 9 or not cells[0].isdigit():
            continue

        sl_no, route_code, route_desc, up_early, up_last, down_early, down_last, freq_raw, depot = cells
        freq_match = re.search(r"(\d+)", freq_raw)
        freq_min = int(freq_match.group(1)) if freq_match else None

        # Split route description into origin/destination hints without altering raw description
        stops_in_desc = [part.strip() for part in route_desc.split("-") if part.strip()]
        origin_hint = stops_in_desc[0] if stops_in_desc else ""
        dest_hint = stops_in_desc[-1] if stops_in_desc else ""

        records.append(
            {
                "sl_no": int(sl_no),
                "official_route_code": route_code.strip(),
                "route_description": route_desc,
                "origin_stop_hint": origin_hint,
                "destination_stop_hint": dest_hint,
                "up_first_departure": up_early,
                "up_last_departure": up_last,
                "down_first_departure": down_early,
                "down_last_departure": down_last,
                "published_frequency_raw": freq_raw,
                "published_frequency_minutes": freq_min,
                "depot": depot,
                "source_url": LCTSL_TIMETABLE_URL,
                "retrieved_at_utc": retrieved_at_utc,
                "provenance": "OFFICIAL_STATIC",
            }
        )

    if not records:
        raise ValueError("Parsed 0 route rows from LCTSL timetable HTML.")
    return pd.DataFrame(records)


def _normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _extract_route_code_tokens(route_short_name: str, route_id: str) -> list[str]:
    """Extract normalized route code candidates (e.g. '101', '202', 'LCTSL-101' -> '101')."""
    tokens: list[str] = []
    for raw in (str(route_short_name), str(route_id)):
        s = raw.strip().upper()
        if s and s not in tokens:
            tokens.append(s)
        # Numeric/alphanumeric suffix like 101, 102A, 401E
        m = re.search(r"(\d+[A-Z]?)$", s)
        if m and m.group(1) not in tokens:
            tokens.append(m.group(1))
    return tokens


def validate_community_gtfs(extracted_dir: Path, raw_meta: dict[str, Any]) -> dict[str, Any]:
    """Run integrity, coordinate, sequence, time, and referential checks on community GTFS."""
    required_files = ["agency.txt", "routes.txt", "stops.txt", "trips.txt", "stop_times.txt", "calendar.txt"]
    missing_files = [f for f in required_files if not (extracted_dir / f).exists()]

    routes = pd.read_csv(extracted_dir / "routes.txt", dtype=str)
    stops = pd.read_csv(extracted_dir / "stops.txt")
    trips = pd.read_csv(extracted_dir / "trips.txt", dtype=str)
    stop_times = pd.read_csv(extracted_dir / "stop_times.txt", dtype={"trip_id": str, "stop_id": str})
    agency = pd.read_csv(extracted_dir / "agency.txt", dtype=str)

    # 1. Unique IDs
    unique_route_ids = bool(routes["route_id"].is_unique)
    unique_stop_ids = bool(stops["stop_id"].astype(str).is_unique)
    unique_trip_ids = bool(trips["trip_id"].is_unique)

    # 2. Coordinate validation
    lat = pd.to_numeric(stops["stop_lat"], errors="coerce")
    lon = pd.to_numeric(stops["stop_lon"], errors="coerce")
    invalid_coords = stops[
        lat.isna()
        | lon.isna()
        | (lat < LUCKNOW_BOUNDS["min_lat"])
        | (lat > LUCKNOW_BOUNDS["max_lat"])
        | (lon < LUCKNOW_BOUNDS["min_lon"])
        | (lon > LUCKNOW_BOUNDS["max_lon"])
    ]

    # 3. Stop sequence consistency (strictly increasing per trip_id)
    st_sorted = stop_times.sort_values(["trip_id", "stop_sequence"])
    seq_diffs = st_sorted.groupby("trip_id")["stop_sequence"].diff().dropna()
    non_increasing_seq_count = int((seq_diffs <= 0).sum())

    # 4. Valid GTFS timetable times (HH:MM:SS, minutes < 60, seconds < 60)
    def _bad_times(series: pd.Series) -> int:
        bad = 0
        for val in series.dropna().astype(str):
            if not GTFS_TIME_RE.match(val):
                bad += 1
                continue
            _, mm, ss = (int(x) for x in val.split(":"))
            if mm >= 60 or ss >= 60:
                bad += 1
        return bad

    bad_arr_times = _bad_times(stop_times["arrival_time"])
    bad_dep_times = _bad_times(stop_times["departure_time"])

    # 5. Referential integrity
    orphan_trip_routes = int((~trips["route_id"].isin(routes["route_id"])).sum())
    orphan_st_trips = int((~stop_times["trip_id"].isin(trips["trip_id"])).sum())
    orphan_st_stops = int((~stop_times["stop_id"].astype(str).isin(stops["stop_id"].astype(str))).sum())

    return {
        "provenance": "UNVERIFIED",
        "sha256_verified_against_readme": raw_meta["community_gtfs"]["sha256_matches_readme"],
        "sha256": raw_meta["community_gtfs"]["sha256"],
        "missing_required_files": missing_files,
        "counts": {
            "agencies": int(len(agency)),
            "agency_names": agency["agency_name"].tolist() if "agency_name" in agency.columns else [],
            "routes": int(len(routes)),
            "stops": int(len(stops)),
            "trips": int(len(trips)),
            "stop_times": int(len(stop_times)),
        },
        "uniqueness": {
            "unique_route_ids": unique_route_ids,
            "unique_stop_ids": unique_stop_ids,
            "unique_trip_ids": unique_trip_ids,
        },
        "coordinate_check": {
            "bounds": LUCKNOW_BOUNDS,
            "invalid_coordinate_stops": int(len(invalid_coords)),
        },
        "sequence_check": {
            "non_increasing_stop_sequence_rows": non_increasing_seq_count,
        },
        "time_format_check": {
            "invalid_arrival_times": bad_arr_times,
            "invalid_departure_times": bad_dep_times,
        },
        "referential_integrity": {
            "orphan_trip_route_ids": orphan_trip_routes,
            "orphan_stop_time_trip_ids": orphan_st_trips,
            "orphan_stop_time_stop_ids": orphan_st_stops,
        },
        "all_checks_passed": (
            len(missing_files) == 0
            and unique_route_ids
            and unique_stop_ids
            and unique_trip_ids
            and len(invalid_coords) == 0
            and non_increasing_seq_count == 0
            and bad_arr_times == 0
            and bad_dep_times == 0
            and orphan_trip_routes == 0
            and orphan_st_trips == 0
            and orphan_st_stops == 0
        ),
    }


def reconcile_routes_and_stops(
    official_df: pd.DataFrame,
    gtfs_dir: Path,
    dev_dir: Path = DEV_FIXTURE_DIR,
) -> dict[str, pd.DataFrame]:
    """Phase 3: Build route crosswalk, stop crosswalk, unmatched, and duplicate/ambiguity reports.

    Never auto-merges records based on name similarity; preserves all original source IDs.
    """
    gtfs_routes = pd.read_csv(gtfs_dir / "routes.txt", dtype=str)
    gtfs_stops = pd.read_csv(gtfs_dir / "stops.txt", dtype={"stop_id": str})
    dev_routes = pd.read_csv(dev_dir / "routes.txt", dtype=str)
    dev_stops = pd.read_csv(dev_dir / "stops.txt", dtype={"stop_id": str})

    # --- Route Crosswalk (Official LCTSL vs Community GTFS vs Dev Fixture) ---
    gtfs_by_token: dict[str, list[pd.Series]] = {}
    for _, r in gtfs_routes.iterrows():
        for tok in _extract_route_code_tokens(r.get("route_short_name", ""), r["route_id"]):
            gtfs_by_token.setdefault(tok, []).append(r)

    dev_by_token: dict[str, str] = {}
    for _, r in dev_routes.iterrows():
        for tok in _extract_route_code_tokens(r.get("route_short_name", ""), r["route_id"]):
            dev_by_token[tok] = str(r["route_id"])

    route_crosswalk_rows: list[dict[str, Any]] = []
    unmatched_route_rows: list[dict[str, Any]] = []
    ambiguity_rows: list[dict[str, Any]] = []
    matched_gtfs_route_ids: set[str] = set()

    for _, off in official_df.iterrows():
        code = str(off["official_route_code"]).strip().upper()
        candidates = gtfs_by_token.get(code, [])
        # Deduplicate candidates by route_id
        uniq_cands = {str(c["route_id"]): c for c in candidates}
        dev_id = dev_by_token.get(code, "")

        if len(uniq_cands) == 1:
            g = next(iter(uniq_cands.values()))
            gid = str(g["route_id"])
            matched_gtfs_route_ids.add(gid)
            route_crosswalk_rows.append(
                {
                    "official_route_code": code,
                    "official_route_description": off["route_description"],
                    "official_provenance": "OFFICIAL_STATIC",
                    "gtfs_route_id": gid,
                    "gtfs_route_short_name": g.get("route_short_name", ""),
                    "gtfs_route_long_name": g.get("route_long_name", ""),
                    "gtfs_provenance": "UNVERIFIED",
                    "dev_fixture_route_id": dev_id,
                    "match_status": "EXACT_ROUTE_CODE",
                    "requires_manual_review": False,
                }
            )
        elif len(uniq_cands) > 1:
            for gid, g in uniq_cands.items():
                matched_gtfs_route_ids.add(gid)
                route_crosswalk_rows.append(
                    {
                        "official_route_code": code,
                        "official_route_description": off["route_description"],
                        "official_provenance": "OFFICIAL_STATIC",
                        "gtfs_route_id": gid,
                        "gtfs_route_short_name": g.get("route_short_name", ""),
                        "gtfs_route_long_name": g.get("route_long_name", ""),
                        "gtfs_provenance": "UNVERIFIED",
                        "dev_fixture_route_id": dev_id,
                        "match_status": "AMBIGUOUS_MULTIPLE_GTFS_MATCHES",
                        "requires_manual_review": True,
                    }
                )
            ambiguity_rows.append(
                {
                    "entity_type": "route",
                    "source_pair": "OFFICIAL_STATIC_vs_UNVERIFIED_GTFS",
                    "key": code,
                    "candidate_count": len(uniq_cands),
                    "candidate_ids": ";".join(sorted(uniq_cands.keys())),
                    "reason": "Multiple community GTFS routes share the same extracted route code token.",
                }
            )
        else:
            unmatched_route_rows.append(
                {
                    "source": "OFFICIAL_STATIC",
                    "route_identifier": code,
                    "route_description": off["route_description"],
                    "reason": "Published LCTSL route code not found in community GTFS routes.txt",
                }
            )

    for _, g in gtfs_routes.iterrows():
        gid = str(g["route_id"])
        if gid not in matched_gtfs_route_ids:
            unmatched_route_rows.append(
                {
                    "source": "UNVERIFIED_COMMUNITY_GTFS",
                    "route_identifier": gid,
                    "route_description": f"{g.get('route_short_name', '')} | {g.get('route_long_name', '')}",
                    "reason": "Community GTFS route has no exact route-code match in official LCTSL timetable",
                }
            )

    # --- Stop Crosswalk (Dev Fixture SIMULATED vs Community GTFS UNVERIFIED) ---
    # Also detect duplicate stop names within Community GTFS itself.
    gtfs_stops = gtfs_stops.copy()
    gtfs_stops["norm_name"] = gtfs_stops["stop_name"].map(_normalize_text)
    dev_stops = dev_stops.copy()
    dev_stops["norm_name"] = dev_stops["stop_name"].map(_normalize_text)

    for norm_name, grp in gtfs_stops.groupby("norm_name"):
        if len(grp) > 1:
            ambiguity_rows.append(
                {
                    "entity_type": "stop",
                    "source_pair": "UNVERIFIED_COMMUNITY_GTFS_INTERNAL",
                    "key": norm_name,
                    "candidate_count": int(len(grp)),
                    "candidate_ids": ";".join(grp["stop_id"].astype(str).tolist()),
                    "reason": "Duplicate normalized stop_name in community GTFS (kept separate, not merged).",
                }
            )

    stop_crosswalk_rows: list[dict[str, Any]] = []
    unmatched_stop_rows: list[dict[str, Any]] = []
    matched_gtfs_stop_ids: set[str] = set()

    gtfs_by_norm = {k: grp for k, grp in gtfs_stops.groupby("norm_name")}

    for _, ds in dev_stops.iterrows():
        d_id = str(ds["stop_id"])
        d_name = str(ds["stop_name"])
        d_norm = str(ds["norm_name"])
        cand_df = gtfs_by_norm.get(d_norm)
        if cand_df is not None and len(cand_df) > 0:
            for _, gs in cand_df.iterrows():
                g_id = str(gs["stop_id"])
                matched_gtfs_stop_ids.add(g_id)
                stop_crosswalk_rows.append(
                    {
                        "dev_fixture_stop_id": d_id,
                        "dev_fixture_stop_name": d_name,
                        "dev_provenance": "SIMULATED",
                        "gtfs_stop_id": g_id,
                        "gtfs_stop_name": str(gs["stop_name"]),
                        "gtfs_provenance": "UNVERIFIED",
                        "match_status": "EXACT_NORMALIZED_NAME_CANDIDATE" if len(cand_df) == 1 else "AMBIGUOUS_NAME_CANDIDATE",
                        "requires_manual_review": True,  # Name match only — never auto-merged
                    }
                )
        else:
            unmatched_stop_rows.append(
                {
                    "source": "SIMULATED_DEV_FIXTURE",
                    "stop_id": d_id,
                    "stop_name": d_name,
                    "reason": "No exact normalized stop_name match in community GTFS",
                }
            )

    for _, gs in gtfs_stops.iterrows():
        g_id = str(gs["stop_id"])
        if g_id not in matched_gtfs_stop_ids:
            unmatched_stop_rows.append(
                {
                    "source": "UNVERIFIED_COMMUNITY_GTFS",
                    "stop_id": g_id,
                    "stop_name": str(gs["stop_name"]),
                    "reason": "Community GTFS stop not matched to 22-stop dev fixture",
                }
            )

    return {
        "route_crosswalk": pd.DataFrame(route_crosswalk_rows),
        "unmatched_routes": pd.DataFrame(unmatched_route_rows),
        "stop_crosswalk": pd.DataFrame(stop_crosswalk_rows),
        "unmatched_stops": pd.DataFrame(unmatched_stop_rows),
        "ambiguities": pd.DataFrame(ambiguity_rows),
    }


def ingest_static_lucknow(force_download: bool = False) -> dict[str, Any]:
    """Execute full Day 8 static ingestion, reconciliation, validation, and reporting."""
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_meta = fetch_raw_sources(force_download=force_download)
    html_text = Path(raw_meta["official_timetable"]["local_path"]).read_text(encoding="utf-8", errors="replace")
    official_df = parse_lctsl_timetable_html(html_text, raw_meta["retrieved_at_utc"])

    extracted_dir = Path(raw_meta["community_gtfs"]["extracted_dir"])
    validation_report = validate_community_gtfs(extracted_dir, raw_meta)

    # Save normalized tables with explicit provenance columns
    official_df.to_csv(NORMALIZED_DIR / "official_timetable_routes.csv", index=False)

    gtfs_routes = pd.read_csv(extracted_dir / "routes.txt", dtype=str)
    gtfs_routes["provenance"] = "UNVERIFIED"
    gtfs_routes.to_csv(NORMALIZED_DIR / "community_gtfs_routes.csv", index=False)

    gtfs_stops = pd.read_csv(extracted_dir / "stops.txt", dtype={"stop_id": str})
    gtfs_stops["provenance"] = "UNVERIFIED"
    gtfs_stops.to_csv(NORMALIZED_DIR / "community_gtfs_stops.csv", index=False)

    # Reconcile
    recon = reconcile_routes_and_stops(official_df, extracted_dir)
    recon["route_crosswalk"].to_csv(NORMALIZED_DIR / "route_crosswalk.csv", index=False)
    recon["unmatched_routes"].to_csv(NORMALIZED_DIR / "unmatched_routes_report.csv", index=False)
    recon["stop_crosswalk"].to_csv(NORMALIZED_DIR / "stop_crosswalk.csv", index=False)
    recon["unmatched_stops"].to_csv(NORMALIZED_DIR / "unmatched_stops_report.csv", index=False)
    recon["ambiguities"].to_csv(NORMALIZED_DIR / "duplicate_ambiguity_report.csv", index=False)

    # Provenance manifest
    manifest = {
        "milestone": "Day 8 - Real Static Transport Data Integration",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": raw_meta,
        "normalized_outputs": {
            "official_timetable_routes": str(NORMALIZED_DIR / "official_timetable_routes.csv"),
            "community_gtfs_routes": str(NORMALIZED_DIR / "community_gtfs_routes.csv"),
            "community_gtfs_stops": str(NORMALIZED_DIR / "community_gtfs_stops.csv"),
            "route_crosswalk": str(NORMALIZED_DIR / "route_crosswalk.csv"),
            "stop_crosswalk": str(NORMALIZED_DIR / "stop_crosswalk.csv"),
            "unmatched_routes_report": str(NORMALIZED_DIR / "unmatched_routes_report.csv"),
            "unmatched_stops_report": str(NORMALIZED_DIR / "unmatched_stops_report.csv"),
            "duplicate_ambiguity_report": str(NORMALIZED_DIR / "duplicate_ambiguity_report.csv"),
        },
        "counts": {
            "official_timetable_routes": int(len(official_df)),
            "community_gtfs_routes": int(len(gtfs_routes)),
            "community_gtfs_stops": int(len(gtfs_stops)),
            "route_crosswalk_rows": int(len(recon["route_crosswalk"])),
            "unmatched_routes_rows": int(len(recon["unmatched_routes"])),
            "stop_crosswalk_rows": int(len(recon["stop_crosswalk"])),
            "unmatched_stops_rows": int(len(recon["unmatched_stops"])),
            "ambiguity_rows": int(len(recon["ambiguities"])),
        },
    }
    (MANIFESTS_DIR / "source_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (MANIFESTS_DIR / "gtfs_validation_report.json").write_text(json.dumps(validation_report, indent=2), encoding="utf-8")

    # Source inventory & Discrepancy report
    _write_reports(raw_meta, official_df, validation_report, recon)

    return {
        "manifest": manifest,
        "validation_report": validation_report,
        "official_df": official_df,
        "reconciliation": recon,
    }


def _write_reports(
    raw_meta: dict[str, Any],
    official_df: pd.DataFrame,
    validation_report: dict[str, Any],
    recon: dict[str, pd.DataFrame],
) -> None:
    """Write source_inventory.md and discrepancy_report.md under manifests/."""
    inv_lines = [
        "# Day 8 — Static Transport Data Source Inventory",
        "",
        "## 1. Official LCTSL Published Timetable (`OFFICIAL_STATIC`)",
        f"- **URL**: `{LCTSL_TIMETABLE_URL}`",
        f"- **Retrieved (UTC)**: `{raw_meta['retrieved_at_utc']}`",
        f"- **SHA-256**: `{raw_meta['official_timetable']['sha256']}`",
        f"- **Routes Parsed**: `{len(official_df)}`",
        f"- **Depots**: `{sorted(official_df['depot'].unique().tolist())}`",
        "",
        "## 2. Community Lucknow GTFS (`UNVERIFIED`)",
        f"- **Repository**: `https://github.com/reclaimchennai/India_GTFS` (`uttar-pradesh/lucknow/bus.zip`)",
        f"- **SHA-256**: `{raw_meta['community_gtfs']['sha256']}` (Matches README: `{raw_meta['community_gtfs']['sha256_matches_readme']}`)",
        f"- **License**: `{raw_meta['community_gtfs']['license']}`",
        f"- **Service Validity**: `{raw_meta['community_gtfs']['service_validity']}`",
        f"- **Agencies**: `{validation_report['counts']['agency_names']}`",
        f"- **Routes / Stops / Trips / Stop Times**: `{validation_report['counts']['routes']} / {validation_report['counts']['stops']} / {validation_report['counts']['trips']} / {validation_report['counts']['stop_times']}`",
        "",
        "## 3. Existing Development Fixture (`SIMULATED` — Preserved Untouched)",
        "- **Path**: `backend/ml/data/gtfs_dev_fixture/` (4 routes, 22 stops, 364 trips, 2,002 stop_times)",
        "",
    ]
    (MANIFESTS_DIR / "source_inventory.md").write_text("\n".join(inv_lines), encoding="utf-8")

    rcw = recon["route_crosswalk"]
    unm_r = recon["unmatched_routes"]
    scw = recon["stop_crosswalk"]
    amb = recon["ambiguities"]

    disc_lines = [
        "# Day 8 — Static Data Discrepancy & Reconciliation Report",
        "",
        "## Summary Counts",
        f"- **Official LCTSL Timetable Routes (`OFFICIAL_STATIC`)**: `{len(official_df)}`",
        f"- **Community GTFS Routes (`UNVERIFIED`)**: `{validation_report['counts']['routes']}` (plus 32 routes without timetable in `bus.routes_without_timetable.csv`)",
        f"- **Route Crosswalk Matches**: `{len(rcw)}` rows (`EXACT_ROUTE_CODE`: `{int((rcw['match_status'] == 'EXACT_ROUTE_CODE').sum()) if len(rcw) else 0}`, `AMBIGUOUS`: `{int((rcw['match_status'] != 'EXACT_ROUTE_CODE').sum()) if len(rcw) else 0}`)",
        f"- **Unmatched Routes**: `{len(unm_r)}` rows (Official unmatched: `{int((unm_r['source'] == 'OFFICIAL_STATIC').sum()) if len(unm_r) else 0}`, GTFS unmatched: `{int((unm_r['source'] == 'UNVERIFIED_COMMUNITY_GTFS').sum()) if len(unm_r) else 0}`)",
        f"- **Stop Crosswalk Candidates (22 dev stops vs 707 GTFS stops)**: `{len(scw)}` candidate rows (all flagged `requires_manual_review=True`; never auto-merged)",
        f"- **Duplicate / Ambiguity Records**: `{len(amb)}`",
        "",
        "## Key Discrepancies Observed",
        "1. **Source Scope**: Community GTFS includes both `DIGITAL BUS` and `LCTSL` routes derived from Chalo public scheduler sweeps (Nov 2026), whereas `citybus.upgov.net/time-table` lists 22 LCTSL routes across Gomti Nagar, Dubagga, and Amausi depots.",
        "2. **Timetable vs Sweep Trips**: Official LCTSL publishes first/last departure and headway minutes (e.g., Route 101 every 9 min, Route 202 every 3 min), while Community GTFS contains 444 sampled trips from 48 half-hourly Monday sweeps and excludes 32 routes without timetables.",
        "3. **Dev Fixture Alignment**: `LCTSL-101` in `gtfs_dev_fixture` matches Official Route `101`, whereas `ROUTE-LKO-101`, `ROUTE-LKO-204`, `ROUTE-LKO-308` are synthetic development corridor IDs.",
        "",
    ]
    (MANIFESTS_DIR / "discrepancy_report.md").write_text("\n".join(disc_lines), encoding="utf-8")


def main() -> None:
    res = ingest_static_lucknow(force_download=False)
    print("=== Day 8 Real Static Data Integration Complete ===")
    print("Validation all_checks_passed:", res["validation_report"]["all_checks_passed"])
    print("Counts:", json.dumps(res["manifest"]["counts"], indent=2))


if __name__ == "__main__":
    main()
