"""Audit logging facilities for AuthLineage.

Tracks operator and system actions to preserve provenance and traceability.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional
from authlineage.storage.db import Database, _utcnow, db


def record_audit(
    operator: str,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    database: Optional[Database] = None,
) -> int:
    d = database or db
    conn = d.get_connection()
    now = _utcnow()
    details_str = json.dumps(details or {})
    with conn:
        cur = conn.execute(
            """INSERT INTO audit_logs (timestamp, operator, action, resource_type, resource_id, details_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (now, operator, action, resource_type, resource_id, details_str),
        )
        return cur.lastrowid

