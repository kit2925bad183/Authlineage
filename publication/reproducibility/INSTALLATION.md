# AUTHLINEAGE — INSTALLATION INSTRUCTIONS

### 1. Python Virtual Environment Setup

```bash
# Create isolated Python virtual environment
python -m venv venv

# Activate on Linux/macOS
source venv/bin/activate

# Activate on Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

### 2. Dependency Installation

```bash
# Install core dependencies and test frameworks
pip install -e .

# Or install explicitly:
pip install fastapi uvicorn pydantic pytest pytest-asyncio httpx httpx2 \
    Flask Django python-docx reportlab matplotlib pandas scipy statsmodels pillow
```

### 3. Frontend Dashboard Build (Optional)

```bash
cd frontend
npm install
npm run build
cd ..
```

