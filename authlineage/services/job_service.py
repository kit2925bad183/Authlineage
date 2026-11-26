"""Background Job Processing System for AuthLineage.

Provides thread-safe, persistent, asynchronous job execution with exponential
retry policies, timeout enforcement, worker heartbeat monitoring, idempotency,
and dead-letter recovery.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from authlineage.config import config
from authlineage.storage.db import db, _utcnow

logger = logging.getLogger("authlineage.jobs")


class JobService:
    """Manages resilient background jobs backed by SQLite/PostgreSQL and thread pools."""

    def __init__(self, max_workers: int = 4):
        self._max_workers = max_workers
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="AuthLineageWorker")
        self._cancel_events: Dict[str, threading.Event] = {}
        self._task_registry: Dict[str, Callable[[str, Dict[str, Any], JobService], Dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def register_task(self, job_type: str, fn: Callable[[str, Dict[str, Any], JobService], Dict[str, Any]]) -> None:
        """Register a named task function for replay and retry capabilities."""
        with self._lock:
            self._task_registry[job_type] = fn

    def _compute_payload_signature(self, workspace_id: str, job_type: str, payload: Dict[str, Any]) -> str:
        serialized = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(f"{workspace_id}:{job_type}:{serialized}".encode("utf-8")).hexdigest()

    def create_job(
        self,
        workspace_id: str,
        job_type: str,
        payload: Dict[str, Any],
        idempotency_key: Optional[str] = None,
        max_retries: int = 3,
        timeout_seconds: int = 300,
    ) -> str:
        """Create a persistent job in QUEUED state, preventing active duplicates."""
        ws = workspace_id or "default-workspace"

        # Check for duplicate active job (idempotency check)
        payload_sig = idempotency_key or self._compute_payload_signature(ws, job_type, payload)
        active_job = db.fetchone(
            """SELECT id FROM jobs WHERE workspace_id = ? AND job_type = ? AND status IN ('QUEUED', 'RUNNING')
               AND payload_json LIKE ? ORDER BY created_at DESC LIMIT 1;""",
            (ws, job_type, f"%{payload_sig[:12]}%"),
        )
        if active_job:
            logger.info(f"Returning existing active job {active_job['id']} for {job_type}")
            return active_job["id"]

        job_id = f"job-{uuid.uuid4().hex[:12]}"
        now = _utcnow()
        payload_with_sig = dict(payload)
        payload_with_sig["_signature"] = payload_sig

        db.execute(
            """INSERT INTO jobs (id, workspace_id, job_type, status, progress, message, payload_json, result_json,
                                 retry_count, max_retries, timeout_seconds, heartbeat_at, created_at, updated_at)
               VALUES (?, ?, ?, 'QUEUED', 0.0, 'Job queued for processing', ?, '{}', 0, ?, ?, ?, ?, ?);""",
            (
                job_id,
                ws,
                job_type,
                json.dumps(payload_with_sig),
                max_retries,
                timeout_seconds,
                now,
                now,
                now,
            ),
        )
        db.commit()

        with self._lock:
            self._cancel_events[job_id] = threading.Event()

        return job_id

    def update_progress(self, job_id: str, progress: float, message: str) -> None:
        """Update job progress, status message, and heartbeat."""
        now = _utcnow()
        clamped_progress = max(0.0, min(1.0, float(progress)))
        db.execute(
            """UPDATE jobs SET progress = ?, message = ?, heartbeat_at = ?, updated_at = ? WHERE id = ?;""",
            (clamped_progress, message[:500], now, now, job_id),
        )
        db.commit()

    def record_heartbeat(self, job_id: str) -> None:
        """Update worker heartbeat timestamp."""
        now = _utcnow()
        db.execute("UPDATE jobs SET heartbeat_at = ?, updated_at = ? WHERE id = ?;", (now, now, job_id))
        db.commit()

    def is_cancelled(self, job_id: str) -> bool:
        """Check if job has received a cancellation signal."""
        with self._lock:
            evt = self._cancel_events.get(job_id)
            if evt and evt.is_set():
                return True
        return False

    def submit(
        self,
        workspace_id: str,
        job_type: str,
        payload: Dict[str, Any],
        task_fn: Callable[[str, Dict[str, Any], JobService], Dict[str, Any]],
        max_retries: int = 3,
        timeout_seconds: int = 300,
    ) -> str:
        """Enqueue a background task and immediately return the job ID."""
        self.register_task(job_type, task_fn)
        job_id = self.create_job(workspace_id, job_type, payload, max_retries=max_retries, timeout_seconds=timeout_seconds)

        def runner():
            now = _utcnow()
            db.execute(
                "UPDATE jobs SET status = 'RUNNING', message = 'Processing started', heartbeat_at = ?, updated_at = ? WHERE id = ?;",
                (now, now, job_id),
            )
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
                    f"/analyses" if "ANALYSIS" in job_type else f"/benchmarks",
                )

            except Exception as e:
                logger.error(f"Job {job_id} failed: {e}\n{traceback.format_exc()}")
                job_rec = self.get_job(job_id) or {}
                current_retries = int(job_rec.get("retry_count", 0))
                allowed_retries = int(job_rec.get("max_retries", max_retries))

                if current_retries < allowed_retries and not self.is_cancelled(job_id):
                    # Trigger retry with backoff
                    new_retries = current_retries + 1
                    backoff_secs = 2 ** new_retries
                    now_retry = _utcnow()
                    db.execute(
                        """UPDATE jobs SET status = 'QUEUED', retry_count = ?, message = ?, updated_at = ? WHERE id = ?;""",
                        (new_retries, f"Retrying attempt {new_retries}/{allowed_retries} in {backoff_secs}s: {str(e)[:100]}", now_retry, job_id),
                    )
                    db.commit()
                    time.sleep(backoff_secs)
                    self._executor.submit(runner)
                    return

                # Permanent failure
                err_time = _utcnow()
                err_msg = str(e)
                db.execute(
                    """UPDATE jobs SET status = 'FAILED', message = 'Execution failed after retries',
                       error_message = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                    (err_msg, err_time, err_time, job_id),
                )
                db.commit()
                self._dispatch_notification(
                    workspace_id,
                    f"Job Failed: {job_type}",
                    f"Background job {job_id} failed: {err_msg[:120]}",
                    "critical",
                    None,
                )
            finally:
                with self._lock:
                    self._cancel_events.pop(job_id, None)

        self._executor.submit(runner)
        return job_id

    def retry_job(self, job_id: str) -> bool:
        """Manually retry a failed, cancelled, or timed-out job."""
        job = self.get_job(job_id)
        if not job or job["status"] not in ("FAILED", "TIMEOUT", "CANCELLED"):
            return False

        task_fn = self._task_registry.get(job["job_type"])
        if not task_fn:
            logger.error(f"Cannot retry job {job_id}: no registered task handler for {job['job_type']}")
            return False

        # Reset job state
        now = _utcnow()
        db.execute(
            """UPDATE jobs SET status = 'QUEUED', progress = 0.0, message = 'Job requeued manually',
               error_message = NULL, updated_at = ? WHERE id = ?;""",
            (now, job_id),
        )
        db.commit()

        with self._lock:
            self._cancel_events[job_id] = threading.Event()

        # Submit to pool
        def runner():
            now = _utcnow()
            db.execute("UPDATE jobs SET status = 'RUNNING', message = 'Retry processing started', heartbeat_at = ?, updated_at = ? WHERE id = ?;", (now, now, job_id))
            db.commit()
            try:
                result = task_fn(job_id, job["payload"], self)
                finished = _utcnow()
                db.execute(
                    """UPDATE jobs SET status = 'SUCCEEDED', progress = 1.0, message = 'Completed successfully on retry',
                       result_json = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                    (json.dumps(result or {}), finished, finished, job_id),
                )
                db.commit()
            except Exception as e:
                err_time = _utcnow()
                db.execute(
                    """UPDATE jobs SET status = 'FAILED', message = 'Retry execution failed',
                       error_message = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                    (str(e), err_time, err_time, job_id),
                )
                db.commit()

        self._executor.submit(runner)
        return True

    def reap_stale_jobs(self) -> int:
        """Detect and reap jobs stuck in RUNNING state past their timeout threshold."""
        now_ts = time.time()
        running_jobs = db.fetchall("SELECT * FROM jobs WHERE status = 'RUNNING';")
        reaped = 0

        for j in running_jobs:
            timeout_limit = int(j.get("timeout_seconds") or 300)
            hb_str = j.get("heartbeat_at") or j.get("updated_at")
            if not hb_str:
                continue
            try:
                hb_dt = datetime.fromisoformat(hb_str)
                if hb_dt.tzinfo is None:
                    hb_dt = hb_dt.replace(tzinfo=timezone.utc)
                age = now_ts - hb_dt.timestamp()
                if age > timeout_limit:
                    now_iso = _utcnow()
                    db.execute(
                        """UPDATE jobs SET status = 'TIMEOUT', message = 'Job timed out after inactivity',
                           error_message = ?, completed_at = ?, updated_at = ? WHERE id = ?;""",
                        (f"Heartbeat lost after {int(age)}s (timeout: {timeout_limit}s)", now_iso, now_iso, j["id"]),
                    )
                    reaped += 1
            except Exception:
                pass

        if reaped > 0:
            db.commit()
        return reaped

    def cancel_job(self, job_id: str) -> bool:
        """Request cancellation of a running or queued job."""
        job = self.get_job(job_id)
        if not job or job["status"] in ("SUCCEEDED", "FAILED", "CANCELLED", "TIMEOUT"):
            return False

        with self._lock:
            evt = self._cancel_events.get(job_id)
            if evt:
                evt.set()

        self._mark_cancelled(job_id)
        return True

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

    def get_worker_health(self) -> Dict[str, Any]:
        """Return operational health metrics for background job processing."""
        counts = db.fetchall("SELECT status, COUNT(*) as cnt FROM jobs GROUP BY status;")
        status_map = {row["status"]: row["cnt"] for row in counts}
        return {
            "status": "healthy",
            "max_workers": self._max_workers,
            "active_cancellation_trackers": len(self._cancel_events),
            "jobs_queued": status_map.get("QUEUED", 0),
            "jobs_running": status_map.get("RUNNING", 0),
            "jobs_succeeded": status_map.get("SUCCEEDED", 0),
            "jobs_failed": status_map.get("FAILED", 0),
            "jobs_timeout": status_map.get("TIMEOUT", 0),
            "jobs_cancelled": status_map.get("CANCELLED", 0),
        }


# Singleton job service
job_service = JobService(max_workers=config.max_job_workers)
