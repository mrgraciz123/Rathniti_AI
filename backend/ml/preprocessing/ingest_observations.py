"""
Day 11 — Passenger Observation CSV Ingestion, Staging & Human Review Pipeline.

Reuses Day 10 validation rules from backend.ml.preprocessing.observation_schema.
Stages incoming CSVs under backend/ml/data/passenger_observations/:
- raw/       (immutable copies + SHA-256)
- staging/   (validated UNVERIFIED or SIMULATED batches awaiting review)
- verified/  (ONLY UNVERIFIED batches promoted to MANUAL_VERIFIED after ACCEPTED review)
- rejected/  (quarantined invalid/rejected batches + error logs)
- manifests/ (batch manifests + idempotency index)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from backend.ml.preprocessing.observation_schema import (
    ALLOWED_OBSERVATION_STATUS,
    IST_TZ,
    ML_DIR,
    _parse_ist_timestamp,
    validate_observation_dataset,
)

OBS_BASE_DIR = ML_DIR / "data" / "passenger_observations"
REVIEWER_RE = re.compile(r"^(REV|OBS)-[A-Z0-9_-]{3,24}$")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _now_ist_iso() -> str:
    return datetime.now(IST_TZ).isoformat()


def _ensure_dirs(base_dir: Path) -> dict[str, Path]:
    dirs = {
        "raw": base_dir / "raw",
        "staging": base_dir / "staging",
        "verified": base_dir / "verified",
        "rejected": base_dir / "rejected",
        "manifests": base_dir / "manifests",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def _load_index(manifests_dir: Path) -> dict[str, Any]:
    idx_path = manifests_dir / "ingestion_index.json"
    if idx_path.exists():
        return json.loads(idx_path.read_text(encoding="utf-8"))
    return {
        "batch_hashes": {},
        "seen_session_ids": [],
        "seen_observation_ids": [],
        "seen_event_ids": [],
    }


def _save_index(manifests_dir: Path, index: dict[str, Any]) -> None:
    (manifests_dir / "ingestion_index.json").write_text(
        json.dumps(index, indent=2), encoding="utf-8"
    )


def reconcile_batch_entities(
    sessions_df: pd.DataFrame,
    intervals_df: pd.DataFrame,
    events_df: pd.DataFrame,
    coverage_complete: bool = False,
) -> dict[str, Any]:
    """Phase 5: Cross-entity reconciliation without silently altering counts."""
    if not coverage_complete:
        return {
            "reconciliation_status": "INCOMPLETE",
            "coverage_complete": False,
            "reason": "Partial observation coverage declared; cross-entity differences are not treated as failures.",
            "discrepancies": [],
        }

    discrepancies: list[dict[str, Any]] = []
    # Parse timestamps for matching events into [interval_start, interval_end)
    ev = events_df.copy()
    ev["_arr_dt"] = ev["arrival_timestamp"].map(lambda x: _parse_ist_timestamp(x, "arrival_timestamp"))

    # Check duplicate (session_id, source_stop_id, source_route_id, arrival_timestamp) in events
    dup_ev = ev[ev.duplicated(subset=["session_id", "source_stop_id", "source_route_id", "arrival_timestamp"], keep=False)]
    if len(dup_ev) > 0:
        discrepancies.append(
            {
                "type": "DUPLICATE_VEHICLE_EVENT_TIMESTAMP",
                "count": int(len(dup_ev)),
                "event_ids": dup_ev["event_id"].astype(str).tolist(),
            }
        )

    for _, iv in intervals_df.iterrows():
        sid = str(iv["session_id"])
        stop_id = str(iv["source_stop_id"])
        i_start = _parse_ist_timestamp(iv["interval_start"], "interval_start")
        i_end = _parse_ist_timestamp(iv["interval_end"], "interval_end")
        q_board = int(iv["boardings_total"])

        matched_ev = ev[
            (ev["session_id"].astype(str) == sid)
            & (ev["source_stop_id"].astype(str) == stop_id)
            & (ev["_arr_dt"] >= i_start)
            & (ev["_arr_dt"] < i_end)
        ]
        ev_board_sum = int(matched_ev["boardings"].sum()) if len(matched_ev) else 0

        if q_board > 0 and len(matched_ev) == 0:
            discrepancies.append(
                {
                    "type": "MISSING_VEHICLE_EVENTS",
                    "observation_id": str(iv["observation_id"]),
                    "queue_boardings": q_board,
                    "vehicle_boardings": 0,
                }
            )
        elif ev_board_sum != q_board:
            discrepancies.append(
                {
                    "type": "QUEUE_VS_VEHICLE_BOARDING_DIFFERENCE",
                    "observation_id": str(iv["observation_id"]),
                    "queue_boardings": q_board,
                    "vehicle_boardings": ev_board_sum,
                    "note": "Vehicle boardings may include non-queue boardings; original counts preserved.",
                }
            )

    return {
        "reconciliation_status": "RECONCILED_CLEAN" if not discrepancies else "DISCREPANCIES_FOUND",
        "coverage_complete": True,
        "discrepancies": discrepancies,
    }


def ingest_observation_batch(
    sessions_csv: Path,
    intervals_csv: Path,
    events_csv: Path,
    coverage_complete: bool = False,
    base_dir: Path = OBS_BASE_DIR,
) -> dict[str, Any]:
    """Validate, hash, immutably archive raw CSVs, and stage or quarantine a batch."""
    dirs = _ensure_dirs(base_dir)
    index = _load_index(dirs["manifests"])

    sessions_csv = Path(sessions_csv)
    intervals_csv = Path(intervals_csv)
    events_csv = Path(events_csv)

    hashes = {
        "sessions_sha256": _sha256_file(sessions_csv),
        "intervals_sha256": _sha256_file(intervals_csv),
        "events_sha256": _sha256_file(events_csv),
    }
    batch_hash = hashlib.sha256(
        f"{hashes['sessions_sha256']}:{hashes['intervals_sha256']}:{hashes['events_sha256']}".encode("utf-8")
    ).hexdigest()

    # Idempotency check
    if batch_hash in index["batch_hashes"]:
        existing_id = index["batch_hashes"][batch_hash]
        return {
            "status": "DUPLICATE_BATCH_SKIPPED",
            "batch_id": existing_id,
            "batch_hash": batch_hash,
        }

    ingested_at = _now_ist_iso()
    batch_id = f"BATCH-{datetime.now(IST_TZ).strftime('%Y%m%d-%H%M%S')}-{batch_hash[:8]}"

    # 1. Immutable raw archival
    raw_batch_dir = dirs["raw"] / batch_id
    raw_batch_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sessions_csv, raw_batch_dir / "observation_sessions.csv")
    shutil.copy2(intervals_csv, raw_batch_dir / "stop_interval_observations.csv")
    shutil.copy2(events_csv, raw_batch_dir / "vehicle_stop_events.csv")

    # 2. Parse & validate
    sessions_df = pd.read_csv(raw_batch_dir / "observation_sessions.csv")
    intervals_df = pd.read_csv(raw_batch_dir / "stop_interval_observations.csv")
    events_df = pd.read_csv(raw_batch_dir / "vehicle_stop_events.csv")

    val_result = validate_observation_dataset(sessions_df, intervals_df, events_df)
    errors = list(val_result["errors"])

    if val_result["valid"]:
        # Prevent auto-promotion / pre-claimed MANUAL_VERIFIED on raw ingestion
        for label, df in [
            ("sessions", sessions_df),
            ("intervals", intervals_df),
            ("events", events_df),
        ]:
            if (df["provenance"] == "MANUAL_VERIFIED").any():
                errors.append(
                    f"{label}: incoming CSV cannot pre-claim provenance='MANUAL_VERIFIED'; "
                    "must enter as UNVERIFIED (or SIMULATED for test fixtures)."
                )

        # Prevent cross-batch duplicate record IDs
        dup_s = set(sessions_df["session_id"].astype(str)) & set(index["seen_session_ids"])
        dup_i = set(intervals_df["observation_id"].astype(str)) & set(index["seen_observation_ids"])
        dup_e = set(events_df["event_id"].astype(str)) & set(index["seen_event_ids"])
        if dup_s:
            errors.append(f"Duplicate session_id(s) already ingested: {sorted(dup_s)}")
        if dup_i:
            errors.append(f"Duplicate observation_id(s) already ingested: {sorted(dup_i)}")
        if dup_e:
            errors.append(f"Duplicate event_id(s) already ingested: {sorted(dup_e)}")

        # Session window consistency
        sess_win: dict[str, tuple[datetime, datetime]] = {}
        for _, r in sessions_df.iterrows():
            sess_win[str(r["session_id"])] = (
                _parse_ist_timestamp(r["session_start"], "session_start"),
                _parse_ist_timestamp(r["session_end"], "session_end"),
            )
        for _, iv in intervals_df.iterrows():
            st, en = sess_win[str(iv["session_id"])]
            i_st = _parse_ist_timestamp(iv["interval_start"], "interval_start")
            i_en = _parse_ist_timestamp(iv["interval_end"], "interval_end")
            if i_st < st or i_en > en:
                errors.append(
                    f"interval[{iv['observation_id']}]: falls outside session window [{st.isoformat()}, {en.isoformat()}]"
                )

    if errors:
        rej_dir = dirs["rejected"] / batch_id
        rej_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(raw_batch_dir / "observation_sessions.csv", rej_dir / "observation_sessions.csv")
        shutil.copy2(raw_batch_dir / "stop_interval_observations.csv", rej_dir / "stop_interval_observations.csv")
        shutil.copy2(raw_batch_dir / "vehicle_stop_events.csv", rej_dir / "vehicle_stop_events.csv")
        (rej_dir / "errors.json").write_text(json.dumps({"errors": errors}, indent=2), encoding="utf-8")

        manifest = {
            "batch_id": batch_id,
            "batch_hash": batch_hash,
            "ingested_at": ingested_at,
            "status": "REJECTED_QUARANTINED",
            "hashes": hashes,
            "errors": errors,
        }
        (dirs["manifests"] / f"{batch_id}_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    # 3. Cross-entity reconciliation & Staging
    recon = reconcile_batch_entities(sessions_df, intervals_df, events_df, coverage_complete=coverage_complete)
    stg_dir = dirs["staging"] / batch_id
    stg_dir.mkdir(parents=True, exist_ok=True)
    sessions_df.to_csv(stg_dir / "observation_sessions.csv", index=False)
    intervals_df.to_csv(stg_dir / "stop_interval_observations.csv", index=False)
    events_df.to_csv(stg_dir / "vehicle_stop_events.csv", index=False)

    # Update index
    index["batch_hashes"][batch_hash] = batch_id
    index["seen_session_ids"].extend(sessions_df["session_id"].astype(str).tolist())
    index["seen_observation_ids"].extend(intervals_df["observation_id"].astype(str).tolist())
    index["seen_event_ids"].extend(events_df["event_id"].astype(str).tolist())
    _save_index(dirs["manifests"], index)

    batch_provenances = sorted(set(sessions_df["provenance"].astype(str).tolist()))
    manifest = {
        "batch_id": batch_id,
        "batch_hash": batch_hash,
        "ingested_at": ingested_at,
        "status": "STAGED_FOR_REVIEW",
        "batch_provenances": batch_provenances,
        "hashes": hashes,
        "counts": val_result["counts"],
        "reconciliation": recon,
        "review_history": [],
    }
    (dirs["manifests"] / f"{batch_id}_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def review_observation_batch(
    batch_id: str,
    new_status: str,
    reviewer_code: str,
    review_notes: str = "",
    base_dir: Path = OBS_BASE_DIR,
) -> dict[str, Any]:
    """Phase 6: Human review workflow for staged batches."""
    if new_status not in ALLOWED_OBSERVATION_STATUS:
        raise ValueError(f"Invalid observation_status: {new_status!r}")
    if not REVIEWER_RE.match(reviewer_code):
        raise ValueError(f"reviewer_code must be pseudonymous (REV-* or OBS-*), got {reviewer_code!r}")

    dirs = _ensure_dirs(base_dir)
    manifest_path = dirs["manifests"] / f"{batch_id}_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found for batch: {batch_id}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    stg_dir = dirs["staging"] / batch_id
    if not stg_dir.exists():
        raise FileNotFoundError(f"Staged files not found for batch: {batch_id}")

    reviewed_at = _now_ist_iso()
    review_entry = {
        "reviewer_code": reviewer_code,
        "reviewed_at": reviewed_at,
        "decision": new_status,
        "notes": review_notes,
    }
    manifest.setdefault("review_history", []).append(review_entry)

    if new_status == "ACCEPTED":
        if "SIMULATED" in manifest.get("batch_provenances", []):
            raise ValueError("SIMULATED test fixtures cannot be promoted to MANUAL_VERIFIED!")
        ver_dir = dirs["verified"] / batch_id
        ver_dir.mkdir(parents=True, exist_ok=True)
        for fname in ("observation_sessions.csv", "stop_interval_observations.csv", "vehicle_stop_events.csv"):
            df = pd.read_csv(stg_dir / fname)
            df["provenance"] = "MANUAL_VERIFIED"
            if "observation_status" in df.columns:
                df["observation_status"] = "ACCEPTED"
            df.to_csv(ver_dir / fname, index=False)
        manifest["status"] = "VERIFIED_MANUAL"
    elif new_status == "REJECTED":
        rej_dir = dirs["rejected"] / batch_id
        rej_dir.mkdir(parents=True, exist_ok=True)
        for fname in ("observation_sessions.csv", "stop_interval_observations.csv", "vehicle_stop_events.csv"):
            shutil.copy2(stg_dir / fname, rej_dir / fname)
        (rej_dir / "errors.json").write_text(
            json.dumps({"rejected_by": reviewer_code, "notes": review_notes}, indent=2), encoding="utf-8"
        )
        manifest["status"] = "REJECTED_BY_REVIEWER"
    else:
        manifest["status"] = f"REVIEW_{new_status}"

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest passenger observation CSVs (Day 11).")
    parser.add_argument("--sessions", required=True, type=Path)
    parser.add_argument("--intervals", required=True, type=Path)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--coverage-complete", action="store_true")
    args = parser.parse_args()

    res = ingest_observation_batch(
        sessions_csv=args.sessions,
        intervals_csv=args.intervals,
        events_csv=args.events,
        coverage_complete=args.coverage_complete,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
