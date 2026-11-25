# M1.5 database migration and recovery plan

## Reviewed storage layout

- The operational SQLite file remains the source of current fleet state and GPS history. The existing `vehicle_location_history` table is retained unchanged; its rows lack provider/event IDs and ingestion timestamps, so existing rows are not relabeled or copied into the new table.
- `gps_provider_events` is an additive append-only table. Its unique `(provider_id, provider_event_id)` key prevents a provider event from being stored twice. The ingestion transaction writes this row and updates the current vehicle row together. A failed commit rolls back both.
- The separate provider-state SQLite ledger retains lifecycle state, event claims, activity timestamps, and redacted provider audit events. It stores no credentials or raw request bodies. Claims expire after 15 minutes if a process crashes before completing the operational transaction; the operational GPS table remains the authoritative deduplication constraint.
- SQLite's `create_all` creates the new table/indexes without altering old tables, backfilling records, or deleting data. This is a schema extension, not a conversion of the existing database. Back up both operational and provider-state files before deploying the schema extension.

## SQLite suitability and PostgreSQL/PostGIS decision

SQLite remains suitable for the local, single-host prototype and its current low-volume provider contract tests. SQLite serializes writers, so sustained concurrent telemetry ingestion or multi-host workers may become a bottleneck. Keep it until an authorized provider cadence, measured write volume, deployment topology, backup service, and operational owner are known.

Provider revocation is reloaded from the shared state file at authentication and immediately before ingestion, and same-process revocation is serialized with an in-flight commit. A revocation from another process can still race after that final state check; deployment requiring strict cross-process revocation ordering needs a shared transactional provider/ingestion store or equivalent coordination before running multiple workers.

Reassess PostgreSQL when measured concurrent writes or multi-instance deployment require it. Add PostGIS only if measured spatial query workloads need spatial indexes or database-side geometry operations; GPS point persistence alone does not require it. Do not migrate until provider contracts, retention, availability targets, hosting, restore time, and downtime are agreed.

## Backup and integrity checks

Stop provider ingestion for a consistent cross-file snapshot. Use `backend.storage_maintenance.backup_sqlite_database(source, destination)` for each configured SQLite file; it refuses to overwrite an existing backup and runs `PRAGMA integrity_check`. Use `sqlite_storage_report(path)` for file size and integrity status. Store backups outside the repository with restrictive file permissions.

Restore into a new path with `restore_sqlite_backup(backup, new_path)`, verify integrity and record counts, then point a stopped test instance at the restored paths. Never restore over an active database. Keep the original files untouched until the restored copy has passed checks.

## Rollback

1. Stop ingestion and preserve a copy of both current database files.
2. Roll application code back to the prior version and point it at a verified backup if necessary.
3. The added GPS table may remain unused by older code; keeping it is the safe rollback. Do not drop it as part of routine rollback.
4. If removal is later required, first export and verify all accepted GPS rows, take another backup, confirm no deployed version reads the table, then drop only `gps_provider_events` and its index in a separately reviewed change. Existing `vehicles`, `vehicle_location_history`, and provider-state tables are unaffected.

## Retention and monitoring

GPS location data is sensitive. No automatic deletion runs by default. Set `RATHNITI_GPS_RETENTION_DAYS` only after the data owner approves purpose, retention period, and legal requirements; the helper validates a positive whole number, but a scheduled deletion job remains intentionally unconfigured. Before any retention job, archive the affected records and preserve replay IDs independently so an expired event cannot be re-ingested as new.

Monitor both database file sizes, backup age, `PRAGMA integrity_check`, storage free space, provider success/failure timestamps, and rejected-event counts. Alert thresholds and backup cadence must be selected for the eventual host; the local prototype does not claim an SLA or automated off-device backup.
