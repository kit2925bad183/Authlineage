# AUTHLINEAGE — INSTALLATION AND DEPLOYMENT GUIDE

### 1. Prerequisites

- Python 3.12, 3.13, or 3.14 (x86_64 or ARM64)
- Node.js v18+ and npm (for frontend building)
- SQLite 3.35+ (bundled with standard Python distribution)
- Optional: Docker CLI 24+ and Docker Engine daemon (for container isolation)

### 2. Standalone Installation

```bash
# Clone the repository
git clone https://github.com/authlineage-research/authlineage.git
cd authlineage

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # Or .venv\Scripts\Activate.ps1 on Windows

# Install python dependencies in editable mode
pip install -e .

# Verify installation with test suite
pytest tests/ -q
```

### 3. Running Backend Services & Frontend UI

```bash
# Terminal 1: Launch FastAPI Backend
uvicorn authlineage.api.app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Build & Preview React Frontend Dashboard
cd frontend
npm install
npm run build
npm run preview -- --port 3000
```

Access the dashboard at `http://localhost:3000` and API documentation at `http://localhost:8000/docs`.

