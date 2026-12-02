"""
Day 11 Tests — Passenger Observation CSV Ingestion, Staging, Quarantine & Review.

All test fixtures use SIMULATED provenance (except an isolated in-tmp_path
UNVERIFIED workflow test to verify human-only promotion to MANUAL_VERIFIED).
No real observations are created or exported into the repository.
"""

from pathlib import Path
import json

import pandas as pd
import pytest

from backend.ml.preprocessing.ingest_observations import (
    OBS_BASE_DIR,
    _sha256_file,
    ingest_observation_batch,
    review_observation_batch,
)


def _write_sim_csvs(
    folder: Path,
    provenance: str = "SIMULATED",
    obs_status: str = "DRAFT",
) -> tuple[Path, Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    s_path = folder / "sessions.csv"
    i_path = folder / "intervals.csv"
    e_path = folder / "events.csv"

    pd.DataFrame(
        [
            {
                "session_id": "SIM-S1",
                "observation_date": "2026-12-01",
                "session_start": "2026-12-01T08:00:00+05:30",
                "session_end": "2026-12-01T09:00:00+05:30",
                "observer_code": "OBS-TEST-01",
                "collection_method": "AUDIT_TEST_FIXTURE",
                "protocol_version": "1.0.0",
                "observation_status": obs_status,
                "provenance": provenance,
            }
        ]
    ).to_csv(s_path, index=False)

    pd.DataFrame(
        [
            {
                "observation_id": "SIM-O1",
                "session_id": "SIM-S1",
                "source_namespace": "COMMUNITY_GTFS_UNVERIFIED",
                "source_stop_id": "lucknow-TEST-1",
                "interval_start": "2026-12-01T08:00:00+05:30",
                "interval_end": "2026-12-01T08:15:00+05:30",
                "queue_start": 4,
                "passenger_arrivals": 10,
                "boardings_total": 8,
                "passenger_departures_from_queue": 1,
                "queue_end": 5,
                "measurement_method": "AUDIT_TEST_FIXTURE",
                "provenance": provenance,
            }
        ]
    ).to_csv(i_path, index=False)

    pd.DataFrame(
        [
            {
                "event_id": "SIM-E1",
                "session_id": "SIM-S1",
                "source_namespace": "COMMUNITY_GTFS_UNVERIFIED",
                "source_stop_id": "lucknow-TEST-1",
                "source_route_id": "lucknow-XdDTCAHP",
                "raw_direction_id": "0",
                "trip_id": None,
                "vehicle_id": None,
                "arrival_timestamp": "2026-12-01T08:07:00+05:30",
                "departure_timestamp": "2026-12-01T08:08:00+05:30",
                "boardings": 8,
                "alightings": 2,
                "onboard_load_before": 20,
                "onboard_load_after": 26,
                "measurement_method": "AUDIT_TEST_FIXTURE",
                "provenance": provenance,
            }
        ]
    ).to_csv(e_path, index=False)
    return s_path, i_path, e_path


def test_day11_directories_exist():
    for sub in ("raw", "staging", "verified", "rejected", "manifests"):
        assert (OBS_BASE_DIR / sub).is_dir()


def test_valid_csv_ingestion_raw_immutability_and_idempotency(tmp_path: Path):
    src = tmp_path / "src"
    base = tmp_path / "obs_store"
    s, i, e = _write_sim_csvs(src)

    res = ingest_observation_batch(s, i, e, coverage_complete=True, base_dir=base)
    assert res["status"] == "STAGED_FOR_REVIEW"
    assert res["reconciliation"]["reconciliation_status"] == "RECONCILED_CLEAN"

    # Immutable raw preservation
    raw_dir = base / "raw" / res["batch_id"]
    assert _sha256_file(raw_dir / "observation_sessions.csv") == res["hashes"]["sessions_sha256"]
    assert _sha256_file(raw_dir / "stop_interval_observations.csv") == res["hashes"]["intervals_sha256"]

    # Idempotent duplicate import
    dup = ingest_observation_batch(s, i, e, coverage_complete=True, base_dir=base)
    assert dup["status"] == "DUPLICATE_BATCH_SKIPPED"
    assert dup["batch_id"] == res["batch_id"]


def test_partial_observation_handling_reports_incomplete(tmp_path: Path):
    s, i, e = _write_sim_csvs(tmp_path / "src")
    res = ingest_observation_batch(s, i, e, coverage_complete=False, base_dir=tmp_path / "store")
    assert res["status"] == "STAGED_FOR_REVIEW"
    assert res["reconciliation"]["reconciliation_status"] == "INCOMPLETE"


def test_quarantine_invalid_headers_missing_ids_and_broken_session(tmp_path: Path):
    s, i, e = _write_sim_csvs(tmp_path / "src1")
    df_bad = pd.read_csv(i).drop(columns=["queue_start"])
    df_bad.to_csv(i, index=False)
    r1 = ingest_observation_batch(s, i, e, base_dir=tmp_path / "store1")
    assert r1["status"] == "REJECTED_QUARANTINED"
    assert (tmp_path / "store1" / "rejected" / r1["batch_id"] / "errors.json").exists()

    s2, i2, e2 = _write_sim_csvs(tmp_path / "src2")
    df_i2 = pd.read_csv(i2)
    df_i2.loc[0, "session_id"] = "UNKNOWN-SESSION"
    df_i2.to_csv(i2, index=False)
    r2 = ingest_observation_batch(s2, i2, e2, base_dir=tmp_path / "store2")
    assert r2["status"] == "REJECTED_QUARANTINED"


def test_quarantine_bad_timestamps_wrong_tz_queue_and_occupancy_failures(tmp_path: Path):
    # Wrong timezone (+00:00 instead of +05:30)
    s, i, e = _write_sim_csvs(tmp_path / "src_tz")
    df_i = pd.read_csv(i)
    df_i.loc[0, "interval_start"] = "2026-12-01T08:00:00+00:00"
    df_i.to_csv(i, index=False)
    assert ingest_observation_batch(s, i, e, base_dir=tmp_path / "st1")["status"] == "REJECTED_QUARANTINED"

    # Queue balance failure
    s2, i2, e2 = _write_sim_csvs(tmp_path / "src_q")
    df_i2 = pd.read_csv(i2)
    df_i2.loc[0, "queue_end"] = 99
    df_i2.to_csv(i2, index=False)
    assert ingest_observation_batch(s2, i2, e2, base_dir=tmp_path / "st2")["status"] == "REJECTED_QUARANTINED"

    # Vehicle occupancy failure
    s3, i3, e3 = _write_sim_csvs(tmp_path / "src_occ")
    df_e3 = pd.read_csv(e3)
    df_e3.loc[0, "onboard_load_after"] = 99
    df_e3.to_csv(e3, index=False)
    assert ingest_observation_batch(s3, i3, e3, base_dir=tmp_path / "st3")["status"] == "REJECTED_QUARANTINED"


def test_duplicate_record_ids_across_batches_rejected(tmp_path: Path):
    base = tmp_path / "store"
    s1, i1, e1 = _write_sim_csvs(tmp_path / "b1")
    r1 = ingest_observation_batch(s1, i1, e1, base_dir=base)
    assert r1["status"] == "STAGED_FOR_REVIEW"

    # Different file hash (changed arrival count) but same IDs
    s2, i2, e2 = _write_sim_csvs(tmp_path / "b2")
    df_i2 = pd.read_csv(i2)
    df_i2.loc[0, "passenger_arrivals"] = 11
    df_i2.loc[0, "queue_end"] = 6
    df_i2.to_csv(i2, index=False)
    r2 = ingest_observation_batch(s2, i2, e2, base_dir=base)
    assert r2["status"] == "REJECTED_QUARANTINED"


def test_prevents_auto_verification_and_enforces_review_and_privacy(tmp_path: Path):
    # Pre-claimed MANUAL_VERIFIED on raw ingestion is rejected
    s, i, e = _write_sim_csvs(tmp_path / "src_pre", provenance="MANUAL_VERIFIED")
    r_pre = ingest_observation_batch(s, i, e, base_dir=tmp_path / "st_pre")
    assert r_pre["status"] == "REJECTED_QUARANTINED"

    # SIMULATED fixture cannot be promoted to MANUAL_VERIFIED
    base = tmp_path / "st_sim"
    s_sim, i_sim, e_sim = _write_sim_csvs(tmp_path / "src_sim", provenance="SIMULATED")
    r_sim = ingest_observation_batch(s_sim, i_sim, e_sim, base_dir=base)
    with pytest.raises(ValueError):
        review_observation_batch(r_sim["batch_id"], "ACCEPTED", "REV-001", base_dir=base)

    # PII column rejected
    s_pii, i_pii, e_pii = _write_sim_csvs(tmp_path / "src_pii")
    df_s = pd.read_csv(s_pii)
    df_s["phone_number"] = "9999999999"
    df_s.to_csv(s_pii, index=False)
    assert ingest_observation_batch(s_pii, i_pii, e_pii, base_dir=tmp_path / "st_pii")["status"] == "REJECTED_QUARANTINED"

    # Non-pseudonymous reviewer rejected
    with pytest.raises(ValueError):
        review_observation_batch(r_sim["batch_id"], "UNDER_REVIEW", "AbhayTiwari", base_dir=base)
