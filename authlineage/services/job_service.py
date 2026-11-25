"""Background Job Processing System for AuthLineage.

Provides thread-safe, persistent, asynchronous job execution for long-running analyses,
benchmark evaluations, regression localization bisections, and onboarding tasks.
"""
from __future__ import annotations

import json
import logging
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from authlineage.storage.db import db, _utcnow

logger = logging.getLogger("authlineage.jobs")


class JobService:
    """Manages asynchronous background jobs backed by SQLite and thread pools."""

    def __init__(self, max_workers: int = 4):
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="AuthLineageWorker")
        self._cancel_events: Dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def create_job(self, workspace_id: str, job_type: str, payload: Dict[str, Any]) -> str:
        """Create a persistent job in QUEUED state."""
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        now = _utcnow()
        db.execute(
            """INSERT INTO jobs (id, workspace_id, job_type, status, progress, message, payload_json, result_json, created_at, updated_at)
               VALUES (?, ?, ?, 'QUEUED', 0.0, 'Job queued for processing', ?, '{}', ?, ?)""",
            (job_id, workspace_id or "default-workspace", job_type, json.dumps(payload), now, now),
        )
        db.commit()

        with self._lock:
            self._cancel_events[job_id] = threading.Event()

        return job_id

    def update_progress(self, job_id: str, progress: float, message: str) -> None:
        """Update job progress and status message."""
        now = _utcnow()
        clamped_progress = max(0.0, min(1.0, float(progress)))
        db.execute(
            """UPDATE jobs SET progress = ?, message = ?, updated_at = ? WHERE id = ?;""",
            (clamped_progress, message[:500], now, job_id),
        )
        db.commit()

    def is_cancelled(self, job_id: str) -> bool:
        """Check if job has received a cancellation signal."""
        with self._lock:
            evt = self._cancel_events.get(job_id)
            if evt and evt.is_set():
                return True
        return False

    def submit(self, workspace_id: str, job_type: str, payload: Dict[str, Any], task_fn: Callable[[str, Dict[str, Any], JobService], Dict[str, Any]]) -> str:
        """Enqueue a background task and immediately return the job ID."""
        job_id = self.create_job(workspace_id, job_type, payload)

        def runner():
            now = _utcnow()
            db.execute("UPDATE jobs SET status = 'RUNNING', message = 'Processing started', updated_at = ? WHERE id = ?;", (now, job_id))
            db.commit()

            try:
                if self.is_cancelled(job_id):
                    self._mark_cancelled(job_id)
                    return

                # Execute task
                result = task_fn(job_id, payload, self)

                if self.is_cancelled(job_id):
                    self._mark_cancelled(job_id)
                    return

                # Mark succeeded
                finished = _utcnow()
                db.execute(
                    """UPDATE jobs SET status = 'SUCCEEDED', progress = 1.0, message = 'Completed successfully',
                       result_json = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                    (json.dumps(result or {}), finished, finished, job_id),
                )
                db.commit()
                self._dispatch_notification(
                    workspace_id,
                    f"Job Completed: {job_type}",
                    f"Background job {job_id} finished successfully.",
                    "success",
                    f"/analyses" if "ANALYSIS" in job_type else f"/benchmarks"
                )

            except Exception as e:
                logger.error(f"Job {job_id} failed: {e}\n{traceback.format_exc()}")
                err_time = _utcnow()
                err_msg = str(e)
                db.execute(
                    """UPDATE jobs SET status = 'FAILED', message = 'Execution failed',
                       error_message = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                    (err_msg, err_time, err_time, job_id),
                )
                db.commit()
                self._dispatch_notification(
                    workspace_id,
                    f"Job Failed: {job_type}",
                    f"Background job {job_id} failed: {err_msg[:120]}",
                    "critical",
                    None
                )
            finally:
                with self._lock:
                    self._cancel_events.pop(job_id, None)

        self._executor.submit(runner)
        return job_id

    def _mark_cancelled(self, job_id: str) -> None:
        finished = _utcnow()
        db.execute(
            """UPDATE jobs SET status = 'CANCELLED', message = 'Job was cancelled by user',
               completed_at = ?, updated_at = ? WHERE id = ?;""",
            (finished, finished, job_id),
        )
        db.commit()

    def _dispatch_notification(self, workspace_id: str, title: str, message: str, level: str, link: Optional[str]) -> None:
        try:
            notif_id = f"notif-{uuid.uuid4().hex[:10]}"
            now = _utcnow()
            db.execute(
                """INSERT INTO notifications (id, workspace_id, title, message, level, link, is_read, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
                (notif_id, workspace_id or "default-workspace", title, message, level, link, now),
            )
            db.commit()
        except Exception:
            pass

    def cancel_job(self, job_id: str) -> bool:
        """Request cancellation of a running or queued job."""
        job = self.get_job(job_id)
        if not job or job["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            return False

        with self._lock:
            evt = self._cancel_events.get(job_id)
            if evt:
                evt.set()

        self._mark_cancelled(job_id)
        return True

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Fetch job record by ID."""
        row = db.fetchone("SELECT * FROM jobs WHERE id = ?;", (job_id,))
        if not row:
            return None
        res = dict(row)
        res["payload"] = json.loads(res.get("payload_json") or "{}")
        res["result"] = json.loads(res.get("result_json") or "{}")
        return res

    def list_jobs(self, workspace_id: Optional[str] = None, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent jobs with optional filtering."""
        query = "SELECT * FROM jobs WHERE 1=1"
        params = []
        if workspace_id and workspace_id != "all":
            query += " AND workspace_id = ?"
            params.append(workspace_id)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?;"
        params.append(limit)

        rows = db.fetchall(query, tuple(params))
        result = []
        for r in rows:
            d = dict(r)
            d["payload"] = json.loads(d.get("payload_json") or "{}")
            d["result"] = json.loads(d.get("result_json") or "{}")
            result.append(d)
        return result


# Singleton job service
job_service = JobService()

