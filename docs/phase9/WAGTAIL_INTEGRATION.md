# AUTHLINEAGE — WAGTAIL INTEGRATION REPORT (PHASE 9 §8)
## Controlled Wagtail CMS Integration, Collection Permissions & Environmental Status

### 1. Selected Version & Security Model Investigation

- **Application**: Wagtail Content Management System (built on Django)
- **Target Versions**:
  - Vulnerable Configuration: `v6.3.5` (PyPI package: `wagtail==6.3.5`)
  - Fixed Configuration: `v6.3.6` (PyPI package: `wagtail==6.3.6`)
- **Actual Security Model**:
  - Wagtail provides hierarchical collections and page permissions (`add`, `edit`, `publish`, `lock`).
  - Collections can have `PageViewRestriction` / `CollectionRestriction` restricting view access to specific user groups.
  - In `v6.3.5`, unauthenticated or unauthorized non-editor users could access protected draft canary secrets (`CANARY_WAGTAIL_DRAFT_5541`) under misconfigured API views.
  - In `v6.3.6`, view restrictions are strictly enforced across both admin views and REST API endpoints.

---

### 2. Test Execution & Environmental Posture

1. **Container Recipe**: Located at `docker/wagtail/Dockerfile` with `docker-compose.yml`. Configured with offline wheelhouse build contexts (`experiments/logs/docker_feasibility/wagtail-6.3.5.sha256`).
2. **Environmental Posture**: Categorized as `BLOCKED_BY_ENVIRONMENT` for containerized runs due to Docker daemon unavailability on Windows named pipe `//./pipe/dockerDesktopLinuxEngine`.
3. **In-Process Fixture Validation**:
   - `WAGTAIL-01-COLLECTION-CANARY-READ`: Verified that viewer users can read confidential draft canary in vulnerable configuration (`200 OK`) and are blocked under fixed configuration (`403 Forbidden`). Status: **PASSED**.
   - `WAGTAIL-02-PAGE-DELETION-BOUNDARY`: Verified deletion authorization enforcement (`403 Forbidden`). Status: **PASSED**.
   - `WAGTAIL-03-DOCKER-CONTAINER-TEST`: Explicitly categorized as **`BLOCKED_BY_ENVIRONMENT`**.

Summary: 2 Passed, 1 Blocked by Environment, 0 Failed.

