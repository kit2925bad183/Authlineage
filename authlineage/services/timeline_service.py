"""Security Investigation Timeline Service for AuthLineage.

Records and queries operational security events across projects, releases, analyses,
findings, scenarios, and continuous monitors to maintain an immutable, chronological
investigation stream.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional
from authlineage.storage.db import Database, _utcnow, db


class TimelineService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def record_event(
        self,
        event_type: str,
        title: str,
        description: str = "",
        project_id: Optional[str] = None,
        release_id: Optional[str] = None,
        severity: str = "INFO",
        actor: str = "system",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record an operational event in the timeline."""
        event_id = f"evt-{uuid.uuid4().hex[:12]}"
        now = _utcnow()
        meta_json = json.dumps(metadata or {})

        self.db.execute(
            """INSERT INTO timeline_events (
                id, project_id, release_id, event_type, severity,
                title, description, actor, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event_id,
                project_id,
                release_id,
                event_type,
                severity.upper(),
                title,
                description,
                actor,
                meta_json,
                now,
            ),
        )
        self.db.commit()

        return {
            "id": event_id,
            "project_id": project_id,
            "release_id": release_id,
            "event_type": event_type,
            "severity": severity.upper(),
            "title": title,
            "description": description,
            "actor": actor,
            "metadata": metadata or {},
            "created_at": now,
        }

    def list_events(
        self,
        project_id: Optional[str] = None,
        release_id: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Query timeline events with multi-criteria filtering."""
        query = "SELECT * FROM timeline_events WHERE 1=1"
        params: List[Any] = []

        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        if release_id:
            query += " AND release_id = ?"
            params.append(release_id)
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        if severity:
            query += " AND severity = ?"
            params.append(severity.upper())

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self.db.fetchall(query, tuple(params))
        events = []
        for r in rows:
            d = dict(r)
            try:
                meta = json.loads(d.get("metadata_json") or "{}")
            except Exception:
                meta = {}
            events.append({
                "id": d["id"],
                "project_id": d["project_id"],
                "release_id": d["release_id"],
                "event_type": d["event_type"],
                "severity": d["severity"],
                "title": d["title"],
                "description": d["description"],
                "actor": d["actor"],
                "metadata": meta,
                "created_at": d["created_at"],
            })
        return events

    def get_timeline_summary(self, project_id: Optional[str] = None) -> Dict[str, Any]:
        """Aggregate event counts by type and severity for dashboard analytics."""
        query = "SELECT event_type, severity, COUNT(*) as cnt FROM timeline_events"
        params = ()
        if project_id:
            query += " WHERE project_id = ?"
            params = (project_id,)
        query += " GROUP BY event_type, severity"

        rows = self.db.fetchall(query, params)
        by_type: Dict[str, int] = {}
        by_severity: Dict[str, int] = {"INFO": 0, "WARNING": 0, "HIGH": 0, "CRITICAL": 0}
        total = 0

        for r in rows:
            cnt = r["cnt"]
            total += cnt
            t = r["event_type"]
            by_type[t] = by_type.get(t, 0) + cnt
            sev = r["severity"].upper()
            by_severity[sev] = by_severity.get(sev, 0) + cnt

        return {
            "total_events": total,
            "by_type": by_type,
            "by_severity": by_severity,
        }


timeline_service = TimelineService()

