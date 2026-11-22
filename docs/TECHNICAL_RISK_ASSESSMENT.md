# AuthLineage: Technical Risk Assessment

**Project:** AuthLineage (Authorization Regression Intelligence Platform)  
**Document ID:** `docs/TECHNICAL_RISK_ASSESSMENT.md`  
**Date:** 2026-11-22  
**Status:** COMPLETE (Phase 0 Review)  

---

## 1. Executive Summary

This document evaluates the ten key technical and research risk dimensions associated with developing and executing the AuthLineage platform. Every risk is classified by severity (`LOW`, `MEDIUM`, or `HIGH`), analyzed for impact on experimental and operational integrity, and paired with an actionable mitigation strategy.

---

## 2. Risk Matrix

| Risk ID | Risk Domain | Severity | Impact Area | Primary Mitigation Strategy |
|---|---|---|---|---|
| **TR-01** | Technical Dependencies | **LOW** | Python runtime & package pinning | Fully pinned `requirements.lock` & `pyproject.toml`, pure standard library fallbacks |
| **TR-02** | Framework Compatibility | **MEDIUM** | AST parsing for Flask / Django / FastAPI | Pure AST route normalization with graceful degradation on unparsable patterns |
| **TR-03** | Docker Availability | **MEDIUM** | Real-app container evaluation | In-process test client as primary evaluation tier; Docker treated as optional real-app gate |
| **TR-04** | Database Requirements | **LOW** | Local storage & transaction rollback | SQLite with WAL mode, thread-safe connection pooling, and in-memory test fixtures |
| **TR-05** | Network Isolation | **HIGH** | Out-of-bounds scanning & egress leaks | Strict `assert_sandbox_host` pre-flight validator + local loopback socket binding |
| **TR-06** | Experimental Reproducibility | **MEDIUM** | Floating point & OS differences | Deterministic PRNG seeding, fixed JSON serialization (`newline="\n"`, sorted keys) |
| **TR-07** | Statistical Validity | **LOW** | Insufficient sample power & pseudo-replication | Cluster-bootstrap resampling (10k resamples) & paired cluster sign-flip permutation tests |
| **TR-08** | Frontend/Backend Integration | **LOW** | API drift & CORS issues | OpenAPI contract adherence, TypeScript interface generation, unified static serving |
| **TR-09** | Security Boundaries | **HIGH** | Canary credential leaks & malicious payloads | Mandatory secret masking in audit logs, read-only witness construction |
| **TR-10** | Research Limitations | **MEDIUM** | Overclaiming generalizability | Explicit labeling of controlled benchmark vs. real-world exploratory evaluation |

---

## 3. Detailed Risk Analysis & Mitigation Plans

### TR-01: Technical Dependencies
- **Classification:** **LOW**
- **Risk Description:** Upstream Python package version changes (e.g., changes between NumPy 2.x and SciPy/Statsmodels, or Pydantic V2 migrations) could break deterministic calculation or data validation.
- **Impact:** Benchmark metric divergence or serialization errors.
- **Mitigation Strategy:**
  - All project dependencies are strictly pinned in `requirements.txt` and frozen in `requirements.lock`.
  - Python runtime target is Python 3.12+ (currently validated on Python 3.14.6 in the local environment).
  - Pydantic V2 models use standard `ConfigDict` and typed validators.
  - Core statistics (permutation tests, bootstrap CIs) are implemented with standard NumPy arrays and fallbacks to standard Python math where appropriate.

### TR-02: Framework Compatibility
- **Classification:** **MEDIUM**
- **Risk Description:** Web application frameworks evolve their routing mechanisms (e.g., Flask blueprint nesting, Django path converters, FastAPI APIRouter dependencies). Introspecting routes via AST or runtime inspection might miss dynamically registered routes or fail on non-standard decorators.
- **Impact:** Incomplete route inventory extraction during the discovery phase.
- **Mitigation Strategy:**
  - Route discovery is split into two complementary mechanisms:
    1. Runtime introspection (inspecting `app.url_map` for Flask or `URLResolver` for Django when the application module is importable).
    2. Static AST parsing for offline source code analysis (`authlineage/discovery/`).
  - AST extractors normalize framework-specific parameter syntax (`<int:id>`, `{id}`, `:id`) into a unified canonical template `{id}`.
  - Extraction confidence score (`confidence` in `Route` model) explicitly flags uncertain AST patterns to prevent silent omissions.

### TR-03: Docker Availability & Daemon Dependency
- **Classification:** **MEDIUM**
- **Risk Description:** In many evaluation environments (CI/CD runners, locked developer workstations, virtual sandboxes), Docker Desktop or the Docker daemon may be inactive, inaccessible due to permission restrictions, or subject to proxy blocks when fetching base images.
- **Current Observation:** Environmental inspection confirmed `docker` CLI version 29.8.1 is installed, but `docker info` indicates the Docker daemon is offline.
- **Impact:** If the platform architecture required Docker to execute benchmark tests, the platform would fail immediately.
- **Mitigation Strategy:**
  - **Decoupled Architecture Rule:** Docker is strictly optional. The entire 210-case controlled benchmark, SRE engine, policy triage, and 88 automated tests execute **in-process** via the WSGI Flask test client.
  - Real-world application targets (e.g., containerized MLflow or Wagtail) are placed behind a runtime Docker gate (`is_docker_available()`). If unavailable, the platform cleanly marks real-world container targets as `PENDING_DOCKER` rather than failing or fabricating outputs.

### TR-04: Database Persistence & Concurrency
- **Classification:** **LOW**
- **Risk Description:** SQLite default locking behavior under concurrent read/write operations can raise `sqlite3.OperationalError: database is locked` during parallel analysis runs.
- **Impact:** Application UI stalls or dropped audit events.
- **Mitigation Strategy:**
  - `authlineage/storage/db.py` enforces SQLite Write-Ahead Logging (`PRAGMA journal_mode=WAL`) and enables foreign key enforcement (`PRAGMA foreign_keys=ON`).
  - Connections use a thread-safe connection context manager with a 30-second busy timeout (`timeout=30.0`).
  - Content-Addressed Evidence is stored as raw JSON files in `data/evidence/` indexed by SHA-256 hashes, keeping heavy binary/text payloads out of the primary relational database.

### TR-05: Network Isolation & Out-of-Bounds Probing
- **Classification:** **HIGH**
- **Risk Description:** An automated security tool designed to send HTTP probes could inadvertently be pointed at a production system, third-party API, or cloud metadata endpoint (`169.254.169.254`), violating ethical, legal, and security boundaries.
- **Impact:** Unauthorized scanning, potential denial of service, legal liability.
- **Mitigation Strategy:**
  - Pre-flight destination validation: Every HTTP request initiated by `SandboxHttpTarget` must pass `assert_sandbox_host(url)` in `authlineage/security/guard.py`.
  - The guard resolves the hostname and verifies against a strict allowlist: loopback addresses (`127.0.0.1`, `::1`, `localhost`), standard RFC 1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), and link-local ranges explicitly designated for isolated Docker bridges.
  - Cloud metadata addresses (`169.254.169.254`) and all public routable IP addresses raise `UnsafeTargetError` immediately, halting probe execution before any TCP connection is initiated.

### TR-06: Experimental Reproducibility
- **Classification:** **MEDIUM**
- **Risk Description:** Cross-platform differences in line endings (CRLF on Windows vs. LF on Linux), floating-point arithmetic rounding, dictionary key ordering, or unseeded random number generation can cause experimental outputs to drift across runs.
- **Impact:** Failure of acceptance tests asserting byte-identical results; research irreproducibility.
- **Mitigation Strategy:**
  - Deterministic pseudo-random number generation: `Random(seed)` and `np.random.RandomState(seed)` are seeded explicitly across all benchmark generators.
  - Canonical JSON encoding: `json.dumps(obj, sort_keys=True, indent=2)` written with explicit `newline="\n"`.
  - Content-addressed hashing: Hashes use UTF-8 encoded bytes of canonical JSON representations.
  - Acceptance test `test_experiment_is_reproducible` verifies that re-running the experiment yields byte-identical output to `per_case.json`.

### TR-07: Statistical Validity & Pseudo-Replication
- **Classification:** **LOW**
- **Risk Description:** In multi-case benchmark suites, multiple test cases generated from the same application template or seed may exhibit correlated outcomes. Treating these instances as independent observations (standard t-test or unclustered standard errors) leads to inflated significance claims.
- **Impact:** Methodological rejection in peer review; overconfident research claims.
- **Mitigation Strategy:**
  - Cluster-aware statistical pipeline: Instances are grouped into clusters by generation seed.
  - Cluster bootstrap: 10,000 resamples resample entire clusters of cases rather than individual cases.
  - Non-parametric cluster sign-flip permutation test: Computes exact paired p-values for headline comparisons between AuthLineage and baseline methods without assuming normality.

### TR-08: Frontend/Backend Integration Drift
- **Classification:** **LOW**
- **Risk Description:** Decoupled React frontend and Flask REST API could drift in parameter naming, schema expectations, or authentication header formats.
- **Impact:** Broken UI interactions, silent client errors, degraded user experience.
- **Mitigation Strategy:**
  - Single source of truth: TypeScript interfaces in `frontend/src/types/index.ts` strictly mirror the Pydantic data schemas in `authlineage/core/models.py`.
  - The Flask application directly serves the compiled frontend assets (`frontend/dist/`), eliminating CORS discrepancies in unified production mode.
  - Automated integration tests (`tests/integration/test_api.py`) validate JSON payloads for every API endpoint.

### TR-09: Security Boundaries & Secret Masking
- **Classification:** **HIGH**
- **Risk Description:** In analyzing authorization flaws, authentication tokens, API keys, session cookies, and target canary values are processed. Storing these in plain text in logs or UI responses creates a severe credential leakage vulnerability.
- **Impact:** Inadvertent credential exposure in evidence files or shared audit reports.
- **Mitigation Strategy:**
  - `mask_sensitive_data()` sanitizes bearer tokens, session identifiers, and canary hashes before persisting to `authlineage.db` or displaying in UI responses.
  - Authorization headers are redacted to `Bearer [REDACTED_TOKEN_16CHARS]` in stored evidence.
  - Canary disclosure strings are tracked by partial cryptographic prefix (e.g., `canary_sec_...[8chars]`).

### TR-10: Research Limitations & Generalizability
- **Classification:** **MEDIUM**
- **Risk Description:** High detection performance on a controlled benchmark ($F_1 = 1.000$) could be misconstrued as evidence of equivalent real-world performance, where custom authorization libraries, microservice RPCs, and external identity providers complicate ground-truth labeling.
- **Impact:** Scientific misrepresentation; loss of research credibility.
- **Mitigation Strategy:**
  - Clear methodological partitioning: All UI screens, exported reports, and research documentation explicitly designate controlled benchmark results as semi-synthetic demonstrations with ground truth known by construction.
  - Real-world application testing is segregated and explicitly qualified with observed caveats and limitations.

