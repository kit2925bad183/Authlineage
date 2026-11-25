# Authorization Analysis Workflow Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. 11-Step Authorization Analysis Pipeline

AuthLineage executes an end-to-end 11-step analysis pipeline to evaluate release-to-release authorization changes without human guesswork:

```mermaid
flowchart TD
    S1["1. Environment Setup & Sandbox Verification"] --> S2["2. Canary Fixture Injection"]
    S2 --> S3["3. Witness Instrumentation"]
    S3 --> S4["4. Release Route Introspection"]
    S4 --> S5["5. Semantic Route Equivalence (SRE) Matching"]
    S5 --> S6["6. Side-Effect Probing"]
    S6 --> S7["7. Oracle Relaxation Classification"]
    S7 --> S8["8. Policy Evolution Evidence Harvesting"]
    S8 --> S9["9. 4-Class Triage Decision"]
    S9 --> S10["10. Regression Localization (Bisection)"]
    S10 --> S11["11. Findings Synthesis & Audit Trail"]
```

### Detailed Pipeline Stages

1. **Step 1: Environment Setup & Sandbox Verification**  
   Target endpoints are checked against `assert_sandbox_host` to guarantee local/loopback isolation and block egress.
2. **Step 2: Canary Fixture Injection**  
   Unique, traceable canary records (e.g. document IDs, secret tokens) are seeded into the target database.
3. **Step 3: Witness Instrumentation**  
   Pre-execution database state is hashed to track state transitions and mutations.
4. **Step 4: Release Route Introspection**  
   Endpoints and handler signatures are extracted for both baseline and candidate releases.
5. **Step 5: Semantic Route Equivalence (SRE) Matching**  
   Candidate routes are aligned against baseline routes using AST handler similarity, template token normalization, and Hungarian matching.
6. **Step 6: Side-Effect Probing**  
   Probes are dispatched under legitimate caller personas to record baseline status codes and database mutation witnesses.
7. **Step 7: Oracle Relaxation Classification**  
   Candidate endpoints are probed under unauthorized / unprivileged personas to detect status relaxation or unexpected DB side-effects.
8. **Step 8: Policy Evolution Evidence Harvesting**  
   Git commits, PR titles, and changelogs are ingested and hashed for polarity evidence.
9. **Step 9: 4-Class Triage Decision**  
   Every detected change is categorized into: `REGRESSION`, `SAFE_TIGHTENING`, `SAFE_REFACTORING`, or `INTENTIONAL_EVOLUTION`.
10. **Step 10: Regression Localization**  
    For verified regressions, binary bisection traces the exact release introducing the vulnerability.
11. **Step 11: Findings Synthesis & Audit Trail**  
    Cryptographically verifiable findings are persisted with reproduction curl commands and remediation guidance.
