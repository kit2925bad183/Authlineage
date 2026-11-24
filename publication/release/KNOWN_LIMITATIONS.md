# AUTHLINEAGE — KNOWN LIMITATIONS AND OPERATIONAL CONSTRAINTS

**Version**: 1.0.0  
**Date**: 2026-11-23  

---

### 1. Environmental & Deployment Constraints

1. **Docker Container Engine Dependency**:
   - The Docker CLI and offline container recipes are fully specified; however, automated execution of containerized test cases requires an active Docker daemon (`dockerd` / Docker Desktop). If the daemon is not running, container tests report `BLOCKED_BY_ENVIRONMENT`. In-process WSGI dispatches provide functional verification on hosts without active Docker engines.
2. **Database Engine Scope**:
   - Native byte-identical state snapshot and restoration is currently implemented and tested for **SQLite**. Multi-container database engines (PostgreSQL, MySQL, MariaDB) require external volume backup or database dump harnesses (`pg_dump`/`pg_restore`).

### 2. Analytical & Algorithmic Boundaries

1. **Legitimate Principal Prerequisite**:
   - Semantic Route Equivalence (SRE) requires credentials for at least one legitimate principal capable of successfully exercising protected routes to observe structural response features. Without valid credentials, SRE falls back to structural/lexical constraints.
2. **Asynchronous & External Side Effects**:
   - The Effect Oracle inspects HTTP response payloads, headers, canaries, and physical SQLite database tables. Side effects dispatched out-of-band to asynchronous task queues (e.g. Celery workers, RabbitMQ) or third-party webhooks are not natively captured without dedicated event bus interceptors.
3. **Intent Inference Artifact Dependence**:
   - Policy Evolution Triage infers intent from software artifacts (commit messages, PR descriptions, changelogs, test suites). If an organization relaxes access controls without updating documentation or committing test cases, the system conservatively categorizes the change as `UNCERTAIN` rather than guessing intent.

