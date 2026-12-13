# Rathniti AI — Ingestion Error Reference

| Error Category | Trigger Condition | Pipeline Action |
|---|---|---|
| Missing / Extra Headers | Required columns missing from session, interval, or event CSV | Quarantined to `rejected/<batch_id>/` |
| PII / Privacy Violation | Forbidden column (`passenger_name`, `phone_number`, `ticket_id`, `photo_url`, etc.) or non-pseudonymous `observer_code` | Quarantined |
| Timestamp / Timezone Error | Non-ISO-8601, naive timestamp, or offset != `+05:30` (`Asia/Kolkata`) | Quarantined |
| Interval Duration / Overlap | Duration != 15 min or overlapping `[start, end)` within same `(session_id, source_stop_id)` | Quarantined |
| Session Window Mismatch | Interval falls outside parent `[session_start, session_end]` or references unknown `session_id` | Quarantined |
| Queue Balance Failure | `queue_end != queue_start + passenger_arrivals - boardings_total - passenger_departures_from_queue` | Quarantined |
| Occupancy Conservation Failure | Both `onboard_load_before` and `after` present, and `after != before - alightings + boardings` | Quarantined |
| Pre-Claimed Verification | Raw CSV contains `provenance == 'MANUAL_VERIFIED'` prior to review | Quarantined |
| Duplicate Batch Hash | Exact 3-file SHA-256 already in `ingestion_index.json` | Skipped (`DUPLICATE_BATCH_SKIPPED`, idempotent) |
| Duplicate Record IDs | `session_id`, `observation_id`, or `event_id` already ingested in another batch | Quarantined |
| Partial Coverage | `coverage_complete=False` during cross-entity reconciliation | Staged with `reconciliation_status = INCOMPLETE` (not failed) |
