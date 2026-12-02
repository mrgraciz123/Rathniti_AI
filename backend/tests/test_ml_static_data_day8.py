"""
Day 8 Tests — Real Static Transport Data Integration, Provenance & Reconciliation.
"""

import json
import re
import pandas as pd

from backend.ml.preprocessing.ingest_static_lucknow import (
    DEV_FIXTURE_DIR,
    INDIA_GTFS_README_SHA256,
    MANIFESTS_DIR,
    NORMALIZED_DIR,
)


def test_day8_deliverables_exist():
    manifest_files = [
        "source_manifest.json",
        "gtfs_validation_report.json",
        "source_inventory.md",
        "discrepancy_report.md",
    ]
    normalized_files = [
        "official_timetable_routes.csv",
        "community_gtfs_routes.csv",
        "community_gtfs_stops.csv",
        "route_crosswalk.csv",
        "stop_crosswalk.csv",
        "unmatched_routes_report.csv",
        "unmatched_stops_report.csv",
        "duplicate_ambiguity_report.csv",
    ]
    for f in manifest_files:
        p = MANIFESTS_DIR / f
        assert p.exists() and p.stat().st_size > 0, f"Missing/empty manifest file: {p}"
    for f in normalized_files:
        p = NORMALIZED_DIR / f
        assert p.exists() and p.stat().st_size > 0, f"Missing/empty normalized file: {p}"


def test_day8_official_timetable_schema_and_provenance():
    df = pd.read_csv(NORMALIZED_DIR / "official_timetable_routes.csv", dtype={"official_route_code": str})
    assert len(df) == 22
    assert (df["provenance"] == "OFFICIAL_STATIC").all()
    assert df["official_route_code"].is_unique
    # 2 official routes (1001, PMI-03(A)) omit the numeric frequency ("Minutes" only on portal)
    assert (df["published_frequency_minutes"].dropna() > 0).all()

    hhmm = re.compile(r"^\d{1,2}:\d{2}$")
    for col in ("up_first_departure", "up_last_departure", "down_first_departure", "down_last_departure"):
        assert df[col].astype(str).map(lambda x: bool(hhmm.match(x))).all(), f"Invalid time in {col}"


def test_day8_gtfs_validation_and_provenance():
    report = json.loads((MANIFESTS_DIR / "gtfs_validation_report.json").read_text(encoding="utf-8"))
    assert report["provenance"] == "UNVERIFIED"
    assert report["sha256"] == INDIA_GTFS_README_SHA256
    assert report["sha256_verified_against_readme"] is True
    assert report["missing_required_files"] == []
    assert report["counts"]["routes"] == 32
    assert report["counts"]["stops"] == 707
    assert report["counts"]["trips"] == 444
    assert all(report["uniqueness"].values())
    assert report["sequence_check"]["non_increasing_stop_sequence_rows"] == 0
    assert report["time_format_check"]["invalid_arrival_times"] == 0
    assert report["time_format_check"]["invalid_departure_times"] == 0
    assert all(v == 0 for v in report["referential_integrity"].values())

    gtfs_routes = pd.read_csv(NORMALIZED_DIR / "community_gtfs_routes.csv")
    gtfs_stops = pd.read_csv(NORMALIZED_DIR / "community_gtfs_stops.csv")
    assert (gtfs_routes["provenance"] == "UNVERIFIED").all()
    assert (gtfs_stops["provenance"] == "UNVERIFIED").all()


def test_day8_crosswalks_preserve_ids_and_do_not_automerge():
    rcw = pd.read_csv(NORMALIZED_DIR / "route_crosswalk.csv", dtype=str)
    scw = pd.read_csv(NORMALIZED_DIR / "stop_crosswalk.csv", dtype=str)

    assert (rcw["official_provenance"] == "OFFICIAL_STATIC").all()
    assert (rcw["gtfs_provenance"] == "UNVERIFIED").all()
    # Ambiguous matches must be flagged for manual review
    amb = rcw[rcw["match_status"] != "EXACT_ROUTE_CODE"]
    assert (amb["requires_manual_review"] == "True").all()

    # Stop name candidates must NEVER be auto-merged
    assert (scw["dev_provenance"] == "SIMULATED").all()
    assert (scw["gtfs_provenance"] == "UNVERIFIED").all()
    assert (scw["requires_manual_review"] == "True").all()


def test_day8_dev_fixture_untouched():
    dev_routes = pd.read_csv(DEV_FIXTURE_DIR / "routes.txt")
    dev_stops = pd.read_csv(DEV_FIXTURE_DIR / "stops.txt")
    assert len(dev_routes) == 4
    assert len(dev_stops) == 22
