"""
Day 10 — Real Passenger Observation Schema & Validation Module.

Defines schemas and strict validation rules for three observation entities:
1. observation_sessions
2. stop_interval_observations (15-min [start, end) intervals)
3. vehicle_stop_events (boardings, alightings, nullable occupancy/trip/vehicle)

Schema & validation only — does NOT collect real observations, generate
synthetic datasets, or modify existing ML models/datasets or DataProvenance.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ML_DIR / "data" / "observation_schema"
IST_TZ = ZoneInfo("Asia/Kolkata")

ALLOWED_PROVENANCE = {"UNVERIFIED", "MANUAL_VERIFIED", "SIMULATED"}
ALLOWED_OBSERVATION_STATUS = {"DRAFT", "SUBMITTED", "UNDER_REVIEW", "ACCEPTED", "REJECTED"}
ALLOWED_COLLECTION_METHODS = {"MANUAL_TALLY", "MANUAL_DIGITAL_SHEET", "AUDIT_TEST_FIXTURE"}
ALLOWED_SOURCE_NAMESPACES = {"OFFICIAL_STATIC", "COMMUNITY_GTFS_UNVERIFIED", "CANONICAL_PENDING"}

PII_FORBIDDEN_FIELDS = {
    "passenger_name",
    "name",
    "phone",
    "phone_number",
    "mobile",
    "email",
    "ticket_id",
    "ticket_number",
    "card_id",
    "photo_url",
    "video_url",
    "aadhaar",
}

SESSION_COLUMNS = [
    "session_id",
    "observation_date",
    "session_start",
    "session_end",
    "observer_code",
    "collection_method",
    "protocol_version",
    "observation_status",
    "provenance",
]

STOP_INTERVAL_COLUMNS = [
    "observation_id",
    "session_id",
    "source_namespace",
    "source_stop_id",
    "interval_start",
    "interval_end",
    "queue_start",
    "passenger_arrivals",
    "boardings_total",
    "passenger_departures_from_queue",
    "queue_end",
    "measurement_method",
    "provenance",
]

VEHICLE_EVENT_COLUMNS = [
    "event_id",
    "session_id",
    "source_namespace",
    "source_stop_id",
    "source_route_id",
    "raw_direction_id",
    "trip_id",
    "vehicle_id",
    "arrival_timestamp",
    "departure_timestamp",
    "boardings",
    "alightings",
    "onboard_load_before",
    "onboard_load_after",
    "measurement_method",
    "provenance",
]

PSEUDONYM_RE = re.compile(r"^OBS-[A-Z0-9_-]{3,24}$")


def _parse_ist_timestamp(value: Any, field_name: str) -> datetime:
    """Parse an ISO-8601 timestamp and require explicit timezone awareness (Asia/Kolkata)."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
        raise ValueError(f"{field_name} is required and must be a timezone-aware ISO-8601 timestamp.")
    raw = str(value).strip()
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid ISO-8601 timestamp: {raw!r}") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware (Asia/Kolkata, +05:30): {raw!r}")
    # Verify offset matches Asia/Kolkata (+05:30)
    if dt.astimezone(IST_TZ).utcoffset() != dt.utcoffset():
        raise ValueError(f"{field_name} must use Asia/Kolkata (+05:30) offset: {raw!r}")
    return dt


def _is_non_neg_int(val: Any, allow_null: bool = False) -> int | None:
    """Validate non-negative integer; preserve None/NaN as None when allow_null=True."""
    if val is None or (isinstance(val, float) and pd.isna(val)) or str(val).strip() == "":
        if allow_null:
            return None
        raise ValueError("Required integer field is missing/null.")
    if isinstance(val, bool):
        raise ValueError(f"Boolean not allowed for integer count: {val!r}")
    try:
        fval = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Expected integer, got {val!r}") from exc
    if not fval.is_integer():
        raise ValueError(f"Count must be an integer, got {val!r}")
    ival = int(fval)
    if ival < 0:
        raise ValueError(f"Count must be non-negative, got {ival}")
    return ival


def _check_no_pii_columns(df: pd.DataFrame, entity_name: str) -> list[str]:
    found = sorted(set(c.lower() for c in df.columns) & PII_FORBIDDEN_FIELDS)
    if found:
        return [f"{entity_name}: forbidden PII/media columns present: {found}"]
    return []


def validate_observation_dataset(
    sessions_df: pd.DataFrame,
    intervals_df: pd.DataFrame,
    events_df: pd.DataFrame,
) -> dict[str, Any]:
    """Validate all three passenger observation tables and cross-table invariants.

    Returns a structured report: {"valid": bool, "errors": [...], "counts": {...}}.
    """
    errors: list[str] = []

    # 1. Privacy & Schema checks
    for name, df, expected_cols in [
        ("observation_sessions", sessions_df, SESSION_COLUMNS),
        ("stop_interval_observations", intervals_df, STOP_INTERVAL_COLUMNS),
        ("vehicle_stop_events", events_df, VEHICLE_EVENT_COLUMNS),
    ]:
        errors.extend(_check_no_pii_columns(df, name))
        missing = [c for c in expected_cols if c not in df.columns]
        if missing:
            errors.append(f"{name}: missing required columns {missing}")

    if errors:
        return {"valid": False, "errors": errors, "counts": {}}

    # 2. Validate Sessions
    valid_session_ids: set[str] = set()
    session_windows: dict[str, tuple[datetime, datetime]] = {}
    for idx, row in sessions_df.iterrows():
        sid = str(row["session_id"]).strip()
        if not sid:
            errors.append(f"session[{idx}]: empty session_id")
            continue
        if sid in valid_session_ids:
            errors.append(f"session[{idx}]: duplicate session_id {sid!r}")
        valid_session_ids.add(sid)

        obs_code = str(row["observer_code"]).strip()
        if not PSEUDONYM_RE.match(obs_code):
            errors.append(f"session[{sid}]: observer_code {obs_code!r} must be pseudonymous (OBS-...)")

        if str(row["collection_method"]) not in ALLOWED_COLLECTION_METHODS:
            errors.append(f"session[{sid}]: invalid collection_method {row['collection_method']!r}")
        if str(row["observation_status"]) not in ALLOWED_OBSERVATION_STATUS:
            errors.append(f"session[{sid}]: invalid observation_status {row['observation_status']!r}")
        if str(row["provenance"]) not in ALLOWED_PROVENANCE:
            errors.append(f"session[{sid}]: invalid provenance {row['provenance']!r}")

        try:
            s_start = _parse_ist_timestamp(row["session_start"], "session_start")
            s_end = _parse_ist_timestamp(row["session_end"], "session_end")
            if s_end <= s_start:
                errors.append(f"session[{sid}]: session_end must be > session_start")
            session_windows[sid] = (s_start, s_end)
        except ValueError as exc:
            errors.append(f"session[{sid}]: {exc}")

    # 3. Validate Stop Interval Observations
    seen_obs_ids: set[str] = set()
    parsed_intervals: list[tuple[str, str, datetime, datetime]] = []

    for idx, row in intervals_df.iterrows():
        oid = str(row["observation_id"]).strip()
        sid = str(row["session_id"]).strip()
        stop_id = str(row["source_stop_id"]).strip()

        if not oid:
            errors.append(f"interval[{idx}]: empty observation_id")
        elif oid in seen_obs_ids:
            errors.append(f"interval[{idx}]: duplicate observation_id {oid!r}")
        seen_obs_ids.add(oid)

        if sid not in valid_session_ids:
            errors.append(f"interval[{oid}]: unknown session_id {sid!r}")
        if not stop_id:
            errors.append(f"interval[{oid}]: empty source_stop_id")
        if str(row["source_namespace"]) not in ALLOWED_SOURCE_NAMESPACES:
            errors.append(f"interval[{oid}]: invalid source_namespace {row['source_namespace']!r}")
        if str(row["provenance"]) not in ALLOWED_PROVENANCE:
            errors.append(f"interval[{oid}]: invalid provenance {row['provenance']!r}")

        try:
            i_start = _parse_ist_timestamp(row["interval_start"], "interval_start")
            i_end = _parse_ist_timestamp(row["interval_end"], "interval_end")
            if i_end - i_start != timedelta(minutes=15):
                errors.append(
                    f"interval[{oid}]: duration must be exactly 15 minutes, got {i_end - i_start}"
                )
            parsed_intervals.append((sid, stop_id, i_start, i_end))
        except ValueError as exc:
            errors.append(f"interval[{oid}]: {exc}")

        try:
            q_start = _is_non_neg_int(row["queue_start"], allow_null=False)
            arr = _is_non_neg_int(row["passenger_arrivals"], allow_null=False)
            board = _is_non_neg_int(row["boardings_total"], allow_null=False)
            other_dep = _is_non_neg_int(row["passenger_departures_from_queue"], allow_null=False)
            q_end = _is_non_neg_int(row["queue_end"], allow_null=False)
            expected_q_end = q_start + arr - board - other_dep
            if q_end != expected_q_end:
                errors.append(
                    f"interval[{oid}]: queue balance mismatch: queue_end={q_end} != "
                    f"queue_start({q_start}) + arrivals({arr}) - boardings({board}) - other_dep({other_dep}) = {expected_q_end}"
                )
        except ValueError as exc:
            errors.append(f"interval[{oid}]: {exc}")

    # Check overlapping intervals within the same (session_id, source_stop_id)
    # Boundaries are [start, end), so end_prev == start_next is valid and non-overlapping.
    by_sess_stop: dict[tuple[str, str], list[tuple[datetime, datetime]]] = {}
    for sid, stop_id, st, en in parsed_intervals:
        by_sess_stop.setdefault((sid, stop_id), []).append((st, en))
    for (sid, stop_id), spans in by_sess_stop.items():
        spans_sorted = sorted(spans, key=lambda x: x[0])
        for (_, prev_end), (cur_start, _) in zip(spans_sorted, spans_sorted[1:]):
            if cur_start < prev_end:
                errors.append(
                    f"interval overlap in session={sid}, stop={stop_id}: "
                    f"{cur_start.isoformat()} < {prev_end.isoformat()}"
                )

    # 4. Validate Vehicle Stop Events
    seen_event_ids: set[str] = set()
    for idx, row in events_df.iterrows():
        eid = str(row["event_id"]).strip()
        sid = str(row["session_id"]).strip()
        if not eid:
            errors.append(f"event[{idx}]: empty event_id")
        elif eid in seen_event_ids:
            errors.append(f"event[{idx}]: duplicate event_id {eid!r}")
        seen_event_ids.add(eid)

        if sid not in valid_session_ids:
            errors.append(f"event[{eid}]: unknown session_id {sid!r}")
        if not str(row["source_stop_id"]).strip() or not str(row["source_route_id"]).strip():
            errors.append(f"event[{eid}]: source_stop_id and source_route_id are required")
        if str(row["source_namespace"]) not in ALLOWED_SOURCE_NAMESPACES:
            errors.append(f"event[{eid}]: invalid source_namespace {row['source_namespace']!r}")
        if str(row["provenance"]) not in ALLOWED_PROVENANCE:
            errors.append(f"event[{eid}]: invalid provenance {row['provenance']!r}")

        try:
            a_ts = _parse_ist_timestamp(row["arrival_timestamp"], "arrival_timestamp")
            d_ts = _parse_ist_timestamp(row["departure_timestamp"], "departure_timestamp")
            if d_ts < a_ts:
                errors.append(f"event[{eid}]: departure_timestamp < arrival_timestamp")
        except ValueError as exc:
            errors.append(f"event[{eid}]: {exc}")

        try:
            b_cnt = _is_non_neg_int(row["boardings"], allow_null=False)
            a_cnt = _is_non_neg_int(row["alightings"], allow_null=False)
            load_before = _is_non_neg_int(row["onboard_load_before"], allow_null=True)
            load_after = _is_non_neg_int(row["onboard_load_after"], allow_null=True)
            if load_before is not None and load_after is not None:
                expected_after = load_before - a_cnt + b_cnt
                if load_after != expected_after:
                    errors.append(
                        f"event[{eid}]: load conservation mismatch: onboard_load_after={load_after} != "
                        f"before({load_before}) - alightings({a_cnt}) + boardings({b_cnt}) = {expected_after}"
                    )
        except ValueError as exc:
            errors.append(f"event[{eid}]: {exc}")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "counts": {
            "sessions": int(len(sessions_df)),
            "stop_interval_observations": int(len(intervals_df)),
            "vehicle_stop_events": int(len(events_df)),
        },
    }


def export_schema_and_templates(target_dir: Path = SCHEMA_DIR) -> Path:
    """Write observation_schema.json and header-only CSV templates (no real/fake rows)."""
    target_dir.mkdir(parents=True, exist_ok=True)

    schema_doc = {
        "schema_version": "1.0.0",
        "timezone": "Asia/Kolkata",
        "interval_boundary_semantics": "start-inclusive, end-exclusive [interval_start, interval_end), exact duration 15 minutes",
        "provenance_values": sorted(ALLOWED_PROVENANCE),
        "observation_status_values": sorted(ALLOWED_OBSERVATION_STATUS),
        "entities": {
            "observation_sessions": {"columns": SESSION_COLUMNS},
            "stop_interval_observations": {"columns": STOP_INTERVAL_COLUMNS},
            "vehicle_stop_events": {
                "columns": VEHICLE_EVENT_COLUMNS,
                "nullable_columns": ["trip_id", "vehicle_id", "onboard_load_before", "onboard_load_after"],
            },
        },
        "privacy_policy": "Aggregate counts only; pseudonymous observer_code (OBS-*); no passenger PII, phone, ticket, photo, or video.",
    }
    (target_dir / "observation_schema.json").write_text(json.dumps(schema_doc, indent=2), encoding="utf-8")

    pd.DataFrame(columns=SESSION_COLUMNS).to_csv(target_dir / "observation_session_template.csv", index=False)
    pd.DataFrame(columns=STOP_INTERVAL_COLUMNS).to_csv(target_dir / "stop_interval_template.csv", index=False)
    pd.DataFrame(columns=VEHICLE_EVENT_COLUMNS).to_csv(target_dir / "vehicle_stop_events_template.csv", index=False)
    return target_dir


if __name__ == "__main__":
    out = export_schema_and_templates()
    print(f"Exported Day 10 schema and header-only templates to: {out}")
