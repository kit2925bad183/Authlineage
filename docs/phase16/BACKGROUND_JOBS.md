# AUTHLINEAGE — BACKGROUND JOB RELIABILITY SPECIFICATION
## Asynchronous Worker Architecture, Exponential Retries, Timeouts & Idempotency
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Asynchronous Processing, Worker Health & Dead-Letter Handling  

---

## 1. JOB PROCESSING ARCHITECTURE

Long-running authorization analyses, full-matrix regression evaluations, bisection search localization, and synthetic benchmark suites run asynchronously via `JobService` ([`authlineage/services/job_service.py`](file:///c:/AUTHLINEAGE.APP/authlineage/services/job_service.py)) to ensure HTTP API handlers remain fast and responsive.

### Job State Lifecycle
```
                 +-----------+
                 |  QUEUED   |
                 +-----------+
                       |
                 Worker Pick-up
                       v
                 +-----------+
          +----->|  RUNNING  |<-----+ (Retry on Exception)
          |      +-----------+      |
          |       /    |    \       |
    Cancellation /     |     \ Error / Exception
        Signal  /      |      \     |
               v       v       v----+ (if retry_count < max_retries)
        +-----------+  |  +-----------+
        | CANCELLED |  |  |  FAILED   | (Permanent when max_retries reached)
        +-----------+  |  +-----------+
                       v
                 +-----------+
                 | SUCCEEDED |
                 +-----------+
```
*(Additionally, stuck jobs are transitioned to `TIMEOUT` by the automated heartbeat reaper).*

---

## 2. RELIABILITY CONTROLS

### A. Worker Heartbeats & Stale Job Reaper
- While executing, workers update `heartbeat_at = _utcnow()` at each progress milestone.
- The `reap_stale_jobs()` daemon routinely scans for jobs in `RUNNING` status where $(T_{\text{now}} - T_{\text{heartbeat}}) > T_{\text{timeout}}$.
- When an orphaned job is detected (e.g. from container termination or OOM), it is automatically marked `TIMEOUT` with diagnostic telemetry, preventing phantom running tasks.

### B. Exponential Retry Policy
- Jobs specify `max_retries` (default: 3).
- When a transient error occurs during execution, the job status is reset to `QUEUED`, `retry_count` is incremented, and the worker sleeps for $2^{\text{retry\_count}}$ seconds before re-executing.
- If errors persist past `max_retries`, the job transitions to `FAILED` and broadcasts a high-priority system notification.

### C. Idempotency & Duplicate Prevention
- When creating a job via `create_job(...)`, a SHA-256 payload signature is derived from `workspace_id + job_type + payload_json`.
- If an existing active job (`QUEUED` or `RUNNING`) shares the signature, `create_job` returns the existing `job_id` instead of enqueuing redundant compute workloads.

### D. Manual Dead-Letter Recovery
- Operators can manually requeue any `FAILED`, `TIMEOUT`, or `CANCELLED` job via `POST /api/v1/jobs/<job_id>/retry`.
- The job resets its error messages and progress, re-registers in the thread pool, and executes from a clean state.
