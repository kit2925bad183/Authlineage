# AUTHLINEAGE — INTEGRATION LIMITATIONS & RESEARCH INTEGRITY (PHASE 9 §10, §20)
## Honest Delineation of Environmental Constraints, Evidence Levels & Non-Supported Capabilities

### 1. Distinction Between Evidence Levels

AuthLineage maintains strict scientific integrity by never conflating different tiers of evidence:

1. **Controlled Synthetic Benchmark (Phase 7–8)**:
   - Evaluates statistical power, SRE recall, and triage accuracy across 50 mutated synthetic scenarios.
   - Provides statistical confidence intervals and sign-flip permutation tests under controlled conditions.
2. **Framework Integration Testing (Phase 3 & Phase 9)**:
   - Tests framework adapter introspection against real Werkzeug URL maps and Django 5.1.3 URLconf trees.
   - Verifies route normalization, converter parameter extraction, and method extraction.
3. **Real Application Integration Testing (Phase 9)**:
   - Evaluates actual multi-tenant Flask and Django applications with live SQLite databases, real HTTP socket probing, and observable effect classifications.
4. **Containerized Production Deployments (Docker)**:
   - Validates multi-container internal networks, pinned base images, and offline wheelhouse builds.

---

### 2. Environmental Limitations on the Current Host

| Subsystem | Constraint / Limitation | Root Cause | Handling & Impact |
| :--- | :--- | :--- | :--- |
| **Docker Engine** | Docker daemon offline (`npipe:////./pipe/dockerDesktopLinuxEngine`). | Docker Desktop Linux engine was not running in the Windows host environment during testing. | Containerized tests (`MLFLOW-03`, `WAGTAIL-03`) are explicitly recorded as `BLOCKED_BY_ENVIRONMENT`. Zero fabricated success results. |
| **Database Backends** | Relational tests executed against SQLite with WAL rather than distributed PostgreSQL/MySQL. | Local reproducible test runner without external cloud database dependencies. | State snapshot/restore cycles verified via SQLite backup API. Distributed database transactional rollbacks remain future work. |
| **Async Web Frameworks** | ASGI frameworks (FastAPI, Starlette, Django Channels) evaluated at route/model level, not via live Daphne/Uvicorn sockets. | Primary framework adapters focus on WSGI Flask and Django. | Native ASGI adapter expansion is documented as a roadmap capability. |

