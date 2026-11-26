# AUTHLINEAGE — PRODUCTION DEPLOYMENT & OPERATIONS MANUAL
**Multi-Stage Containers, Reverse Proxy Setup, Environment Variables & Hardening**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. PRODUCTION ARCHITECTURE

AuthLineage is packaged as a self-contained, high-performance containerized system:
1. **Frontend:** React 19 / TypeScript 5.8 static production bundle served directly or via Nginx.
2. **Backend API:** Multi-threaded WSGI runtime using Gunicorn (`4 workers`, `2 threads/worker`).
3. **Storage:** High-concurrency SQLite with Write-Ahead Logging (WAL) and Content-Addressed Storage (CAS).

```mermaid
flowchart LR
    Client([SecOps Engineer / CI Pipeline]) --> Nginx[Nginx Reverse Proxy / SSL :443]
    Nginx --> Gunicorn[Gunicorn WSGI :5000]
    Gunicorn --> App[AuthLineage Flask Core]
    App --> CAS[Immutable Content-Addressed Store]
    App --> DB[(SQLite Database - WAL Mode)]
    App --> WorkerPool[Background Worker Threads]
```

---

## 2. DEPLOYMENT OPTIONS

### 2.1 Option A: Docker Compose (Recommended)
Clone the repository and run:
```bash
cp .env.example .env
docker compose up -d --build
```
Verify the container status:
```bash
docker compose ps
curl http://localhost:5000/api/health
```

### 2.2 Option B: Bare-Metal / Systemd Service
1. **Install backend dependencies:**
   ```bash
   pip install -r requirements.txt gunicorn
   ```
2. **Build frontend assets:**
   ```bash
   cd frontend
   npm ci
   npm run build
   cd ..
   ```
3. **Configure systemd unit (`/etc/systemd/system/authlineage.service`):**
   ```ini
   [Unit]
   Description=AuthLineage Security Intelligence Daemon
   After=network.target

   [Service]
   User=authlineage
   Group=authlineage
   WorkingDirectory=/opt/authlineage
   EnvironmentFile=/opt/authlineage/.env
   ExecStart=/usr/local/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --threads 2 authlineage.api.app:create_app()
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```
4. **Enable and start:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now authlineage
   ```

---

## 3. SECURITY CHECKLIST FOR PRODUCTION
- [x] Change `AUTHLINEAGE_SECRET_SALT` to a secure 32+ character string.
- [x] Ensure target applications are hosted inside private RFC 1918 or loopback networks.
- [x] Configure SSL/TLS termination via Nginx or cloud load balancer.
- [x] Establish daily cron hot backups (`python -m authlineage.storage.backup --backup`).
- [x] Retain `AUTHLINEAGE_LOG_JSON=true` for central log ingestion.

