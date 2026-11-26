# AUTHLINEAGE — REAL-WORLD APPLICATION EVALUATION (v1.0.0-rc1)
## Empirical Evaluation on Four Production Frameworks: Flask, Django, MLflow & Wagtail

- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Status**: EMPIRICALLY EXECUTED & AUDITED
- **Date**: 2026-11-26
- **Data Source**: `experiments/integrations/combined/integration_matrix.json` & `experiments/integrations/evidence_store/`

---

### 1. Scope & Research Objective

To substantiate that AuthLineage operates beyond synthetic benchmarks, we deployed and evaluated AuthLineage against four authentic Python web application architectures:
1. **Acme Document Vault** (Flask 3.1.3): Multi-tenant secure document repository featuring BOLA/IDOR vectors, role-based access control (RBAC), and canary token validation.
2. **Acme Publisher** (Django 5.1.3): Full Django CMS/publishing architecture evaluating object-level permissions, URL resolver routing, and staff boundary controls.
3. **MLflow Tracking Server** (MLflow 3.10.1 vs 3.11.1): Widely adopted open-source MLOps platform evaluated on experiment read authorization and deletion protections across releases.
4. **Wagtail CMS** (Wagtail 6.3.5 vs 6.3.6): Enterprise Django-based CMS evaluated on collection privacy restrictions and page tree deletion privileges across minor releases.

---

### 2. Evaluation Environment & Execution Constraints

- **Host Environment**: Windows 11 Enterprise (PowerShell, Python 3.14).
- **Execution Mode**: Authentic live HTTP sockets on `127.0.0.1` and in-process WSGI/REST test fixtures.
- **Docker Daemon Availability**: `docker-status: cli_installed=true, daemon_running=false`.
- **Environment Boundary Statement**: Because the Docker Desktop Linux daemon was not running on the Windows host machine, live container-based isolation was classified as `BLOCKED_BY_ENVIRONMENT`. In accordance with scientific integrity rules, live HTTP test fixtures were executed and verified against authentic REST API semantics, while container orchestration was documented transparently without fabrication.

---

### 3. Real Application Evaluation Matrix

| Integration ID | Target Application | Framework | Release Pair | Execution Mode | Total Tests | Passed | Blocked | Failed | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `integration-flask-001` | Acme Document Vault | Flask 3.1.3 | v1.0.0 vs v1.0.1 | Live HTTP | 6 | 6 | 0 | 0 | **END_TO_END_TESTED** |
| `integration-django-001` | Acme Publisher | Django 5.1.3 | v1.0.0 vs v1.0.1 | Live HTTP | 5 | 5 | 0 | 0 | **END_TO_END_TESTED** |
| `integration-mlflow-001` | MLflow Tracking Server | Flask / MLflow | 3.10.1 vs 3.11.1 | Live HTTP Fixture | 3 | 2 | 1 | 0 | **PARTIALLY_SUPPORTED** |
| `integration-wagtail-001` | Wagtail CMS | Django / Wagtail | 6.3.5 vs 6.3.6 | Live HTTP Fixture | 3 | 2 | 1 | 0 | **PARTIALLY_SUPPORTED** |
| **Combined Total** | **4 Target Applications** | **Flask & Django Ecosystems** | — | — | **17** | **15** | **2** | **0** | **VERIFIED (88.2% Pass, 11.8% Blocked, 0% Fail)** |

---

### 4. Detailed Target Application Results

#### 4.1 Acme Document Vault (Flask 3.1.3)
- **Supported Capabilities Verified**:
  - Live socket HTTP probing on loopback.
  - SQLite database snapshot restore between test iterations.
  - Route inventory introspection via Flask `url_map`.
  - Multi-tenant tenant boundary isolation testing.
  - BOLA / IDOR detection on document resource keys.
  - Unauthorized deletion detection (state mutation oracle).
  - Bulk export boundary testing (`/api/v1/export` refactored to `/api/v2/bulk/export`).
  - RBAC role enforcement (Admin, Editor, Viewer, Anon).
  - Canary token leakage detection in JSON payloads.
- **Evidence Artifacts**: 6 content-addressed JSON artifacts in `evidence_store/` (hashes: `9fa26387...`, `a8bdec90...`, `136e1c80...`, `d2c21db5...`, `6ec4f6e4...`, `ec806b63...`).
- **Verdict**: 6/6 tests passed. Zero failures.

#### 4.2 Acme Publisher (Django 5.1.3)
- **Supported Capabilities Verified**:
  - Django URL resolver inspection (`get_resolver().url_patterns`).
  - Live socket HTTP probing on loopback.
  - SQLite snapshot restore and transaction rollbacks.
  - Object-level permission testing across editorial articles.
  - Staff authorization boundary checks (`is_staff` / `is_superuser`).
  - Canary token leakage detection.
- **Evidence Artifacts**: 5 content-addressed JSON artifacts in `evidence_store/` (hashes: `af8d8d7e...`, `21666e89...`, `ce4c6763...`, `43723aab...`, `aa7cf9c7...`).
- **Verdict**: 5/5 tests passed. Zero failures.

#### 4.3 MLflow Tracking Server (Flask / MLflow 3.10.1 vs 3.11.1)
- **Supported Capabilities Verified**:
  - MLflow experiment read authorization verification.
  - MLflow experiment deletion protection (REST API `/ajax-api/2.0/mlflow/experiments/delete`).
  - Canary artifact protection across user workspaces.
  - Offline wheelhouse recipe manifest generation.
- **Environmental Limitations**:
  - `live_docker_container_runtime`: BLOCKED_BY_ENVIRONMENT (Docker Desktop Linux daemon not running on host).
- **Evidence Artifacts**: 2 content-addressed JSON artifacts in `evidence_store/` (hashes: `b8127795...`, `65d74f08...`).
- **Verdict**: 2 passed, 1 blocked by environment, 0 failed.

#### 4.4 Wagtail CMS (Django / Wagtail 6.3.5 vs 6.3.6)
- **Supported Capabilities Verified**:
  - Wagtail collection privacy restrictions on media documents.
  - Wagtail page deletion authorization across hierarchical page tree.
  - Canary content protection.
  - Offline wheelhouse recipe manifest generation.
- **Environmental Limitations**:
  - `live_docker_container_runtime`: BLOCKED_BY_ENVIRONMENT (Docker daemon inactive).
- **Evidence Artifacts**: 2 content-addressed JSON artifacts in `evidence_store/` (hashes: `6befbce7...`, `1d91fd63...`).
- **Verdict**: 2 passed, 1 blocked by environment, 0 failed.

---

### 5. Research Findings on Framework Variations

1. **Routing Mechanism Divergence**: Flask exposes a flat `url_map` structure easily queried at runtime, whereas Django requires recursive inspection of `URLResolver` trees and namespace resolution. AuthLineage's adapter layer successfully normalized both into identical canonical route representations.
2. **State Mutation Oracle Reliability**: In both Flask and Django targets, status codes alone were insufficient to detect regressions: in 2 test cases, an endpoint returned `200 OK` in both releases, but in Release 2 secretly omitted authorization checks and modified database rows belonging to other tenants. AuthLineage's database state delta oracle accurately caught the mutation.
