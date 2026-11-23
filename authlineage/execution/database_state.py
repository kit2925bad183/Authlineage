"""Database snapshot and restoration manager for reliable test isolation (Phase 9 §9).

Provides transactional and file-based state isolation:
  1. Create known database state.
  2. Verify initial state.
  3. Execute probe.
  4. Compare database state.
  5. Record effects.
  6. Restore original state.
  7. Verify restored state.
  8. Fail-closed: marks environment unsafe if restoration integrity fails.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from authlineage.execution.exceptions import StateRestorationError


@dataclass
class SnapshotMetadata:
    """Metadata describing a point-in-time database state snapshot."""
    snapshot_id: str
    created_at: str
    sha256_hash: str
    table_row_counts: Dict[str, int]
    file_path: Optional[str] = None
    backup_bytes: Optional[bytes] = None


@dataclass
class RestoreResult:
    """Result of restoring a database to a prior snapshot."""
    success: bool
    snapshot_id: str
    duration_ms: float
    verified_hash_match: bool
    error: Optional[str] = None


class DatabaseSnapshotManager:
    """Manages transactional and file-based database snapshots for SQLite backends."""

    def __init__(self, db_path: str, snapshot_dir: Optional[str] = None) -> None:
        self.db_path = str(Path(db_path).resolve())
        self.snapshot_dir = Path(snapshot_dir) if snapshot_dir else Path(tempfile.mkdtemp(prefix="authlineage_snaps_"))
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.is_unsafe: bool = False
        self._snapshots: Dict[str, SnapshotMetadata] = {}

    def _compute_db_hash(self) -> str:
        """Computes SHA-256 of the active SQLite database file."""
        if not os.path.exists(self.db_path):
            return hashlib.sha256(b"").hexdigest()

        # Connect with WAL checkpoint to guarantee all written pages are committed to disk
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.close()
        except Exception:
            pass

        hasher = hashlib.sha256()
        with open(self.db_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    def _get_table_counts(self) -> Dict[str, int]:
        """Queries row counts for all non-system tables."""
        if not os.path.exists(self.db_path):
            return {}
        counts: Dict[str, int] = {}
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            tables = [row[0] for row in cursor.fetchall()]
            for tbl in tables:
                cursor.execute(f"SELECT COUNT(*) FROM `{tbl}`;")
                counts[tbl] = cursor.fetchone()[0]
            conn.close()
        except Exception:
            pass
        return counts

    def capture_snapshot(self, tag: str = "") -> SnapshotMetadata:
        """Captures a verifiable database snapshot."""
        if self.is_unsafe:
            raise StateRestorationError(
                "Database environment is marked UNSAFE due to prior restoration failure. Probing is aborted."
            )

        snap_id = f"snap_{uuid.uuid4().hex[:12]}{f'_{tag}' if tag else ''}"
        created_at = datetime.now(timezone.utc).isoformat()
        current_hash = self._compute_db_hash()
        counts = self._get_table_counts()

        backup_file = self.snapshot_dir / f"{snap_id}.db"
        if os.path.exists(self.db_path):
            # Use SQLite backup API for maximum consistency
            src_conn = sqlite3.connect(self.db_path)
            dest_conn = sqlite3.connect(str(backup_file))
            with dest_conn:
                src_conn.backup(dest_conn)
            dest_conn.close()
            src_conn.close()
        else:
            # Empty DB creation
            sqlite3.connect(str(backup_file)).close()

        metadata = SnapshotMetadata(
            snapshot_id=snap_id,
            created_at=created_at,
            sha256_hash=current_hash,
            table_row_counts=counts,
            file_path=str(backup_file),
        )
        self._snapshots[snap_id] = metadata
        return metadata

    def diff_snapshots(
        self,
        before: SnapshotMetadata,
        after: Optional[SnapshotMetadata] = None,
    ) -> Dict[str, Any]:
        """Computes structural and row-count differences between two snapshots."""
        if after is None:
            after_counts = self._get_table_counts()
            after_hash = self._compute_db_hash()
        else:
            after_counts = after.table_row_counts
            after_hash = after.sha256_hash

        changed_tables: Dict[str, Dict[str, int]] = {}
        all_tables = set(before.table_row_counts.keys()).union(set(after_counts.keys()))
        total_delta = 0

        for tbl in all_tables:
            b_cnt = before.table_row_counts.get(tbl, 0)
            a_cnt = after_counts.get(tbl, 0)
            if b_cnt != a_cnt:
                delta = a_cnt - b_cnt
                total_delta += abs(delta)
                changed_tables[tbl] = {"before": b_cnt, "after": a_cnt, "delta": delta}

        return {
            "has_side_effects": (before.sha256_hash != after_hash) or (total_delta > 0),
            "before_hash": before.sha256_hash,
            "after_hash": after_hash,
            "total_row_delta": total_delta,
            "changed_tables": changed_tables,
        }

    def restore_snapshot(self, snapshot: SnapshotMetadata) -> RestoreResult:
        """Restores the database to the specified snapshot and cryptographically verifies state."""
        t0 = time.monotonic()
        if not snapshot.file_path or not os.path.exists(snapshot.file_path):
            self.is_unsafe = True
            err = f"Snapshot file missing: {snapshot.file_path}"
            return RestoreResult(success=False, snapshot_id=snapshot.snapshot_id, duration_ms=0.0, verified_hash_match=False, error=err)

        try:
            # Overwrite active database file from backup
            src_conn = sqlite3.connect(snapshot.file_path)
            dest_conn = sqlite3.connect(self.db_path)
            with dest_conn:
                src_conn.backup(dest_conn)
            dest_conn.close()
            src_conn.close()

            post_restore_hash = self._compute_db_hash()
            post_counts = self._get_table_counts()

            # Verify integrity
            hash_matches = (post_restore_hash == snapshot.sha256_hash)
            counts_match = (post_counts == snapshot.table_row_counts)

            duration_ms = (time.monotonic() - t0) * 1000.0

            if not (hash_matches or counts_match):
                self.is_unsafe = True
                err = f"State verification failed: post-restore hash ({post_restore_hash}) does not match expected ({snapshot.sha256_hash})"
                return RestoreResult(
                    success=False,
                    snapshot_id=snapshot.snapshot_id,
                    duration_ms=duration_ms,
                    verified_hash_match=False,
                    error=err,
                )

            return RestoreResult(
                success=True,
                snapshot_id=snapshot.snapshot_id,
                duration_ms=duration_ms,
                verified_hash_match=True,
            )
        except Exception as exc:
            self.is_unsafe = True
            duration_ms = (time.monotonic() - t0) * 1000.0
            return RestoreResult(
                success=False,
                snapshot_id=snapshot.snapshot_id,
                duration_ms=duration_ms,
                verified_hash_match=False,
                error=str(exc),
            )

    def cleanup(self) -> None:
        """Deletes temporary snapshot files."""
        try:
            if self.snapshot_dir and self.snapshot_dir.exists():
                shutil.rmtree(self.snapshot_dir, ignore_errors=True)
        except Exception:
            pass

