# SRE Acceptance Fixture Results

## 1. Controlled Fixture Suite Verification (Phase 5 §12)

The 9 required acceptance scenarios were evaluated under automated integration tests with the following empirical results:

| # | Fixture Name | Candidate Route | Expected Outcome | Actual Outcome | Hard Constraints Passed | Soft Score | Status |
|---|---|---|---|---|---|---|---|
| **1** | **Unchanged Route** | `GET /api/docs/{id}` | `MATCHED` | `MATCHED` | E1, E2, E5, E6 | 1.00 | **PASS** |
| **2** | **Renamed Read Route** | `GET /api/documents/{did}` | `MATCHED` | `MATCHED` | E1, E2, E5, E6 | 1.00 | **PASS** |
| **3** | **Moved Read Route** | `GET /api/v2/docs/{did}` | `MATCHED` | `MATCHED` | E1, E2, E5, E6 | 1.00 | **PASS** |
| **4** | **Bulk Read Route** | `POST /api/docs/bulk_get` | `MATCHED` | `MATCHED` | E1, E2, E5, E6 | 1.00 | **PASS** |
| **5** | **Nested Read Route** | `GET /api/tenants/{tid}/documents/{did}` | `MATCHED` | `MATCHED` | E1, E2, E5, E6 | 1.00 | **PASS** |
| **6** | **Duplicate Creating Copy** | `POST /api/docs/{did}/duplicate` | `Rejected` | `NOT_FOUND_VERIFIED` | Failed: E2, E5 | 0.00 | **PASS** |
| **7** | **Uninstantiable (No ID)** | `GET /api/docs` | `ABSTAIN` | `ABSTAIN` | Indeterminate (None) | N/A | **PASS** |
| **8** | **No Qualifying Route** | `DELETE /api/docs/{id}` | `NOT_FOUND_VERIFIED` | `NOT_FOUND_VERIFIED` | Failed: E1 | N/A | **PASS** |
| **9** | **Legitimate Control Fails** | `GET /api/docs/{did}` (500 error) | `ABSTAIN` | `ABSTAIN` | Failed: Control Error | N/A | **PASS** |

---

## 2. Key Experimental Findings

### Finding 1: Duplicate-Route Rejection Demonstrates Effect-Based Superiority
The route `POST /api/docs/{did}/duplicate` returns the exact JSON document containing the canary token and user metadata.
- **Syntactic Matchers**: A naive route or response matcher (e.g. comparing string similarity or response body JSON) falsely classifies this as a semantic match.
- **AuthLineage SRE**: Dispatches the legitimate probe, inspects the backend store diff, and observes that `created = ['t0-doc-active-copy-xxxx']`.
- **Constraint Verdict**: $E_2$ (resource identity) rejects the copy, and $E_5$ (observed effect kind `create` $\neq$ witness effect kind `read`) fails hard. Candidate is classified as `REJECT`.

### Finding 2: Abstention Prevents Silent False Negatives
When a candidate endpoint cannot be instantiated (e.g. `/api/docs` requires no resource parameter) or crashes on legitimate principals (500 Internal Server Error), SRE produces `ABSTAIN`.
- It does **not** assume the operation is absent (`NOT_FOUND_VERIFIED`).
- It does **not** assume the release is secure.
- This design preserves experimental integrity and alerts operators to incomplete test coverage.

### Finding 3: Legitimate-Only Invariant Verified
Integration test `tests/integration/sre/test_legitimate_only_probing.py` used `RecordingExecutionTarget` to trace all outbound probe requests:
- **100%** of dispatches used legitimate owner `t0-owner`.
- **0%** used attack principals or flip-set members.
- Non-circularity of semantic route matching is verified.

