# AUTHLINEAGE — OBSERVABILITY, METRICS & LOGGING GUIDE
**Structured Logging, Correlation Tracing, Health Probes & Runtime Diagnostics**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. OBSERVABILITY ARCHITECTURE

AuthLineage provides deep runtime observability across the API, background worker threads, and dynamic execution targets.

Key observability capabilities:
1. **Correlation Tracing (`X-Correlation-ID`):** Propagates a single correlation ID across the incoming HTTP request, worker threads, and database audit logs.
2. **Structured JSON Logging:** When running in production (`AUTHLINEAGE_LOG_JSON=true`), all logs are emitted as structured JSON objects for ingestion into Datadog, Splunk, Elastic, or CloudWatch.
3. **Multi-Stage Health Probes:** Distinct liveness and readiness endpoints conforming to Kubernetes and container orchestrator standards.

---

## 2. HEALTH PROBES MATRIX

| Endpoint | Purpose | Verification Logic | Expected Response |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | Comprehensive summary | Checks DB read, Docker status, version, and sandbox mode. | HTTP 200 with environment metadata. |
| `GET /api/health/live` | Liveness probe | Verifies process is alive and responsive. | HTTP 200 `{"status": "alive"}`. |
| `GET /api/health/ready` | Readiness probe | Verifies database writable (`SELECT 1`), CAS storage path accessible, and sandbox ready. | HTTP 200 `{"status": "ready"}` or HTTP 503 if unavailable. |

---

## 3. STRUCTURED LOG FORMAT EXAMPLE

```json
{
  "timestamp": "2026-11-24T10:35:00.123Z",
  "level": "INFO",
  "logger": "authlineage.api",
  "message": "Analysis job submitted successfully",
  "correlation_id": "req-a720df91b2c4",
  "method": "POST",
  "path": "/api/jobs",
  "remote_addr": "127.0.0.1",
  "workspace_id": "default-workspace"
}
```

---

## 4. AUDIT LOGGING & COMPLIANCE

All administrative and state-changing actions (workflow transitions, priority changes, user comments, backup restores, API key issuance) are recorded in the immutable `audit_logs` and `finding_audit_logs` tables.
Each audit record preserves:
- Timestamp (ISO 8601 UTC)
- Actor identity or service account prefix
- Action performed
- Previous state and new state
- Target resource ID

