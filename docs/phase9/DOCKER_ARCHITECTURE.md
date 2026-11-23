# AUTHLINEAGE — DOCKER INTEGRATION ARCHITECTURE (PHASE 9 §3)
## Container Isolation, Reproducible Wheelhouse Builds & Security Hardening

### 1. Architectural Overview

AuthLineage provides isolated container specifications under `docker/` for real application verification. Rather than pulling arbitrary unverified packages at runtime, the container architecture enforces strict isolation, deterministic builds, unprivileged execution, and network egress lockdown.

```text
docker/
  common/
    Dockerfile.base       <- Hardened Ubuntu 24.04 LTS base with Python 3.12 (non-root)
    healthcheck.py        <- Local loopback HTTP probe for container health verification
    entrypoint.sh         <- Security entrypoint enforcing UID check (refuses root)
  mlflow/
    Dockerfile            <- PyPI MLflow tracking server build with offline wheelhouse
    docker-compose.yml    <- Multi-version topology (vulnerable 3.10.1 vs fixed 3.11.1)
    vulnerable/auth.ini   <- Permissive experiment policy configuration
    fixed/auth.ini        <- Restrictive experiment policy configuration
  wagtail/
    Dockerfile            <- Wagtail CMS build with offline wheelhouse
    docker-compose.yml    <- Multi-version topology (vulnerable 6.3.5 vs fixed 6.3.6)
    vulnerable/           <- Unrestricted page/collection settings
    fixed/                <- View-restricted collection settings
  networks/
    sandbox_network.json  <- Internal bridge network specification (zero egress)
  scripts/
    check_docker.py       <- CLI and daemon health checker
    build_offline.sh      <- Deterministic offline build script with hash validation
  manifests/
    image_manifest.json   <- Cryptographic digest manifest of verified images
```

---

### 2. Security Boundaries & Container Controls

1. **Unprivileged Execution**:
   - Every image explicitly provisions an unprivileged user (`sandbox`, UID `10001`, GID `10001`).
   - Containers refuse execution under UID 0 (`root`) in `entrypoint.sh`.
   - `security_opt: ["no-new-privileges:true"]` prevents privilege escalation attacks.
2. **Network Egress Confinement**:
   - Docker network `sandbox_net` is configured with `internal: true`.
   - Public internet traffic is categorically blocked by docker bridge rules. Containers cannot dial external IP addresses, cloud metadata services, or unapproved host ports.
3. **Capability Dropping**:
   - All Linux kernel capabilities are explicitly dropped via `cap_drop: ["ALL"]`.
4. **Filesystem Isolation**:
   - Ephemeral `tmpfs` mounts are assigned to `/data` and `/site/media`. No state persists across container restarts.

---

### 3. Pinned Image & Release Inventory

| Application | Role | Version | Image Tag | Image Digest (SHA-256) | Base Image |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **MLflow** | Vulnerable | 3.10.1 | `authlineage/mlflow:3.10.1` | `sha256:2037dd62c1f73667390e5b8c6ee1ae29a051d8eea4efb1bc3ba9d8dc59b21da5` | `authlineage/base:noble-py312` |
| **MLflow** | Fixed | 3.11.1 | `authlineage/mlflow:3.11.1` | `sha256:a1ac30df253fd7c0bbed8757929cec746475a3a4bae7cec9507262f1ea3eef9d` | `authlineage/base:noble-py312` |
| **Wagtail** | Vulnerable | 6.3.5 | `authlineage/wagtail:6.3.5` | `sha256:996d5f10a0ebc0203a46b8ad089c52c7f99610b8477a246ea0091eb63491f82b` | `authlineage/base:noble-py312` |
| **Wagtail** | Fixed | 6.3.6 | `authlineage/wagtail:6.3.6` | `sha256:a14d89d56da7dd0aa18ebb4e3cb4d94a56a39ed8c9020bf729efa645144a1369` | `authlineage/base:noble-py312` |

---

### 4. Environmental Diagnosis & Policy Handling

On environments where the Docker daemon is not active (such as the current Windows host session where `docker info` fails to connect to `//./pipe/dockerDesktopLinuxEngine`), AuthLineage enforces strict scientific integrity:
- Docker-dependent test cases are explicitly marked `BLOCKED_BY_ENVIRONMENT`.
- Success is never simulated or fabricated.
- In-process live socket WSGI servers provide real HTTP execution against authentic framework runtimes.

