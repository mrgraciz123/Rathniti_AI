# Rathniti AI — Passenger Observation CSV Ingestion Guide

## 1. Prerequisites
- Prepare three CSV files matching the Day 10 header-only templates in `backend/ml/data/observation_schema/`:
  - `observation_session_template.csv`
  - `stop_interval_template.csv`
  - `vehicle_stop_events_template.csv`
- Incoming real observations must set `provenance = UNVERIFIED` and `observation_status = SUBMITTED` (never pre-claim `MANUAL_VERIFIED`).
- All timestamps must use ISO-8601 with `Asia/Kolkata` (`+05:30`) offset.

## 2. Exact Windows PowerShell Ingestion Commands

### Partial Coverage Session (default, safest for pilot)
```powershell
.venv\Scripts\python.exe -m backend.ml.preprocessing.ingest_observations `
  --sessions path\to\sessions.csv `
  --intervals path\to\intervals.csv `
  --events path\to\events.csv
```

### Complete Coverage Session (enables full queue-vs-vehicle reconciliation)
```powershell
.venv\Scripts\python.exe -m backend.ml.preprocessing.ingest_observations `
  --sessions path\to\sessions.csv `
  --intervals path\to\intervals.csv `
  --events path\to\events.csv `
  --coverage-complete
```

## 3. Staging Layout (`backend/ml/data/passenger_observations/`)
- `raw/<batch_id>/`: Immutable copies of original CSVs + SHA-256 hashes.
- `staging/<batch_id>/`: Validated `UNVERIFIED` batches awaiting human review.
- `verified/<batch_id>/`: Promoted `MANUAL_VERIFIED` batches (only after `ACCEPTED` review).
- `rejected/<batch_id>/`: Quarantined batches with `errors.json`.
- `manifests/<batch_id>_manifest.json` + `ingestion_index.json`: Audit trail and idempotency index.
