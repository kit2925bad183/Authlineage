# AUTHLINEAGE — BACKUP & DISASTER RECOVERY SPECIFICATION
## Online Hot Backups, Checksum Verification, Isolated Restoration & Disaster Recovery Testing
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Backup Automation, Recovery Verification & DR Verification  

---

## 1. BACKUP METHODOLOGY

AuthLineage implements non-blocking point-in-time database snapshots via [`authlineage/storage/backup.py`](file:///c:/AUTHLINEAGE.APP/authlineage/storage/backup.py):

1. **SQLite Hot Backup API:** Utilizes `sqlite3.Connection.backup()` with paginated transfers (`pages=100`), allowing active background workers and web handlers to read and write without table locking.
2. **Cryptographic Checksumming:** Immediately after snapshot generation, a SHA-256 checksum is calculated across the raw backup archive.
3. **Sidecar Provenance Metadata:** Written alongside the backup file (`.db.meta.json`):
   ```json
   {
     "timestamp": "2026-11-26T06:45:00+00:00",
     "source_db": "C:\\AUTHLINEAGE.APP\\authlineage.db",
     "backup_path": "C:\\AUTHLINEAGE.APP\\backups\\authlineage_backup_20261126_064500.db",
     "file_size_bytes": 1691648,
     "sha256_checksum": "082da05dee0cf3b51ff9c27b02027e6f6a8e79a79c695c44f84798b9f06abb8c",
     "backup_engine": "sqlite_online_backup_v1"
   }
   ```

---

## 2. INTEGRITY VERIFICATION (`verify_backup`)

Before any restoration or deployment upgrade, the backup archive is validated:
1. **Sidecar Checksum Match:** Computes current SHA-256 and asserts equality with recorded metadata.
2. **SQLite Integrity Check:** Opens a read-only connection to the snapshot and runs `PRAGMA integrity_check;`. Returns `ok` if zero corruption exists.
3. **Table Count Audit:** Asserts all relational tables ($\ge 32$) are populated.

---

## 3. AUTOMATED DISASTER RECOVERY CYCLE (`run_disaster_recovery_cycle`)

AuthLineage provides an automated end-to-end verification routine that proves disaster recovery readiness without impacting production data:
1. Creates a hot backup into an isolated temporary directory.
2. Verifies cryptographic checksums and internal SQLite page structure.
3. Restores the database into an isolated target file.
4. Queries the restored database to confirm exact table counts and data parity.
5. Returns a structured verification report exposed via `POST /api/v1/system/backups/dr-test`.

---

## 4. COMMAND-LINE PROCEDURES

```bash
# 1. Create a hot backup
python -m authlineage.storage.backup --backup

# 2. Verify an existing backup
python -m authlineage.storage.backup --verify backups/authlineage_backup_20261126_064500.db

# 3. Restore database from backup
python -m authlineage.storage.backup --restore backups/authlineage_backup_20261126_064500.db
```
