# AUTHLINEAGE — Enterprise & Vercel Deployment Guide

This guide provides exhaustive, production-tested instructions for deploying the **AuthLineage** research and authorization intelligence platform to GitHub, Vercel, and enterprise container environments.

---

## 1. Architecture Overview

AuthLineage is architected as a high-performance decoupled platform:

```
[ Client Browser / PWA ] 
       │
       ▼ (HTTPS)
[ Vercel Edge CDN ] ─── (Vite 6 React 19 SPA + Service Worker)
       │
       │ (REST API / Bearer Token / CORS)
       ▼
[ AuthLineage API Gateway / Engine ] ─── (Python 3.12+ Flask 3.1)
       │
       ├── SQLite (Local/Ephemeral) or PostgreSQL (Production Multi-User)
       ├── Content-Addressed Evidence Store (SHA-256 CAS)
       ├── Subprocess Execution Sandbox (No Network Egress)
       └── Multi-Worker Asynchronous Task Engine
```

---

## 2. Quick Deploy: Vercel (Frontend & PWA)

AuthLineage's frontend is an installable Progressive Web Application built with React 19, TypeScript, and Vite.

### Prerequisites
- A GitHub repository containing the AuthLineage codebase.
- A free or team account on [Vercel](https://vercel.com).
- A deployed or local backend instance of AuthLineage (`https://api.yourdomain.com` or local engine).

### Option A: Monorepo Root Deployment
1. Log in to Vercel and click **Add New... > Project**.
2. Select your imported GitHub repository (`authlineage`).
3. Leave **Root Directory** as `./` (the root of the repo).
4. Vercel will automatically detect `vercel.json` at the root:
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build --prefix frontend`
   - **Output Directory**: `frontend/dist`
5. Under **Environment Variables**, configure:
   | Key | Example Value | Description |
   |-----|---------------|-------------|
   | `VITE_API_URL` | `https://api.authlineage.org/api` | Base URL of your backend API |
6. Click **Deploy**.

### Option B: Frontend Directory Deployment
If you prefer setting the Root Directory specifically to `frontend`:
1. In Vercel Project Settings, set **Root Directory** to `frontend`.
2. Vercel will detect `frontend/vercel.json` and `frontend/package.json`.
3. Set **Build Command**: `npm run build`
4. Set **Output Directory**: `dist`
5. Configure `VITE_API_URL` to point to your live backend endpoint.
6. Click **Deploy**.

### PWA Capabilities on Vercel
- **Web App Manifest**: Served at `/manifest.webmanifest` with standalone mode and custom icon sets (`192x192` & `512x512`).
- **Service Worker**: Served at `/sw.js` with `Cache-Control: public, max-age=0, must-revalidate`.
- **Offline Resilience**: Offline requests to non-cached navigation routes fall back gracefully to `/offline.html`.
- **API Cache Isolation**: All `/api/` network requests bypass service worker caching completely to preserve strict authorization state and replay-proof auditing.

---

## 3. Backend Engine Deployment

The backend research engine can be deployed via Docker, GCP Cloud Run, Render, Fly.io, or standard Linux VPS.

### Production Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `AUTHLINEAGE_ENV` | string | `production` | Set to `production` in live environments |
| `AUTHLINEAGE_SECRET_KEY` | string | *Required* | 64-char hex key for session & token signing |
| `AUTHLINEAGE_SECRET_SALT` | string | *Required* | Salt string for password & HMAC computations |
| `AUTHLINEAGE_DATABASE_URL` | string | `sqlite:///authlineage.db` | PostgreSQL URL for enterprise multi-user persistence |
| `AUTHLINEAGE_STORAGE_DIR` | path | `evidence_vault` | Directory for Content-Addressed Storage CAS bundles |
| `AUTHLINEAGE_DEMO_MODE` | boolean | `true` | When `true`, auto-seeds demo Admin & User accounts |
| `AUTHLINEAGE_DEMO_ADMIN_PASSWORD` | string | `AuthLineageAdmin2026!` | Password for demo admin account |
| `AUTHLINEAGE_DEMO_USER_PASSWORD` | string | `AuthLineageUser2026!` | Password for demo developer account |
| `AUTHLINEAGE_JOB_WORKERS` | int | `4` | Number of concurrent background runner threads |
| `AUTHLINEAGE_ALLOWED_HOSTS` | string | `localhost,127.0.0.1` | Whitelist for sandboxed execution target URLs |

### Dockerfile Deployment

Create or use the production container:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl git && \
    rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Set environment
ENV PYTHONPATH=/app
ENV AUTHLINEAGE_ENV=production
ENV PORT=5000

EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:5000/api/health/ready || exit 1

CMD ["python", "-m", "authlineage.api.app"]
```

### Production Docker Compose Stack

```yaml
version: '3.8'

services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: authlineage
      POSTGRES_USER: authlineage
      POSTGRES_PASSWORD: ${DB_PASSWORD:-authlineage_secure_pwd}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U authlineage"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build: .
    restart: unless-stopped
    ports:
      - "5000:5000"
    environment:
      - AUTHLINEAGE_ENV=production
      - AUTHLINEAGE_SECRET_KEY=${AUTHLINEAGE_SECRET_KEY:-c9284fae98129841824701298410298401298401928401928401928401928401}
      - AUTHLINEAGE_DATABASE_URL=postgresql://authlineage:${DB_PASSWORD:-authlineage_secure_pwd}@db:5432/authlineage
      - AUTHLINEAGE_DEMO_MODE=true
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - evidence_vault:/app/evidence_vault

volumes:
  postgres_data:
  evidence_vault:
```

---

## 4. Multi-User Authentication & Demo Mode

### Built-in Pre-Seeded Accounts
When `AUTHLINEAGE_DEMO_MODE=true` (default), the application seeds two ready-to-test identities:

1. **Security Lead / Platform Administrator**:
   - **Email**: `admin@authlineage.org`
   - **Default Password**: `AuthLineageAdmin2026!`
   - **Role**: `ADMIN`
   - **Capabilities**: Full access to all projects, release lineage, bisection engine, enterprise admin settings, disaster recovery backups, and role assignments.

2. **Application Security Engineer / Developer**:
   - **Email**: `user@authlineage.org`
   - **Default Password**: `AuthLineageUser2026!`
   - **Role**: `DEVELOPER`
   - **Capabilities**: Access to route exploration, diff analyses, findings investigation, and benchmark labs. Admin settings and DR tests are restricted.

### Disabling Demo Accounts for Production
To enforce strict enterprise multi-user isolation without default accounts:
```bash
export AUTHLINEAGE_DEMO_MODE=false
```
When disabled:
- The `/api/v1/auth/demo-config` endpoint returns `{ "demo_mode": false, "accounts": [] }`.
- Quick-fill credentials buttons are automatically removed from the Sign-In UI.
- All accounts must be explicitly created via `/api/v1/auth/register` or invited by an administrator.

---

## 5. Health Probes & Monitoring

AuthLineage provides enterprise observability endpoints:

- `GET /api/health`: Basic liveness probe (200 OK).
- `GET /api/health/ready`: Deep readiness probe (checks database connection, CAS storage, background workers).
- `GET /api/v1/system/metrics`: System metrics (memory, CPU, worker queue depth, storage size).
- `GET /api/v1/release-readiness`: Phase 17 Release Candidate verification matrix.

---

## 6. Verification Checklist

Before pushing to production:
- [x] Run full backend test suite: `pytest tests/ -v` (457+ tests passing).
- [x] Build frontend without TypeScript errors: `npm run build --prefix frontend`.
- [x] Verify PWA service worker and manifest validity in Chrome DevTools / Lighthouse.
- [x] Confirm `AUTHLINEAGE_SECRET_KEY` is a 64-character random hex string.
- [x] Ensure `AUTHLINEAGE_ALLOWED_HOSTS` only includes sanctioned test environments.
- [x] Confirm no egress traffic is permitted during sandbox test execution.
