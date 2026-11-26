"""Database Backup, Restoration & Integrity Verification Utility for AuthLineage.

Uses SQLite's online backup API to perform safe, hot, point-in-time backups without
locking writers or disrupting active background jobs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from authlineage.storage.db import DB_FILE, Database, db

logger = logging.getLogger("authlineage.backup")
BACKUPS_DIR = DB_FILE.parent / "backups"


def _compute_sha256(path: Path) -> str:
    """Compute SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def backup_database(
    dest_path: Optional[str | Path] = None,
    source_db: Optional[Database] = None,
) -> Path:
    """Perform a live hot backup of SQLite database using sqlite3.Connection.backup."""
    d = source_db or db
    source_conn = d.get_connection()

    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    if dest_path:
        target_path = Path(dest_path)
    else:
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        target_path = BACKUPS_DIR / f"authlineage_backup_{timestamp_str}.db"

    target_path.parent.mkdir(parents=True, exist_ok=True)

    # Use online backup API
    target_conn = sqlite3.connect(str(target_path))
    try:
        with target_conn:
            source_conn.backup(target_conn, pages=100)
    finally:
        target_conn.close()

    # Checksum and sidecar metadata
    sha256 = _compute_sha256(target_path)
    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_db": str(d.db_path),
        "backup_path": str(target_path),
        "file_size_bytes": target_path.stat().st_size,
        "sha256_checksum": sha256,
        "backup_engine": "sqlite_online_backup_v1",
    }
    meta_path = target_path.with_suffix(".db.meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    logger.info(f"Database backed up to {target_path} (SHA-256: {sha256})")
    return target_path


def verify_backup(backup_path: str | Path) -> Dict[str, Any]:
    """Verify integrity of a backup file using SQLite PRAGMA integrity_check and checksum."""
    bp = Path(backup_path)
    if not bp.exists():
        raise FileNotFoundError(f"Backup file not found: {bp}")

    sha256 = _compute_sha256(bp)

    # Validate against sidecar if present
    meta_path = bp.with_suffix(".db.meta.json")
    meta_match = True
    if meta_path.exists():
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            if meta.get("sha256_checksum") != sha256:
                meta_match = False
        except Exception:
            pass

    # PRAGMA integrity_check
    conn = sqlite3.connect(str(bp))
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA integrity_check;")
        integrity_res = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
        tables_count = cur.fetchone()[0]
    finally:
        conn.close()

    is_valid = (integrity_res.lower() == "ok") and meta_match
    return {
        "valid": is_valid,
        "integrity_check": integrity_res,
        "meta_checksum_match": meta_match,
        "tables_count": tables_count,
        "sha256_checksum": sha256,
        "file_size_bytes": bp.stat().st_size,
    }


def restore_database(backup_path: str | Path, target_db_path: Optional[str | Path] = None) -> bool:
    """Restore target database from verified backup file."""
    bp = Path(backup_path)
    verification = verify_backup(bp)
    if not verification["valid"]:
        raise ValueError(f"Cannot restore: Backup failed integrity verification: {verification}")

    dest = Path(target_db_path) if target_db_path else DB_FILE
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Safe restore using online backup API into target
    dest_conn = sqlite3.connect(str(dest))
    backup_conn = sqlite3.connect(str(bp))
    try:
        with dest_conn:
            backup_conn.backup(dest_conn, pages=100)
    finally:
        backup_conn.close()
        dest_conn.close()

    logger.info(f"Database successfully restored from {bp} to {dest}")
    return True


def list_backups() -> List[Dict[str, Any]]:
    """List existing backup snapshots in the backups directory."""
    if not BACKUPS_DIR.exists():
        return []

    backups = []
    for p in sorted(BACKUPS_DIR.glob("*.db"), key=lambda f: f.stat().st_mtime, reverse=True):
        meta_p = p.with_suffix(".db.meta.json")
        meta = {}
        if meta_p.exists():
            try:
                with open(meta_p, "r", encoding="utf-8") as f:
                    meta = json.load(f)
            except Exception:
                pass
        backups.append({
            "filename": p.name,
            "path": str(p),
            "size_bytes": p.stat().st_size,
            "created_at": meta.get("timestamp", datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(timespec="seconds")),
            "sha256": meta.get("sha256_checksum", ""),
            "engine": meta.get("backup_engine", "sqlite_online_backup_v1"),
        })
    return backups


def run_disaster_recovery_cycle(source_db: Optional[Database] = None) -> Dict[str, Any]:
    """Execute complete end-to-end hot backup, verification, and isolated restore cycle."""
    import tempfile
    d = source_db or db
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_backup = Path(tmpdir) / "test_dr_backup.db"
        tmp_restore = Path(tmpdir) / "test_dr_restored.db"

        # 1. Hot backup
        backup_database(tmp_backup, source_db=d)

        # 2. Integrity verify
        verification = verify_backup(tmp_backup)
        if not verification["valid"]:
            return {
                "success": False,
                "error": f"Verification failed: {verification}",
            }

        # 3. Restore to target
        restore_database(tmp_backup, target_db_path=tmp_restore)

        # 4. Check restored DB content
        restored_conn = sqlite3.connect(str(tmp_restore))
        try:
            cur = restored_conn.cursor()
            cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
            restored_tables = cur.fetchone()[0]
        finally:
            restored_conn.close()

        return {
            "success": True,
            "verification": verification,
            "tables_count": restored_tables,
            "sha256": verification["sha256_checksum"],
            "restored_path": str(tmp_restore),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="AuthLineage Database Backup & Restore Utility")
    parser.add_argument("--backup", nargs="?", const="default", help="Create backup (optional destination path)")
    parser.add_argument("--restore", help="Restore database from given backup file")
    parser.add_argument("--verify", help="Verify integrity of backup file")

    args = parser.parse_args()

    if args.backup:
        dest = None if args.backup == "default" else args.backup
        res = backup_database(dest)
        print(f"Backup created: {res}")
    elif args.verify:
        v = verify_backup(args.verify)
        print(json.dumps(v, indent=2))
        sys.exit(0 if v["valid"] else 1)
    elif args.restore:
        restore_database(args.restore)
        print(f"Database restored successfully from {args.restore}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

