# AUTHLINEAGE — DATABASE SNAPSHOT AND RESTORE SUBSYSTEM (PHASE 9 §9)
## State Isolation, Cryptographic Verification, Differential Effect Analysis & Fail-Closed Safety

### 1. State Isolation Protocol

To guarantee that destructive or mutative authorization probes do not contaminate subsequent tests, `DatabaseSnapshotManager` (`authlineage/execution/database_state.py`) enforces an 8-step isolation lifecycle on every probe:

```text
[1. Pre-Probe State]
         |
         v
[2. Capture Snapshot] ---------> Computes SHA-256 of SQLite pages & table row counts
         |
         v
[3. Verify Initial State] -----> Validates DB integrity
         |
         v
[4. Dispatch Probe] -----------> Sends HTTP request (POST / PUT / DELETE)
         |
         v
[5. Diff Snapshots] -----------> Analyzes table deltas & record changes (Oracle input)
         |
         v
[6. Restore Snapshot] ---------> Overwrites database file using SQLite Backup API
         |
         v
[7. Verify Restored State] ----> Verifies post-restore SHA-256 matches pre-probe digest
         |
         +---- [Match] --------> Returns success, proceeds to next probe
         |
         +---- [Mismatch] -----> MARKS ENVIRONMENT UNSAFE (HALTS ALL FUTURE PROBING)
```

---

### 2. Cryptographic Integrity & Verification

1. **WAL Checkpointing**: Before reading raw bytes, `DatabaseSnapshotManager` issues `PRAGMA wal_checkpoint(TRUNCATE)` to flush all dirty memory pages to disk.
2. **Deterministic Hashing**: SHA-256 digests are computed across all 64KB blocks of the SQLite database file.
3. **Table Row Counts**: In addition to file-level hashing, SQL table row counts are queried from `sqlite_master` to ensure logical data structure alignment.
4. **Fail-Closed Lockdown**: If a restoration fails or produces a hash mismatch, `self.is_unsafe = True` is permanently latched, raising `StateRestorationError` on any subsequent probe attempt to prevent invalid experimental claims.

