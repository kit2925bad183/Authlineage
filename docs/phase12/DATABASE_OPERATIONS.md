# AUTHLINEAGE — DATABASE OPERATIONS, MIGRATIONS & BACKUP/RESTORE
**Point-in-Time Hot Backups, Schema Migrations & Disaster Recovery**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. PERSISTENCE ARCHITECTURE

AuthLineage uses SQLite with Write-Ahead Logging (`PRAGMA journal_mode = WAL`) and strict foreign key integrity (`PRAGMA foreign_keys = ON`).

WAL mode permits concurrent readers alongside non-blocking background writers, providing high concurrency for simultaneous UI browsing and background release analysis.

---

## 2. SCHEMA MIGRATIONS

All schema updates are tracked in the `schema_migrations` table:

```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
```

### Applied Version History
- **Version 1 (`initial_schema`):** Core models (`projects`, `releases`, `routes`, `analyses`, `findings`, `audit_logs`).
- **Version 2 (`phase7_benchmarks_and_localization`):** Triage storage (`triage_runs`, `triage_evidence`), bisection storage (`localization_runs`, `release_observations`), benchmark dataset and runs.
- **Version 3 (`phase12_production_readiness`):** Workspaces (`workspaces`, `workspace_members`), API keys (`api_keys`), background jobs (`jobs`), notifications (`notifications`), finding comments (`finding_comments`), finding audit trail (`finding_audit_logs`).

---

## 3. HOT ONLINE BACKUP ENGINE

AuthLineage leverages SQLite's online backup API (`sqlite3.Connection.backup`), which copies database pages incrementally without locking active transactions or requiring server shutdown.

### Checksum & Sidecar Verification
Every backup generates two artifacts:
1. `authlineage_backup_YYYYMMDD_HHMMSS.db`: The binary database backup.
2. `authlineage_backup_YYYYMMDD_HHMMSS.db.meta.json`: A cryptographically bound sidecar containing:
   - Creation timestamp (ISO 8601 UTC).
   - Source database path.
   - File size in bytes.
   - SHA-256 checksum of the backup file.

---

## 4. CLI OPERATIONS GUIDE

### 4.1 Creating a Hot Backup
```bash
python -m authlineage.storage.backup --backup
```
*Output:*
```
Backup created: C:\AUTHLINEAGE.APP\backups\authlineage_backup_20261124_103000.db
```

### 4.2 Verifying Backup Integrity
```bash
python -m authlineage.storage.backup --verify backups/authlineage_backup_20261124_103000.db
```
*Output:*
```json
{
  "valid": true,
  "integrity_check": "ok",
  "meta_checksum_match": true,
  "tables_count": 16,
  "sha256_checksum": "a8f3b...e71c",
  "file_size_bytes": 1048576
}
```

### 4.3 Restoring from Backup
```bash
python -m authlineage.storage.backup --restore backups/authlineage_backup_20261124_103000.db
```

---

## 5. RECOVERY TIME & POINT OBJECTIVES (RTO & RPO)
- **Target RTO (Recovery Time Objective):** $< 30$ seconds (copying clean SQLite file and restarting WSGI server).
- **Target RPO (Recovery Point Objective):** $< 1$ hour with automated cron backup execution.

