# AUTHLINEAGE — MLFLOW INTEGRATION REPORT (PHASE 9 §6)
## Controlled Experiment Tracking Server Integration, Access Control Boundaries & Docker Verification

### 1. Selected Version & Security Model Investigation

- **Application**: MLflow Tracking Server (built on Flask)
- **Target Versions**:
  - Vulnerable Configuration: `v3.10.1` (PyPI package: `mlflow==3.10.1`)
  - Fixed Configuration: `v3.11.1` (PyPI package: `mlflow==3.11.1`)
- **Actual Security Model**:
  - MLflow native basic-auth provides experiment-level permissions (`READ`, `EDIT`, `MANAGE`, `NO_PERMISSIONS`).
  - In `auth.ini`, the `default_permission` setting defines fallback access when no explicit grant exists.
  - In `v3.10.1`, permissive configuration allowed cross-experiment inspection of proprietary run artifacts and model weights.
  - In `v3.11.1`, restrictive default permissions and explicit ownership checks prevent unauthorized users from retrieving experiment canary secrets (`CANARY_MLFLOW_WEIGHTS_9281`).

---

### 2. Test Execution & Environmental Posture

Both containerized recipes and in-process standalone fixtures were constructed:
1. **Container Recipe**: Located at `docker/mlflow/Dockerfile` with `docker-compose.yml`. Configured with offline wheelhouse build contexts and cryptographic hashes (`experiments/logs/docker_feasibility/mlflow-3.10.1.sha256`).
2. **Environmental Posture**: Because the Docker daemon is offline on this host (`failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`), containerized runtime testing is categorized as `BLOCKED_BY_ENVIRONMENT`.
3. **In-Process Fixture Validation**:
   - `MLFLOW-01-EXP-CANARY-READ`: Verified that unauthorized users can access `CANARY_MLFLOW_WEIGHTS_9281` under vulnerable policy (`200 OK`) and are blocked under fixed policy (`403 Forbidden`). Status: **PASSED**.
   - `MLFLOW-02-EXP-DELETE-BOUNDARY`: Verified deletion authorization enforcement (`403 Forbidden`). Status: **PASSED**.
   - `MLFLOW-03-DOCKER-CONTAINER-TEST`: Explicitly categorized as **`BLOCKED_BY_ENVIRONMENT`**.

Summary: 2 Passed, 1 Blocked by Environment, 0 Failed.

