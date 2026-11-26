# AUTHLINEAGE — ENTERPRISE DEPLOYMENT GUIDE
## Step-by-Step Operator Manual for Staging & Production Deployment
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Deployment Playbooks, Environment Transitions & Rollbacks  

---

## 1. PRE-DEPLOYMENT PREREQUISITES

- **Docker:** Engine version $\ge 24.0$, Docker Compose $\ge v2.20$.
- **Operating System:** Linux (Ubuntu 22.04 LTS / Debian 12 / RHEL 9) or Windows with WSL2.
- **Hardware:** Minimum 4 vCPU, 8 GB RAM, 50 GB persistent SSD storage.
- **Network Ports:** `80` (HTTP redirect) and `443` (TLS HTTPS) open to client ingress.

---

## 2. PRODUCTION DEPLOYMENT WORKFLOW

### Step 1: Clone and Configure Environment
```bash
git clone https://github.com/authlineage/authlineage.git /opt/authlineage
cd /opt/authlineage

# Create environment configuration
cp .env.example .env
chmod 600 .env
```

Edit `.env`:
```ini
AUTHLINEAGE_ENV=production
AUTHLINEAGE_SECRET_KEY=<generate-64-hex-characters>
AUTHLINEAGE_SECRET_SALT=<generate-random-salt>
AUTHLINEAGE_ENFORCE_AUTH=true
AUTHLINEAGE_ENFORCE_CSRF=true
POSTGRES_USER=authlineage_prod
POSTGRES_PASSWORD=<strong-database-password>
POSTGRES_DB=authlineage_enterprise
```

### Step 2: Install TLS Certificates
Place enterprise SSL/TLS certificate and key into `deploy/nginx/ssl/`:
- `deploy/nginx/ssl/authlineage.crt`
- `deploy/nginx/ssl/authlineage.key`

### Step 3: Launch Production Container Composition
```bash
docker compose -f docker-compose.prod.yml up -d --build
```

### Step 4: Validate Deployment Health
```bash
# Verify container statuses
docker compose -f docker-compose.prod.yml ps

# Probe Readiness endpoint
curl -f http://localhost:5000/api/health/ready

# Check system logs
docker compose -f docker-compose.prod.yml logs -f api worker
```

---

## 3. ZERO-DOWNTIME UPGRADE & ROLLBACK PROCEDURE

### Upgrade Workflow
```bash
# 1. Take pre-upgrade backup snapshot
docker compose -f docker-compose.prod.yml exec api python -m authlineage.storage.backup --backup

# 2. Pull latest code release
git pull origin master

# 3. Rebuild and restart API and worker containers
docker compose -f docker-compose.prod.yml build api worker
docker compose -f docker-compose.prod.yml up -d --no-deps api worker

# 4. Verify post-upgrade readiness
curl -f http://localhost:5000/api/health/ready
```

### Rollback Workflow
If post-upgrade checks fail:
```bash
# 1. Rollback git commit
git checkout <previous-commit-hash>

# 2. Restore database from pre-upgrade snapshot
docker compose -f docker-compose.prod.yml exec api python -m authlineage.storage.backup --restore backups/<pre-upgrade-snapshot>.db

# 3. Restart services
docker compose -f docker-compose.prod.yml up -d --build
```
