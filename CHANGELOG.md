# AuthLineage Changelog

All notable changes to this project across development phases are documented in this file.
The format is based on Keep a Changelog, and this project adheres to Semantic Versioning.

---

## [1.0.0-rc1] - 2026-11-26 (Phase 17)
### Added
- **Independent Validation & Real-World Evaluation Suite**:
  - Research specification freeze document (`docs/phase17/RESEARCH_SPECIFICATION.md`).
  - Controlled experiment report analyzing 210 cases across 7 methods (`docs/phase17/CONTROLLED_EXPERIMENT_REPORT.md`).
  - Rigorous statistical validation with cluster sign-flip permutation tests ($p = 9.9999 \times 10^{-6}$) and 95% bootstrap intervals (`docs/phase17/STATISTICAL_VALIDATION.md`).
  - Real application evaluation on Flask 3.1.3, Django 5.1.3, MLflow 3.11, and Wagtail 6.3.6 (`docs/phase17/REAL_APPLICATION_EVALUATION.md`).
  - Forensic finding verification taxonomy and evidence store audit (`docs/phase17/REAL_WORLD_FINDING_VERIFICATION.md`).
  - Independent review package with `INDEPENDENT_REVIEW_PENDING` protocol (`docs/phase17/INDEPENDENT_REVIEW_PACKAGE.md`).
  - Final security validation covering authentication, RBAC, and SSRF bounds (`docs/phase17/FINAL_SECURITY_VALIDATION.md`).
  - Performance evaluation of probe budgets, memory RSS, and latencies (`docs/phase17/PERFORMANCE_EVALUATION.md`).
  - User acceptance testing across 12-step user journeys and responsive viewports (`docs/phase17/USER_ACCEPTANCE_REPORT.md`).
  - Research artifact guide with manifest and checksums (`docs/phase17/RESEARCH_ARTIFACT_GUIDE.md`).
  - Release candidate QA checklist (`docs/phase17/RELEASE_CANDIDATE_CHECKLIST.md`).
- **Release Readiness API**:
  - `GET /api/v1/release-readiness` endpoint in backend API reporting structured verification statuses across all 10 criteria.
- **Frontend Release Readiness Dashboard**:
  - `ReleaseReadinessPage` in modern enterprise UI showing domain checklists, audit cards, pass/pending pills, and direct report links.
- **Phase 17 Acceptance Tests**:
  - Acceptance tests in `tests/acceptance/phase17/` verifying reproducibility, statistical significance, evidence store integrity, and release candidate APIs.
- **Root Release Documentation**:
  - `INSTALLATION.md`, `LICENSE` (Apache 2.0), `CITATION.cff`, `CHANGELOG.md`.

---

## [0.16.0] - 2026-11-25 (Phase 16)
### Added
- Enterprise multi-tenant workspaces and RBAC with 5 granular roles.
- PBKDF2-HMAC-SHA256 authentication with progressive brute-force lockout.
- Resilient background worker pool with heartbeats, retries, and dead-letter queues.
- Automated backup engine with disaster recovery verification cycles.
- Prometheus-compatible system metrics (`/api/metrics`) and health probes (`/api/health/live`, `/api/health/ready`).
- Docker Compose production stack with Nginx SSL reverse proxy configuration.

---

## [0.15.0] - 2026-11-24 (Phase 15)
### Added
- Advanced security intelligence engine and cross-release graph analytics.
- Explainable AI-assisted investigation engine with ground-truth verification guardrails.
- Cross-release authorization diff visualizer.

---

## [0.13.0] - 2026-11-23 (Phase 13 & 14)
### Added
- Continuous authorization regression monitoring workflows for CI/CD pipelines.
- Framework adapters for Flask, Django, FastAPI, and generic OpenAPI specs.
- Live HTTP socket probing and SQLite snapshot restore engine.

---

## [0.11.0] - 2026-11-22 (Phase 11 & 12)
### Added
- Complete enterprise UI/UX frontend redesign in React 18, Vite, and TailwindCSS.
- Infographic visualization widgets, donut charts, and interactive route mapping graphs.
- High-density security dashboard and audit log explorer.

---

## [0.10.0] - 2026-11-21 (Phase 10)
### Added
- Controlled empirical benchmark evaluation on 30 application instances (210 cases).
- 4-Class Policy Evolution Triage engine (`ACCIDENTAL_REGRESSION`, `INTENDED_CHANGE`, `NO_RELAXATION`, `UNCERTAIN`).
- Initial academic manuscript draft and reproducible artifact generation.
