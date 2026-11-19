# Rathniti AI &mdash; Data Retention Policy

## 1. Principles & Objectives
Rathniti AI adheres to the principle of storage limitation and data minimization under the Indian Digital Personal Data Protection Act (DPDP Act 2023) and municipal transit best practices:
1. Retain operational telemetry only as long as required for headway calculation and dispatch analysis.
2. Maintain high-resolution real-time breadcrumbs for immediate operations, compressing historical records into hourly corridor aggregates over time.
3. Store zero Personally Identifiable Information (PII).

---

## 2. Retention Schedules by Table

| Table Name | Description | Retention Period | Pruning / Archival Strategy |
| :--- | :--- | :--- | :--- |
| `vehicles` | Current live position and state of each vehicle | Live overwrite | Continuous upsert; records status `STALE_DATA` if inactive >120s |
| `vehicle_location_history` | High-frequency GPS breadcrumbs (coordinates, speed) | 30 days | Purge raw breadcrumbs older than 30 days via daily cron task |
| `routes` & `stops` | Official static route geometry and stop sequences | Permanent / Until revised | Maintained with versioning flags |
| `timetables` | Scheduled departure times (LCTSL portal) | Permanent / Until schedule update | Superseded on official LCTSL schedule revision |
| `eta_observations` | Predicted vs observed arrival checkpoints | 90 days | Aggregated into monthly accuracy reports; raw entries purged after 90 days |
| `demand_surveys` | Anonymous passenger boarding and alighting counts | 365 days | Rolled up into seasonal hourly demand profiles |
| `chalo_vehicle_mappings` | External-to-internal fleet asset identifiers | Duration of pilot | Maintained active while bus is deployed on corridor |

---

## 3. Automated Pruning Procedure

A maintenance script runs daily at 03:00 IST:

```python
# Automated retention cleanup (executed nightly)
import sqlite3
from datetime import datetime, timezone, timedelta

def prune_expired_records(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cutoff_30d = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    cutoff_90d = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()

    # Prune historical breadcrumbs older than 30 days
    cur.execute("DELETE FROM vehicle_location_history WHERE recorded_at < ?", (cutoff_30d,))

    # Prune ETA calibration raw checkpoints older than 90 days
    cur.execute("DELETE FROM eta_observations WHERE observed_arrival_timestamp < ?", (cutoff_90d,))

    conn.commit()
    conn.execute("VACUUM")
    conn.close()
```
