# Rathniti AI &mdash; Backup and Disaster Recovery Plan

## 1. Resilience & Recovery Objectives

- **Recovery Point Objective (RPO):** Maximum 1 hour of telemetry loss.
- **Recovery Time Objective (RTO):** Service restorable within 15 minutes of hardware failure.
- **Zero-Budget Tooling:** Leverages native SQLite online backup API (`sqlite3_backup`) and off-site cloud storage sync.

---

## 2. Backup Strategy

SQLite databases in Write-Ahead Logging (WAL) mode can be backed up hot without pausing incoming telemetry streams or locking active transactions.

### Hourly Hot Snapshot

```bash
#!/bin/bash
# Hourly hot backup script: /opt/rathniti/scripts/backup.sh
BACKUP_DIR="/var/backups/rathniti"
DB_SRC="/opt/rathniti/backend/rathniti.db"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
TARGET_FILE="${BACKUP_DIR}/rathniti_${TIMESTAMP}.db"

mkdir -p "$BACKUP_DIR"

# Native online backup using SQLite CLI (safe during concurrent writes)
sqlite3 "$DB_SRC" ".backup '$TARGET_FILE'"

# Compress snapshot
gzip "$TARGET_FILE"

# Keep last 72 hourly snapshots locally
find "$BACKUP_DIR" -name "rathniti_*.db.gz" -mtime +3 -delete
```

---

## 3. Disaster Recovery Procedure

### Scenario: Local Host Storage Failure

1. **Deploy Fresh Host:** Provision standard Ubuntu 22.04 LTS instance with Python 3.12 and Node.js 20+.
2. **Clone Application Repository:**
   ```bash
   git clone https://github.com/mrgraciz123/Rathniti_AI.git /opt/rathniti
   cd /opt/rathniti
   python3 -m venv .venv
   .venv/bin/pip install -r backend/requirements.txt
   ```
3. **Restore Database Snapshot:**
   ```bash
   gunzip -c /var/backups/rathniti/latest.db.gz > /opt/rathniti/backend/rathniti.db
   ```
4. **Deploy Environment Secrets:**
   ```bash
   cp /secure/vault/.env /opt/rathniti/.env
   ```
5. **Start Systemd Service:**
   ```bash
   sudo systemctl restart rathniti.service
   ```
6. **Verify Service Health:**
   ```bash
   curl -s http://127.0.0.1:8000/api/health | jq .
   ```
