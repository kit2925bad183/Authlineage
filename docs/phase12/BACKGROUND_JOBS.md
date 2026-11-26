# AUTHLINEAGE — BACKGROUND JOB SYSTEM & WORKER ARCHITECTURE
**Persistent Asynchronous Task Execution, State Machine & Observability**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. PURPOSE & ARCHITECTURE

Large-scale authorization regression detection, multi-release bisection localization, and 7-method synthetic benchmark runs can require multiple seconds or minutes of computation.

To prevent HTTP request timeouts, thread starvation, and frontend latency, AuthLineage implements a dedicated SQLite-backed background job engine (`authlineage/services/job_service.py`).

```mermaid
stateDiagram-v2
    [*] --> QUEUED: POST /api/jobs (submit)
    QUEUED --> RUNNING: Worker thread dequeues
    RUNNING --> SUCCEEDED: Task returns cleanly
    RUNNING --> FAILED: Exception raised
    QUEUED --> CANCELLED: POST /api/jobs/{id}/cancel
    RUNNING --> CANCELLED: Task observes cancel flag
    SUCCEEDED --> [*]
    FAILED --> [*]
    CANCELLED --> [*]
```

---

## 2. JOB LIFECYCLE & STATE MACHINE

| State | Description | Trigger |
| :--- | :--- | :--- |
| `QUEUED` | Job created and inserted into SQLite. Thread pool task submitted. | Client API submission (`submit_job`) |
| `RUNNING` | Worker thread has begun executing task function. Progress updates emitted. | Thread pool starts worker |
| `SUCCEEDED` | Task finished with valid result dictionary. Stored in `result_json`. | Clean task completion |
| `FAILED` | Unhandled error caught; stack trace logged, error saved in `error_message`. | Exception inside runner |
| `CANCELLED` | User requested job abort. Cooperative flag checked before/during step execution. | Client API `/api/jobs/{id}/cancel` |

---

## 3. SUPPORTED ASYNCHRONOUS JOB TYPES

1. **`ANALYSIS`**: Executes full release-to-release route diffing, witness construction, SRE mapping, effect probing, and policy evolution triage.
2. **`BENCHMARK`**: Runs the 7-method synthetic benchmark evaluation suite with progress tracking across generated test cases.
3. **`LOCALIZATION`**: Evaluates bisection search across historical releases to isolate the exact release introducing an authorization regression.
4. **`ONBOARDING_SYNC`**: Probes a target web service, runs route introspection, verifies principal authentications, and establishes initial baseline.

---

## 4. API CONTRACTS

- `POST /api/jobs`: Submit asynchronous work (payload specifies `job_type`, `params`).
- `GET /api/jobs`: List background jobs (filtered by `status`, `workspace_id`, `limit`).
- `GET /api/jobs/<job_id>`: Query status, real-time progress (0.0 to 1.0), status message, and results.
- `POST /api/jobs/<job_id>/cancel`: Signal cancellation.

