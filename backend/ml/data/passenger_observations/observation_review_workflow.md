# Rathniti AI — Passenger Observation Review Workflow

## 1. Status vs Provenance
- **`observation_status`**: `DRAFT` -> `SUBMITTED` -> `UNDER_REVIEW` -> `ACCEPTED` or `REJECTED`.
- **`provenance`**: Remains `UNVERIFIED` in `staging/` until an authorized reviewer (`REV-*` or `OBS-*`) marks the batch `ACCEPTED`, which promotes copies to `verified/` with `provenance = MANUAL_VERIFIED`.
- **`SIMULATED` Guardrail**: Test fixtures (`provenance = SIMULATED`) can never be promoted to `MANUAL_VERIFIED`.

## 2. Executing a Review Action (Python)
```powershell
.venv\Scripts\python.exe -c "
from backend.ml.preprocessing.ingest_observations import review_observation_batch
res = review_observation_batch(
    batch_id='BATCH-YYYYMMDD-HHMMSS-XXXXXXXX',
    new_status='ACCEPTED',
    reviewer_code='REV-001',
    review_notes='Verified tally sheet and queue conservation.'
)
print(res['status'])
"
```
Every review records `reviewer_code` (pseudonymous), `reviewed_at` (`Asia/Kolkata`), `decision`, and `notes` in `manifests/<batch_id>_manifest.json`.
