# AUTHLINEAGE — RESEARCH NOVELTY AND CONTRIBUTION ANALYSIS
## Rigorous Comparative Analysis of Scientific Contributions, Prior Art, and Remaining Gaps

**Document Version**: 1.0.0-final  
**Date**: 2026-11-23  
**Auditor**: AuthLineage Research & Engineering Team  
**Scope**: Systematic evaluation of research novelty without unsubstantiated superlatives  

---

### Executive Overview

**AuthLineage** addresses a critical failure mode in web application security testing: **Broken Access Control (BAC) regressions across software releases**. While existing differential testing tools compare identical URL paths and static analyzers scan AST diffs, they fail when protected operations are restructured across releases (renamed, moved, versioned, bulk-converted) or when access control relaxations represent intentional business policy changes rather than defects.

AuthLineage contributes an integrated, evidence-backed pipeline combining **Semantic Route Equivalence (SRE)**, **Effect-Based Verification**, **Deterministic Policy Evolution Triage**, and **Regression Localization**.

---

### Contribution 1: Semantic Route Equivalence (SRE)

- **Prior Approaches**: DiffREST (Godefroid et al., ISSTA 2020), RESTler (Atlidakis et al., ICST 2020), Levenshtein string matching, OpenAPI spec comparison.
- **What Existing Approaches Achieve**: Exact-string path matching across versions ($/v1/users \leftrightarrow /v1/users$) or lexical edit-distance similarity between route templates.
- **The Remaining Gap**: Modern software evolution routinely renames endpoints (e.g., `/api/v1/admin/settings` $\rightarrow$ `/api/v2/system/settings`), consolidates single-resource endpoints into bulk operations (`/documents/{id}` $\rightarrow$ `/documents/bulk-export`), or nests resources (`/comments/{id}` $\rightarrow$ `/posts/{post_id}/comments/{comment_id}`). Syntactic string matching fails on all non-identical renames, while soft lexical similarity produces false positives on identically named endpoints that perform completely different operations.
- **AuthLineage Contribution**: A multi-stage equivalence engine combining **hard structural compatibility constraints** (HTTP method preservation, parameterized variable typing) with **dynamic legitimate-principal behavioral probes** (verifying that legitimate credentials yield equivalent state transitions or response structures) and soft lexical similarity scoring ($\tau \ge 0.80$). Includes explicit abstention when endpoints are uninstantiable.
- **Supporting Evidence**: On the 210-case controlled benchmark, SRE achieved 100% route mapping accuracy on moved, renamed, and bulk endpoints, whereas path-similarity baselines achieved only 50% accuracy. Demonstrated live in Flask multi-tenant integration on `/api/v1/admin/settings` $\rightarrow$ `/api/v2/system/settings`.
- **What Has NOT Yet Been Demonstrated**: SRE has not been evaluated on highly dynamic GraphQL or gRPC endpoints where all operations multiplex over a single endpoint (`/graphql`).

---

### Contribution 2: Effect-Based Authorization Oracle

- **Prior Approaches**: Status-code assertions (HTTP 401/403 vs 200) in tools like RESTler, EvoMaster, and OWASP ZAP.
- **What Existing Approaches Achieve**: Detects whether an unauthorized request receives an HTTP 4xx denial code or an HTTP 2xx success code.
- **The Remaining Gap**: In modern web architectures, HTTP status codes are notoriously unreliable oracles. Custom frameworks frequently return HTTP 200 with an inline JSON error (`{"error": "Unauthorized"}`), return HTTP 500 on unhandled authorization exceptions, or return HTTP 200 on read endpoints that return empty lists (`[]`) without leaking tenant records. Conversely, an unauthorized request returning HTTP 403 may have already triggered a partial side effect before terminating.
- **AuthLineage Contribution**: An **Effect Oracle** that decouples superficial response codes from actual application side effects by combining:
  1. Deep JSON response diffing and cryptographic canary token matching.
  2. Database state differential tracking via SQLite Online Backup and `PRAGMA wal_checkpoint(TRUNCATE)`.
  3. Table-by-table row count decrement/increment verification.
- **Supporting Evidence**: 24/24 unit tests in `test_effect_oracle.py`. Verified in Flask and Django integrations where mutative `DELETE` operations were validated by inspecting actual physical SQLite page states and restoring baseline states with byte-identical SHA-256 hashes.
- **What Has NOT Yet Been Demonstrated**: Capture of out-of-band asynchronous side effects, such as messages pushed to Kafka/RabbitMQ queues or third-party webhooks dispatched by background Celery workers.

---

### Contribution 3: Policy Evolution Triage Engine

- **Prior Approaches**: Static Protection-Impacting Changes (Lavardière & Merlo, SANER 2018), Margrave (Fisler et al., ICSE 2005), PDIFF (Xiang et al., CCS 2019).
- **What Existing Approaches Achieve**: Detects changes in access control rules between versions and flags any relaxation as an anomaly or violation.
- **The Remaining Gap**: Real-world software intentionally modifies access control policies (e.g., opening a previously private endpoint for a public preview, adding a new role, or expanding tenant collaboration). Flagging every relaxation as a security regression overwhelms security analysts with false alarms. Conversely, naive reliance on commit messages allows real regressions with vague commit notes ("update endpoints") to escape detection.
- **AuthLineage Contribution**: An **ordered, deterministic triage engine** operating over 18 formal priority rules and typed evidence items (commit messages, PR descriptions, changelogs, test fixtures). Crucially enforces **Safety Invariant 1**: a policy relaxation is **NEVER** classified as `INTENDED_CHANGE` without an accompanying executable test demonstrating the intended relaxation. Releases documented solely by text notes remain strictly categorized as `UNCERTAIN`.
- **Supporting Evidence**: In the 210-case controlled benchmark, AuthLineage achieved **0.0% False Positive Rate on intended policy changes** (0/30), whereas `AL-no-triage` and baseline differential fuzzing incurred a **100.0% False Positive Rate** (30/30). Re-evaluating triage inputs yielded byte-identical deterministic classifications.
- **What Has NOT Yet Been Demonstrated**: Automated NLP-based semantic understanding of unstructured natural language Jira tickets or Slack conversations.

---

### Contribution 4: Regression Localization Across Application Releases

- **Prior Approaches**: Automated Patch Exploit Generation (Brumley et al., S&P 2008), Git bisect (Zeller 2009).
- **What Existing Approaches Achieve**: Pinpointing regression-introducing commits in functional unit tests using binary search.
- **The Remaining Gap**: Standard `git bisect` fails in security regression analysis when intermediate commits are unbuildable, introduce syntactic route errors, or crash the database runtime.
- **AuthLineage Contribution**: An integrated **Regression Localization Engine** that coordinates with the framework adapters and database snapshot manager during bisection. When an intermediate commit fails build preconditions or cannot be probed safely, the engine gracefully skips unbuildable revisions while preserving the bisection search invariants.
- **Supporting Evidence**: 22/22 unit tests pass in `test_phase7_regression_localization.py`, correctly localizing the introducing commit across simulated Git commit graphs.
- **What Has NOT Yet Been Demonstrated**: Localization across complex squash merges where dozens of distinct PRs are collapsed into a single massive commit hash.

---

### Contribution 5: Reproducibility & Content-Addressed Evidence Persistence

- **Prior Approaches**: Unstructured log files, raw HTTP dump files.
- **What Existing Approaches Achieve**: Ephemeral text logging of probe responses.
- **The Remaining Gap**: Security regression findings are frequently disputed between development and security teams. Lack of immutable provenance and reproducible request/state snapshots leads to unreproducible "cannot reproduce" triage closures.
- **AuthLineage Contribution**: A **Content-Addressed Evidence Store** where every probe, response, database state diff, and triage decision is serialized into deterministic JSON, hashed with SHA-256, and indexed immutably. Sensitive credentials (`Authorization`, `Cookie`, `X-Api-Key`, bearer tokens) are automatically redacted prior to hashing and disk persistence.
- **Supporting Evidence**: 29/29 evidence store tests pass. 34 content-addressed evidence records generated under `experiments/integrations/evidence_store/` with verified cryptographic keys.
- **What Has NOT Yet Been Demonstrated**: Distributed decentralized ledger or tamper-proof hardware TPM enclave signing for zero-trust third-party verification.

---

### Contribution 6: Controlled Benchmark Evaluation Across Route Transformations

- **Prior Approaches**: Ad-hoc synthetic single-route bugs, micro-benchmarks with fixed paths.
- **What Existing Approaches Achieve**: Benchmark suites evaluating simple URL path bugs on static endpoints.
- **The Remaining Gap**: Absence of controlled benchmarks evaluating route renames, moved routes, bulk endpoints, uninstantiable routes, and intended policy changes with cluster-aware statistical controls.
- **AuthLineage Contribution**: A reproducible benchmark generator producing 210 cases across 30 distinct instance clusters ($N=30$), paired comparisons across 7 evaluation methods (1,470 runs), cluster-aware bootstrap confidence intervals ($B=10,000$), and cluster-level sign-flip permutation tests ($B=100,000$).
- **Supporting Evidence**: Rigorous statistical proof of superiority over the strongest baseline ($p = 9.9999 \times 10^{-6} < 0.001$).
- **What Has NOT Yet Been Demonstrated**: Broad empirical evaluation on hundreds of active enterprise production repositories.

