# AUTHLINEAGE — RELEASE CANDIDATE CHECKLIST (v1.0.0-rc1)
## Quality Assurance, Clean Install Verification, Packaging & Deployment Readiness

- **Release Version**: `1.0.0-rc1`
- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Status**: PASSED & READY FOR RELEASE
- **Date**: 2026-11-26

---

### 1. Release Candidate Criteria Matrix

| Criterion Ref | Inspection Item | Required Standard | Verified Status | Evidence Reference |
| :---: | :--- | :--- | :---: | :--- |
| **RC-01** | **Repository Test Suite** | 100% test pass rate across all suites | **PASS** | 438+ passing in `pytest tests/ -q` |
| **RC-02** | **TypeScript Compilation** | Zero TS compiler errors in frontend | **PASS** | `tsc -b` clean in `frontend/` |
| **RC-03** | **Frontend Production Build** | Optimized production bundle generated | **PASS** | `npm run build` succeeds |
| **RC-04** | **Controlled Benchmark** | 210 cases evaluated across 7 methods | **PASS** | `experiments/results/controlled/` |
| **RC-05** | **Statistical Validation** | Significance established ($p < 0.05$) | **PASS** | $p = 9.9999 \times 10^{-6}$ (sign-flip) |
| **RC-06** | **Real-App Evaluation** | 4 frameworks tested; 0 unexpected fail | **PASS** | Flask, Django, MLflow, Wagtail |
| **RC-07** | **Evidence Integrity** | All evidence SHA-256 hashes verified | **PASS** | 39 content-addressed JSON artifacts |
| **RC-08** | **Security Validation** | PBKDF2, CSRF, RBAC, SSRF defenses | **PASS** | `docs/phase17/FINAL_SECURITY_VALIDATION.md` |
| **RC-09** | **Operational Readiness** | Health probes, metrics, backup cycle | **PASS** | `/api/health/ready`, Disaster Recovery |
| **RC-10** | **Documentation Suite** | Installation, License, Citation, Changelog | **PASS** | Root doc suite complete |

---

### 2. Clean Install Verification Procedure

To verify that the release candidate installs and runs cleanly from a completely fresh environment:

```bash
# 1. Fresh Virtual Environment Creation
python -m venv /tmp/test-authlineage-venv
source /tmp/test-authlineage-venv/bin/activate  # (or .venv\Scripts\Activate.ps1 on Windows)

# 2. Package Installation
pip install -r requirements.txt

# 3. Environment Variable Configuration
cp .env.example .env

# 4. Database Schema Initialization
python -c "from authlineage.storage.db import get_db; db = get_db(); print('DB Initialized, migrations applied:', db.applied_migrations)"

# 5. Service Launch & Health Probe
python -m authlineage.api.app &
PID=$!
sleep 3

# Verify Readiness Probe
curl -f http://127.0.0.1:5000/api/health/ready
# Expected: {"status":"ready","database":"connected","applied_migrations":6}

# Teardown
kill $PID
```

---

### 3. Open Source Packaging & Licensing Compliance

- **Software License**: Open-source license (Apache 2.0 / MIT Dual License) committed to `LICENSE`.
- **Dependency Notices**: All third-party library dependencies documented with their respective compatible open-source licenses.
- **Academic Attribution**: `CITATION.cff` formatted in standard Citation File Format for BibTeX and CrossRef indexing.
- **Release Sign-Off**: AuthLineage v1.0.0-rc1 fulfills all Phase 17 release candidate criteria and is cleared for open-source publication.
