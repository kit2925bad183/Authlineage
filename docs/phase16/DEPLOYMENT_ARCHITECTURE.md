# AUTHLINEAGE — DEPLOYMENT ARCHITECTURE
## Enterprise Production System Topology, Isolation & Scaling Model
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Phase 16 Deployment Architecture  

---

## 1. ARCHITECTURAL OVERVIEW

AuthLineage employs a decoupled, multi-tier enterprise architecture designed for high availability, multi-tenant workspace isolation, secure target probing, and resilient background job execution.

```
+-----------------------------------------------------------------------+
|                             INTERNET / TLS                             |
+-----------------------------------------------------------------------+
                                   |
                                   | HTTPS (Port 443)
                                   v
+-----------------------------------------------------------------------+
|                    Nginx Reverse Proxy & TLS Ingress                   |
|  - TLS 1.3 / 1.2 termination                                         |
|  - Defense-in-depth headers (HSTS, CSP, X-Frame-Options, no-sniff)     |
|  - Rate limiting & request routing                                    |
|  - Static asset cache & gzip compression                              |
+-----------------------------------------------------------------------+
          |                                               |
          | Proxy: /api/*                                 | Static Files: /*
          v                                               v
+--------------------------------------+      +-------------------------+
|     Flask REST API (Gunicorn WSGI)   |      |  React 19 SPA Bundle    |
|  - 4 Gunicorn Workers, 2 Threads/wkr |      |  (Compiled Vite Assets) |
|  - PBKDF2 Session & API Key Auth     |      +-------------------------+
|  - 5-Tier RBAC Scoping               |
|  - Correlation ID Injection          |
+--------------------------------------+
       |                  |                     |
       | Read/Write       | Event Push          | Probe Dispatch
       v                  v                     v
+----------------+  +-----------------+  +-------------------------------+
| PostgreSQL 16  |  | Redis 7 Broker  |  | Isolated Target Execution     |
| (Persistent DB)|  | (Job Queue &    |  | Sandbox Network               |
| - Foreign keys |  |  Cache)         |  | - Strictly blocked internet   |
| - 6 Migrations |  +-----------------+  |   egress                      |
| - WAL/ACID     |           |           | - Private IP / loopback only  |
+----------------+           | Pull      | - DNS rebinding guard         |
       ^                     v           +-------------------------------+
       |         +-----------------------+              ^
       |         | AuthLineage Dedicated |              | Probing & State
       +---------| Background Worker     |--------------+ Verification
                 | - Async Triage Runs   |
                 | - Bisection Search    |
                 | - Stale Job Reaper    |
                 +-----------------------+
```

---

## 2. DEPLOYMENT MODES

### Mode A: Local Developer Workbench
- **Engine:** In-process Flask dev server or lightweight WSGI.
- **Database:** SQLite 3 with Write-Ahead Logging (`WAL` mode) and foreign keys enabled.
- **Worker:** Embedded thread pool executor (`ThreadPoolExecutor(max_workers=4)`).
- **Target Probing:** Local loopback (`127.0.0.1:port`) or in-process WSGI test client.
- **Suitability:** Fast iteration, unit testing, local security research, CI verification.

### Mode B: Enterprise Production Docker Deployment
- **Ingress:** Nginx alpine container with TLS termination and security headers.
- **API Runtime:** Gunicorn WSGI container (Python 3.12-slim, non-root user `UID 10001`).
- **Database:** PostgreSQL 16 alpine with persistent volume `authlineage-pgdata`.
- **Worker:** Dedicated worker container (`Dockerfile.worker`) running asynchronous job processors.
- **Network Topology:** Dual-network isolation:
  - `authlineage-internal`: Inter-service communication (API $\leftrightarrow$ Postgres $\leftrightarrow$ Worker).
  - `authlineage-sandbox`: Strictly internal, non-routable network for controlled target probing.

---

## 3. COMPONENT ROLES & RESPONSIBILITIES

| Service | Technology | Ports | Privileges | Memory Limit | Health Check |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Reverse Proxy** | Nginx 1.25 Alpine | `80`, `443` | Non-root `nginx` | 128 MB | `wget -qO- /api/health/live` |
| **API Backend** | Python 3.12 / Gunicorn | `5000` (internal) | `authlineage` (10001) | 1024 MB | `curl -f /api/health/ready` |
| **Job Worker** | Python 3.12 / ThreadPool | None (worker) | `authlineage` (10001) | 1024 MB | Process heartbeat in DB |
| **Database** | PostgreSQL 16 Alpine | `5432` (internal) | `postgres` | 1024 MB | `pg_isready -U authlineage_user` |
| **Queue / Cache** | Redis 7 Alpine | `6379` (internal) | `redis` | 256 MB | `redis-cli ping` |

---

## 4. HIGH-AVAILABILITY & FAULT-TOLERANCE STRATEGY

1. **Stateless API Tier:** The Flask application maintains no in-memory user sessions. All session state is stored in `user_sessions` and verified via PBKDF2 token hashes.
2. **Worker Failure Recovery:** Worker crashes do not leave jobs hung in `RUNNING`. The `reap_stale_jobs()` daemon automatically detects lost heartbeats and transitions stalled tasks to `TIMEOUT` or retries.
3. **Database Resilience:** Point-in-time recovery via automated hot backups with cryptographic SHA-256 integrity verification.
