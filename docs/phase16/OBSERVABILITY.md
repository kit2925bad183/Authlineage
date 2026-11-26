# AUTHLINEAGE — OBSERVABILITY & MONITORING SPECIFICATION
## Structured Logging, Health Probes, Telemetry Metrics & Request Tracing
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Observability, Distributed Tracing & Operational Health  

---

## 1. STRUCTURED JSON LOGGING & CORRELATION IDS

Every inbound HTTP request and asynchronous background task is annotated with a unique correlation identifier:
- **Header:** `X-Correlation-ID`.
- **Propagation:** Automatically generated via `uuid.uuid4().hex[:12]` if not supplied by the reverse proxy, injected into Flask request context (`g.correlation_id`), and returned in response headers.
- **Log Formatting:** When `AUTHLINEAGE_LOG_JSON=true`, logs are emitted as single-line JSON objects with ISO 8601 timestamps, log level, correlation ID, workspace ID, and message text, ready for ingestion by ELK, Datadog, or CloudWatch.

---

## 2. ORCHESTRATION HEALTH PROBES

AuthLineage provides dedicated Kubernetes/Docker health check endpoints with strict separation between liveness and readiness semantics:

### A. Liveness Probe (`GET /api/health/live`)
- **Purpose:** Verifies that the Python process is alive and responding to HTTP requests.
- **Payload:** `{"status": "alive", "timestamp": "2026-11-26T06:27:23+00:00"}`
- **HTTP Code:** `200 OK`.
- **Fail Action:** Container orchestrator restarts the pod.

### B. Readiness Probe (`GET /api/health/ready`)
- **Purpose:** Verifies that the service can safely accept user traffic and execute workloads.
- **Checks:**
  1. Relational database connection check (`SELECT 1;`).
  2. Applied schema migrations verification ($\ge 6$).
  3. Background worker pool health status.
- **Payload:**
  ```json
  {
    "status": "ready",
    "database": "healthy",
    "applied_migrations": 6,
    "worker_pool": {
      "status": "healthy",
      "max_workers": 4,
      "jobs_running": 0,
      "jobs_queued": 0
    },
    "timestamp": "2026-11-26T06:27:23+00:00"
  }
  ```
- **HTTP Code:** `200 OK` when healthy, `503 Service Unavailable` if database is down.
- **Fail Action:** Load balancer stops routing ingress traffic until recovery.

---

## 3. OPERATIONAL TELEMETRY (`GET /api/v1/system/metrics`)

Exposes real-time system metrics for DevOps monitoring:
- **Database Status:** Engine type (`sqlite` or `postgresql`), applied migrations count, active user sessions count, total workspaces.
- **Worker Health:** Active workers, queued jobs, running jobs, failed/timeout counters.
- **Findings Telemetry:** Total findings, confirmed regressions, intended policy shifts, uncertain classifications.
- **Runtime Metrics:** Python version, host OS, resident set memory (RSS in MB).
