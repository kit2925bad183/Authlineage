# AUTHLINEAGE — THREATS TO VALIDITY
## Detailed Epistemological and Experimental Threat Assessment

**Document Version**: 1.0.0-final  
**Date**: 2026-11-23  
**Authors**: AuthLineage Research Team  

---

### 1. Construct Validity

- **Threat**: *Do observed HTTP responses and database diffs genuinely measure authorization regressions?*
- **Mitigation**: Rather than relying on superficial HTTP status codes (which can be masked by 200 OK error responses or 500 unhandled exceptions), AuthLineage combines:
  1. Cryptographic canary token tracking (verifying actual tenant data exposure).
  2. Byte-level database state differential tracking via SQLite Online Backup and WAL truncation.
  3. Physical table row count increments/decrements.
  This ensures that a reported relaxation corresponds to an observable, authentic security bypass.

---

### 2. Internal Validity

- **Threat**: *Could ground truth be leaked to evaluation methods, or could shared random seeds induce artificial correlation?*
- **Mitigation**:
  - Ground truth labels are strictly isolated from the testing pipeline; evaluation methods receive only the application endpoints, schemas, and credentials.
  - Instance clustering is enforced across all 30 benchmark seeds. Statistical significance is computed using **whole-cluster sign-flip permutation tests** ($B=100,000$) and cluster-level bootstrap resampling ($B=10,000$), preventing intra-cluster dependency bias from artificially deflating $p$-values.
  - State isolation is enforced by restoring SQLite databases after every mutative probe, preventing side-effect accumulation across test cases.

---

### 3. External Validity & Generalizability

- **Threat**: *Do findings on synthetic benchmarks and four web frameworks generalize to arbitrary enterprise production codebases?*
- **Explicit Limitations & Boundary Conditions**:
  - The controlled benchmark (210 cases) models specific route transformation patterns (renaming, moving, versioning, bulk conversion, archiving). While representative of common API evolution patterns, real-world applications possess diverse business logic, asynchronous task queues (Celery, Kafka), and third-party microservice dependencies.
  - Dynamic route generation (e.g. routes constructed via dynamic metaprogramming or arbitrary regex routers) may evade static framework adapter extraction without runtime tracing.
  - The triage rules depend on the presence of software artifacts (commit messages, release notes, test files). If developers relax access controls in production without updating documentation or committing executable tests, the system intentionally classifies the change as `UNCERTAIN` rather than guessing intent.
  - Docker containerized tests were blocked on the evaluation host due to an offline Docker engine daemon. While in-process WSGI and HTTP loopback executions proved framework compatibility, full containerized multi-host deployment remains to be validated in future environments.

---

### 4. Conclusion on Validity

The claims made in the AuthLineage manuscript are strictly bounded by these validity constraints. We do not claim universal detection across all programming languages or zero false positives in uninstrumented enterprise environments; we claim proven, statistically significant advantages over existing differential fuzzing and static change detection within the evaluated problem domain.

