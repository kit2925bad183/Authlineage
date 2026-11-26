# AUTHLINEAGE — DOCKER DEPLOYMENT SPECIFICATION
## Multi-Stage Container Packaging, Hardened Images & Orchestration
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Container Builds, Composition & Orchestration  

---

## 1. DOCKERFILE ARCHITECTURE

AuthLineage provides two hardened container definitions:
1. `Dockerfile`: Multi-stage production build uniting React SPA and Gunicorn WSGI runtime.
2. `Dockerfile.worker`: Dedicated headless background worker running asynchronous analyses and job sweeps.

### Container Security Properties
- **Base OS:** `python:3.12-slim` (minimal attack surface, no compilers or build tools in final stage).
- **Non-Root Execution:** Dedicated non-privileged user and group (`authlineage:authlineage`, UID/GID `10001`).
- **Zero Committed Secrets:** All credentials, salts, and tokens are supplied exclusively via environment variables or Docker secrets.
- **Controlled Dependencies:** Python packages pinned via `requirements.txt` and npm dependencies installed via `npm ci`.
- **Minimal Exposed Surface:** Only port `5000` is exposed internally to the proxy; the worker exposes zero ports.
- **Health Checks:** Built-in Docker `HEALTHCHECK` instructions querying `/api/health/ready`.

---

## 2. PRODUCTION ORCHESTRATION (`docker-compose.prod.yml`)

The production composition coordinates 5 isolated services:

```yaml
services:
  postgres:
    image: postgres:16-alpine
    healthcheck: pg_isready
  redis:
    image: redis:7-alpine
    healthcheck: redis-cli ping
  api:
    build: .
    depends_on:
      postgres: { condition: service_healthy }
      redis: { condition: service_healthy }
    healthcheck: curl -f /api/health/ready
  worker:
    build:
      dockerfile: Dockerfile.worker
    depends_on:
      postgres: { condition: service_healthy }
      api: { condition: service_healthy }
  proxy:
    image: nginx:alpine
    ports: ["80:80", "443:443"]
    depends_on:
      api: { condition: service_healthy }
```

---

## 3. NETWORK TOPOLOGY & SANDBOX EGRESS CONTROLS

The composition defines two isolated bridge networks:

1. `authlineage-internal`: Inter-service communication between Proxy, API, Database, Worker, and Redis.
2. `authlineage-sandbox`: Strictly configured with `internal: true`. Containers attached to this network are categorically prohibited from routing egress traffic to the public internet, preventing SSRF exfiltration.

---

## 4. PERSISTENT VOLUMES

| Volume Name | Driver | Purpose | Retention |
| :--- | :--- | :--- | :--- |
| `authlineage-pgdata` | `local` | PostgreSQL relational tables & indexes | Permanent |
| `authlineage-redisdata` | `local` | Redis append-only file queue state | Permanent |
| `authlineage-data` | `local` | Local SQLite fallback database & config | Permanent |
| `authlineage-evidence` | `local` | Content-addressed SHA-256 evidence bundles | Permanent |
| `authlineage-backups` | `local` | Hot backup archives and `.meta.json` files | Configurable retention (30 days) |

---

## 5. REPRODUCTION COMMANDS

### Building and Starting the Stack
```bash
# 1. Prepare production environment variables
cp .env.example .env
# Edit .env and configure strong keys

# 2. Build images and start containers in detached mode
docker compose -f docker-compose.prod.yml up -d --build

# 3. Verify service health
docker compose -f docker-compose.prod.yml ps

# 4. Tail production logs
docker compose -f docker-compose.prod.yml logs -f api worker
```
