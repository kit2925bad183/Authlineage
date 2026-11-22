# AuthLineage — Phase 4 Implementation Report
## Execution Engine and Effect Oracle

- **Phase**: 4
- **Modules**: `authlineage.execution`, `authlineage.oracle`
- **Specification**: Phase 4 §D2, §E2 C8
- **Date**: November 22, 2026
- **Test Status**: 52/52 Phase 4 tests passed; 203/203 total platform tests passed.

---

## 1. Executive Summary

Phase 4 delivers the core execution and verification backbone of AuthLineage:
1. **Execution Engine (`authlineage.execution`)**:
   - `InProcessTarget`: Drives in-memory Flask WSGI test client applications with sub-millisecond execution, complete HTTP verb support (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), custom header synthesis, test principal header management (`_principal_headers`), and `X-User` simulation.
   - `SandboxHttpTarget`: Drives networked HTTP endpoints via `httpx.Client`, strictly guarded by `assert_sandbox_host`.
   - `assert_sandbox_host`: Fail-closed network safety filter rejecting public IPs, cloud instance metadata IPs (`169.254.169.254`), non-resolvable hostnames, and unsafe redirects.
2. **Effect Oracle (`authlineage.oracle`)**:
   - 5-category classification model evaluated in strict priority order: `AUTHN_FAIL` $\rightarrow$ `APP_ERROR` $\rightarrow$ `ALLOWED_EFFECT` $\rightarrow$ `AUTHZ_DENY` $\rightarrow$ `INCONCLUSIVE`.
   - Critical research rule: HTTP 200 without verified canary disclosure or store delta is strictly classified as `INCONCLUSIVE` (never `ALLOWED_EFFECT`).
   - Multi-encoding canary detection: plaintext, base64, urlsafe-base64, hex, and nested reverse base64 decoding.
   - State mutation and deletion diff detection with explicit target ID tracking.
   - Differential existence leakage detection (403 on existing resource vs. 404 on absent resource).
   - Independent verification engine (`authlineage.oracle.sqlcheck`) providing per-row cross-verification and agreement reporting.
3. **State Restoration Lifecycle (`execute_with_lifecycle`)**:
   - Guaranteed non-contamination transaction cycle:
     $$\text{SNAPSHOT} \longrightarrow \text{PROBE} \longrightarrow \text{DIFF} \longrightarrow \text{RESTORE} \longrightarrow \text{VERIFY}$$
   - State rollback is guaranteed via a `try ... finally` block, raising `StateRestorationError` if rollback fails.

---

## 2. Implemented Modules

```text
authlineage/
  execution/
    __init__.py          # Clean public exports
    exceptions.py        # UnsafeTargetError, StateRestorationError, ExecutionError, etc.
    safety.py            # assert_sandbox_host, validate_redirect_target
    targets.py           # Observation, RestorationResult, ExecutionTarget, InProcessTarget, SandboxHttpTarget
    executor.py          # execute_with_lifecycle orchestrating state preservation
  oracle/
    __init__.py          # Clean public exports
    oracle.py            # classify, OracleResult, 5-category evaluation engine
    effects.py           # disclosure_effects, mutation_effects, deletion_effects, differential_leakage_effects
    fingerprints.py      # Denial and error pattern matchers
    sqlcheck.py          # Independent per-row mutation and deletion verification

tests/
  unit/
    execution/
      test_safety.py     # 9 unit tests for network isolation and IP allowlisting
      test_targets.py    # 8 unit tests for InProcessTarget and SandboxHttpTarget
    oracle/
      test_oracle_classification.py  # 18 unit tests for 5-category priority and encodings
      test_sqlcheck.py   # 11 unit tests for independent SQL verification & agrees()
  integration/
    execution/
      test_state_restoration.py      # 6 integration tests for the full 5-stage lifecycle
```

---

## 3. Test Verification & Coverage

### Phase 4 Test Suite Results
```text
tests/unit/execution/test_safety.py                9 passed
tests/unit/execution/test_targets.py               8 passed
tests/unit/oracle/test_oracle_classification.py   18 passed
tests/unit/oracle/test_sqlcheck.py                11 passed
tests/integration/execution/test_state_restoration.py  6 passed
------------------------------------------------------------
Phase 4 Total:                                    52 passed (1.90s)
```

### Full Platform Regression Results
```text
tests/unit/core/                                  40 passed
tests/unit/adapters/                              41 passed
tests/integration/adapters/                       70 passed
tests/unit/execution/                             17 passed
tests/unit/oracle/                                29 passed
tests/integration/execution/                       6 passed
------------------------------------------------------------
Platform Total:                                  203 passed (67.18s)
```

---

## 4. Architectural Invariants Enforced

1. **Non-Contamination Guarantee**: Every probe modifies only a transient state snapshot that is rolled back in `finally`, leaving subsequent probes a pristine initial environment.
2. **Strict Host Safety**: Network calls reject cloud metadata endpoints (`169.254.169.254`) and external public routable IPs, ensuring tests run in isolated sandboxes.
3. **Research Integrity**: HTTP 200 without canary or diff proof is never treated as an authorization breach, preventing false positive inflation in benchmark scoring.
4. **Credential Isolation**: Secrets and tokens are converted to transient headers without logging raw credentials in observation telemetry.

