"""
Day 10 Tests — Real Passenger Observation Schema, Privacy & Validation Rules.

All test fixtures are strictly in-memory and explicitly labelled SIMULATED.
They are never exported as real observations.
"""

import json
import pandas as pd

from backend.ml.preprocessing.observation_schema import (
    SCHEMA_DIR,
    validate_observation_dataset,
)


def _valid_simulated_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    sessions = pd.DataFrame(
        [
            {
                "session_id": "SIM-SESS-001",
                "observation_date": "2026-12-01",
                "session_start": "2026-12-01T08:00:00+05:30",
                "session_end": "2026-12-01T09:00:00+05:30",
                "observer_code": "OBS-TEST-01",
                "collection_method": "AUDIT_TEST_FIXTURE",
                "protocol_version": "1.0.0",
                "observation_status": "DRAFT",
                "provenance": "SIMULATED",
            }
        ]
    )
    intervals = pd.DataFrame(
        [
            {
                "observation_id": "SIM-OBS-001",
                "session_id": "SIM-SESS-001",
                "source_namespace": "COMMUNITY_GTFS_UNVERIFIED",
                "source_stop_id": "lucknow-TEST-STOP",
                "interval_start": "2026-12-01T08:00:00+05:30",
                "interval_end": "2026-12-01T08:15:00+05:30",
                "queue_start": 4,
                "passenger_arrivals": 10,
                "boardings_total": 8,
                "passenger_departures_from_queue": 1,
                "queue_end": 5,
                "measurement_method": "AUDIT_TEST_FIXTURE",
                "provenance": "SIMULATED",
            },
            {
                "observation_id": "SIM-OBS-002",
                "session_id": "SIM-SESS-001",
                "source_namespace": "COMMUNITY_GTFS_UNVERIFIED",
                "source_stop_id": "lucknow-TEST-STOP",
                "interval_start": "2026-12-01T08:15:00+05:30",
                "interval_end": "2026-12-01T08:30:00+05:30",
                "queue_start": 5,
                "passenger_arrivals": 6,
                "boardings_total": 7,
                "passenger_departures_from_queue": 0,
                "queue_end": 4,
                "measurement_method": "AUDIT_TEST_FIXTURE",
                "provenance": "SIMULATED",
            },
        ]
    )
    events = pd.DataFrame(
        [
            {
                "event_id": "SIM-EVT-001",
                "session_id": "SIM-SESS-001",
                "source_namespace": "COMMUNITY_GTFS_UNVERIFIED",
                "source_stop_id": "lucknow-TEST-STOP",
                "source_route_id": "lucknow-XdDTCAHP",
                "raw_direction_id": "0",
                "trip_id": None,
                "vehicle_id": None,
                "arrival_timestamp": "2026-12-01T08:07:00+05:30",
                "departure_timestamp": "2026-12-01T08:08:00+05:30",
                "boardings": 8,
                "alightings": 3,
                "onboard_load_before": None,
                "onboard_load_after": None,
                "measurement_method": "AUDIT_TEST_FIXTURE",
                "provenance": "SIMULATED",
            }
        ]
    )
    return sessions, intervals, events


def test_day10_schema_files_and_header_only_templates_exist():
    for fname in (
        "observation_schema.json",
        "observation_data_dictionary.md",
        "collection_protocol.md",
        "observation_session_template.csv",
        "stop_interval_template.csv",
        "vehicle_stop_events_template.csv",
    ):
        p = SCHEMA_DIR / fname
        assert p.exists() and p.stat().st_size > 0, f"Missing Day 10 file: {p}"

    for csv_name in (
        "observation_session_template.csv",
        "stop_interval_template.csv",
        "vehicle_stop_events_template.csv",
    ):
        df = pd.read_csv(SCHEMA_DIR / csv_name)
        assert len(df) == 0, f"Template {csv_name} must be header-only (0 rows)"

    schema = json.loads((SCHEMA_DIR / "observation_schema.json").read_text(encoding="utf-8"))
    assert schema["timezone"] == "Asia/Kolkata"


def test_day10_valid_simulated_records_pass():
    s, i, e = _valid_simulated_tables()
    res = validate_observation_dataset(s, i, e)
    assert res["valid"] is True, res["errors"]


def test_day10_rejects_naive_timestamp_and_bad_duration_and_overlap():
    s, i, e = _valid_simulated_tables()
    i_naive = i.copy()
    i_naive.loc[0, "interval_start"] = "2026-12-01T08:00:00"  # missing +05:30
    res = validate_observation_dataset(s, i_naive, e)
    assert res["valid"] is False

    i_dur = i.copy()
    i_dur.loc[0, "interval_end"] = "2026-12-01T08:20:00+05:30"  # 20 min + overlap
    res2 = validate_observation_dataset(s, i_dur, e)
    assert res2["valid"] is False


def test_day10_rejects_queue_balance_negative_and_load_mismatch():
    s, i, e = _valid_simulated_tables()
    i_bad_q = i.copy()
    i_bad_q.loc[0, "queue_end"] = 99
    assert validate_observation_dataset(s, i_bad_q, e)["valid"] is False

    e_neg = e.copy()
    e_neg.loc[0, "boardings"] = -1
    assert validate_observation_dataset(s, i, e_neg)["valid"] is False

    e_load = e.copy()
    e_load.loc[0, "onboard_load_before"] = 20
    e_load.loc[0, "onboard_load_after"] = 30  # expected 20 - 3 + 8 = 25
    assert validate_observation_dataset(s, i, e_load)["valid"] is False


def test_day10_rejects_pii_and_non_pseudonymous_observer():
    s, i, e = _valid_simulated_tables()
    s_pii = s.copy()
    s_pii["phone_number"] = "9999999999"
    assert validate_observation_dataset(s_pii, i, e)["valid"] is False

    s_obs = s.copy()
    s_obs.loc[0, "observer_code"] = "AbhayTiwari"
    assert validate_observation_dataset(s_obs, i, e)["valid"] is False
