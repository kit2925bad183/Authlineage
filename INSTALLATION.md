# AUTHLINEAGE — INSTALLATION & SETUP GUIDE (v1.0.0-rc1)

This document provides step-by-step instructions for installing, configuring, and running AuthLineage in local development, testing, and production environments.

---

## 1. System Requirements

- **Operating System**: Linux (Ubuntu 22.04+, Debian 12+, RHEL 9+), macOS (Sonoma 14+), or Windows (10/11 x64).
- **Python**: Python 3.11, 3.12, 3.13, or 3.14.
- **Node.js** (for frontend compilation): Node.js 18.x or 20.x, npm 9.x+.
- **Database**: SQLite 3.35+ (bundled with Python) for standalone/edge use, or PostgreSQL 14+ for production multi-user deployments.
- **Memory**: Minimum 2 GB RAM (4 GB recommended).
- **Disk**: 500 MB free space for code and evidence store.

---

## 2. Quickstart: Local Development Installation

### Step 1: Clone the Repository
```bash
git clone https://github.com/authlineage/authlineage.git
cd authlineage
```

### Step 2: Provision Virtual Environment
```bash
# On Linux / macOS:
python3 -m venv .venv
source .venv/bin/activate

# On Windows (PowerShell):
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy the default environment configuration:
```bash
cp .env.example .env
```
Key configuration parameters in `.env`:
```ini
AUTHLINEAGE_ENV=development
AUTHLINEAGE_PORT=5000
AUTHLINEAGE_HOST=127.0.0.1
AUTHLINEAGE_SECRET_KEY=change-this-to-a-cryptographically-secure-random-secret
AUTHLINEAGE_DATABASE_URL=sqlite:///authlineage.db
AUTHLINEAGE_EVIDENCE_DIR=experiments/integrations/evidence_store
```

### Step 5: Initialize Database
Run database migrations:
```bash
python -c "from authlineage.storage.db import get_db; db = get_db(); print('Initialized DB with migrations:', db.applied_migrations)"
```

### Step 6: Start Backend API
```bash
python -m authlineage.api.app
```
The API server will listen on `http://127.0.0.1:5000`. You can verify readiness by probing:
```bash
curl http://127.0.0.1:5000/api/health/ready
```

---

## 3. Frontend Installation & Build

To run or rebuild the web frontend:
```bash
cd frontend
npm install
npm run build
```
To run the frontend in development mode with hot-reloading:
```bash
npm run dev
```
The Vite development server will start on `http://localhost:5173`, automatically proxying API calls to `http://127.0.0.1:5000`.

---

## 4. Running the Test Suite

AuthLineage includes a comprehensive test suite covering unit tests, integration tests, security audits, and Phase 17 acceptance criteria:

```bash
# Run full test suite:
pytest tests/ -q

# Run acceptance tests specifically:
pytest tests/acceptance/phase17/ -v

# Run with coverage report:
pytest --cov=authlineage tests/
```

---

## 5. Docker Production Deployment

For containerized enterprise deployments:

```bash
# Validate Compose configuration:
docker-compose -f docker-compose.prod.yml config

# Start all services (Backend API, Background Workers, PostgreSQL, Nginx):
docker-compose -f docker-compose.prod.yml up -d
```

Services exposed:
- **Web UI & API**: `http://localhost:80` (or `https://localhost:443` with SSL certificates).
- **PostgreSQL Database**: `5432` (internal network).
- **Worker Processes**: Background job execution queue.
