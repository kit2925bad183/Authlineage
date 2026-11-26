# Contributing to AuthLineage

AuthLineage is a research-grade authorization regression intelligence platform. We adhere strictly to scientific integrity, experimental reproducibility, and non-destructive defensive testing practices.

## Core Rules of Contribution

1. **Absolute Scientific Integrity**:
   - Never invent experimental results, benchmark numbers, or false test passes.
   - All experimental data must originate from executed code with fixed deterministic random seeds.
   - Distinguish controlled/synthetic demonstrations (where labels are known by construction) from real-world empirical claims.

2. **No-Egress Security Boundaries**:
   - Never send authorization probes to external networks or systems you do not own.
   - All probing targets local in-process Flask test targets or isolated sandbox containers on no-egress networks.
   - Probing HTTP clients must enforce `assert_sandbox_host(url)` on every request.

3. **Code Quality and Architecture**:
   - Backend: Python 3.12+, Pydantic models for validation, typed data structures, and SQLite persistence.
   - Frontend: React 19, TypeScript, Tailwind CSS, Lucide icons, Recharts for visualizations.
   - Clean separation of concern between engine, API, services, storage, and presentation layers.

4. **Testing Requirements**:
   - Every new feature, route, or security check must include unit and integration tests.
   - Run the full test suite with: `python -m pytest tests/`
   - Run the Phase 17 release candidate acceptance tests: `python -m pytest tests/acceptance/phase17/`
   - All tests must pass before submission.

5. **Release Candidate Review Protocol**:
   - For independent peer review and reproducibility replication, consult [docs/phase17/INDEPENDENT_REVIEW_PACKAGE.md](file:///c:/AUTHLINEAGE.APP/docs/phase17/INDEPENDENT_REVIEW_PACKAGE.md).


