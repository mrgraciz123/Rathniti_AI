"""
Day 9 Tests — Lucknow Transport Network Reconciliation Deliverables & Invariants.
"""

import json
import pandas as pd

from backend.ml.preprocessing.reconcile_lucknow_network import RECON_DIR
from backend.transit_data.constants import DataProvenance


def test_day9_deliverables_exist():
    expected = [
        "route_reconciliation.csv",
        "stop_reconciliation.csv",
        "geographic_anomalies.csv",
        "service_calendar_audit.csv",
        "timetable_discrepancies.csv",
        "canonical_network_readiness.json",
        "day9_reconciliation_report.md",
    ]
    for fname in expected:
        p = RECON_DIR / fname
        assert p.exists() and p.stat().st_size > 0, f"Missing/empty Day 9 file: {p}"


def test_day9_route_and_stop_reconciliation_invariants():
    rcw = pd.read_csv(RECON_DIR / "route_reconciliation.csv", dtype=str)
    scw = pd.read_csv(RECON_DIR / "stop_reconciliation.csv", dtype=str)

    # No route promoted to VERIFIED_STATIC without human sign-off & license clarity
    assert (rcw["readiness_tier"] != "VERIFIED_STATIC").all()
    assert (rcw["requires_manual_review"] == "True").all()

    # Real GTFS stop reconciliation must NOT use simulated dev fixture stop IDs
    assert not scw["source_stop_id"].str.startswith("LCTSL-").any()
    assert not scw["source_stop_id"].str.startswith("ST-").any()
    assert (scw["manual_review_status"] == "PENDING_MANUAL_REVIEW").all()


def test_day9_geographic_calendar_and_readiness_invariants():
    geo = pd.read_csv(RECON_DIR / "geographic_anomalies.csv")
    cal = pd.read_csv(RECON_DIR / "service_calendar_audit.csv")
    readiness = json.loads((RECON_DIR / "canonical_network_readiness.json").read_text(encoding="utf-8"))

    assert len(geo) == 52
    assert (geo["malformed"] == False).all()  # noqa: E712
    assert (geo["geographically_plausible"] == True).all()  # noqa: E712

    assert "WK" in set(cal["service_id"])
    assert (cal["calendar_dates_present"] == False).all()  # noqa: E712
    assert readiness["classification_counts"]["routes"]["VERIFIED_STATIC"] == 0
    assert readiness["classification_counts"]["community_gtfs_stops"]["VERIFIED_STATIC"] == 0

    # Existing DataProvenance enum must remain unchanged
    assert set(p.value for p in DataProvenance) == {
        "OFFICIAL_STATIC",
        "AUTHORIZED_LIVE",
        "MANUAL_VERIFIED",
        "SIMULATED",
    }
