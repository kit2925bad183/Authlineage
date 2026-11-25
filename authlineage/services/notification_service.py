"""In-App Notification and Alerting Service for AuthLineage.

Dispatches, stores, and manages notifications for completed jobs, critical regressions,
system security alerts, and finding state changes.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from authlineage.storage.db import db, _utcnow


class NotificationService:
    """Manages real-time in-app notifications and alerts."""

    def create(
        self,
        workspace_id: str,
        title: str,
        message: str,
        level: str = "info",
        link: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create and persist an in-app notification."""
        notif_id = f"notif-{uuid.uuid4().hex[:10]}"
        now = _utcnow()
        norm_level = level.lower() if level.lower() in ("info", "warning", "critical", "success") else "info"

        db.execute(
            """INSERT INTO notifications (id, workspace_id, title, message, level, link, is_read, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
            (notif_id, workspace_id or "default-workspace", title, message, norm_level, link, now),
        )
        db.commit()

        return {
            "id": notif_id,
            "workspace_id": workspace_id or "default-workspace",
            "title": title,
            "message": message,
            "level": norm_level,
            "link": link,
            "is_read": False,
            "created_at": now,
        }

    def list(
        self,
        workspace_id: Optional[str] = None,
        unread_only: bool = False,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """List notifications for active workspace."""
        query = "SELECT * FROM notifications WHERE 1=1"
        params = []
        if workspace_id and workspace_id != "all":
            query += " AND workspace_id = ?"
            params.append(workspace_id)
        if unread_only:
            query += " AND is_read = 0"
        query += " ORDER BY created_at DESC LIMIT ?;"
        params.append(limit)

        rows = db.fetchall(query, tuple(params))
        return [
            {
                "id": r["id"],
                "workspace_id": r["workspace_id"],
                "title": r["title"],
                "message": r["message"],
                "level": r["level"],
                "link": r["link"],
                "is_read": bool(r["is_read"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def mark_read(self, notification_id: str) -> bool:
        """Mark a single notification as read."""
        db.execute("UPDATE notifications SET is_read = 1 WHERE id = ?;", (notification_id,))
        db.commit()
        return True

    def mark_all_read(self, workspace_id: Optional[str] = None) -> int:
        """Mark all notifications as read in workspace."""
        query = "UPDATE notifications SET is_read = 1 WHERE is_read = 0"
        params = []
        if workspace_id and workspace_id != "all":
            query += " AND workspace_id = ?"
            params.append(workspace_id)
        cur = db.execute(query + ";", tuple(params))
        db.commit()
        return cur.rowcount

    def get_unread_count(self, workspace_id: Optional[str] = None) -> int:
        """Count unread notifications in workspace."""
        query = "SELECT COUNT(*) as c FROM notifications WHERE is_read = 0"
        params = []
        if workspace_id and workspace_id != "all":
            query += " AND workspace_id = ?"
            params.append(workspace_id)
        res = db.fetchone(query + ";", tuple(params))
        return res["c"] if res else 0


# Singleton notification service
notification_service = NotificationService()

