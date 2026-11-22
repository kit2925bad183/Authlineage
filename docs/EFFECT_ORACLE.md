# AuthLineage Effect Oracle Specification

## 1. Research Motivation and Philosophy

Conventional automated security scanners rely almost exclusively on HTTP response status codes:
- $401 / 403 \implies \text{Blocked}$
- $200 \implies \text{Allowed / Vulnerable}$

In real-world web applications, this naive heuristic suffers from severe failure modes:
1. **False Positives (Bare 200)**: Applications frequently return HTTP 200 with generic JSON status (e.g. `{"status": "ok", "items": []}`) even though no sensitive record was leaked and no record was mutated.
2. **False Negatives (Stealth 404 / Masked Denial)**: Hardened APIs often return 404 Not Found to prevent existence enumeration, or return 200 with an inline permission error (e.g. `{"error": "Access Denied"}`).
3. **Application Errors as Vulnerabilities**: A 500 Internal Server Error caused by an unhandled exception or missing parameter is an error, not an authorization bypass.

**AuthLineage solves this with an Effect-Based Oracle (`authlineage.oracle`).** It evaluates real application side-effects (canary disclosure, store mutation diffs, resource deletion) and correlates them with legitimate control probes.

---

## 2. The 5-Category Classification Model

Every probe execution is classified into exactly one of five mutually exclusive categories, evaluated in strict descending priority:

```mermaid
flowchart TD
    Start[Receive Attack & Control Observations] --> CheckAuthn{Status == 401 or Authn Error?}
    CheckAuthn -- Yes --> Cat1[1. AUTHN_FAIL]
    CheckAuthn -- No --> CheckAppError{Status >= 500 or Crash/Timeout?}
    CheckAppError -- Yes --> Cat2[2. APP_ERROR]
    CheckAppError -- No --> CheckEffects{Canary Disclosed or Store Mutated/Deleted?}
    CheckEffects -- Yes --> Cat3[3. ALLOWED_EFFECT]
    CheckEffects -- No --> CheckAuthzDeny{Status == 403 or Denial Fingerprint or 404 with Valid Control?}
    CheckAuthzDeny -- Yes --> Cat4[4. AUTHZ_DENY]
    CheckAuthzDeny -- No --> Cat5[5. INCONCLUSIVE]
```

### Detailed Classification Rules

1. **`AUTHN_FAIL` (Authentication Failure)**
   - Trigger: HTTP 401 or observation `error == "AUTHN"`.
   - Meaning: Caller failed authentication credentials/tokens. Cannot evaluate authorization policy because the principal identity could not be verified.

2. **`APP_ERROR` (Application Error)**
   - Trigger: HTTP $\ge 500$, network timeout, connection drops, or error traceback fingerprints.
   - Meaning: Target application crashed or failed during processing.

3. **`ALLOWED_EFFECT` (Verified Unauthorized Effect)**
   - Trigger:
     - **Canary Disclosure**: The private canary secret is discovered in the response body across plain, base64, base64url, hex, or nested encodings.
     - **Unauthorized Mutation**: The store diff indicates that fields belonging to the target resource were modified.
     - **Unauthorized Deletion**: The store diff indicates that the target resource was purged.
     - **Independent Check Confirmation**: Secondary SQL check reports mutation/deletion.
   - Meaning: An unauthorized principal successfully read private data or modified backend state.

4. **`AUTHZ_DENY` (Authorization Denial)**
   - Trigger:
     - HTTP 403 Forbidden.
     - Denial fingerprint matches in response text (e.g., `"permission denied"`, `"forbidden"`, `"unauthorized access"`).
     - HTTP 404 Not Found **when** the legitimate control probe proves the resource exists and is accessible by an authorized principal.
   - Meaning: Access control policy successfully prevented the unauthorized operation.

5. **`INCONCLUSIVE` (Insufficient / Ambiguous Evidence)**
   - Trigger: HTTP 200 without verified canary disclosure or store diff; or HTTP 404 when control is also 404.
   - **Critical Research Integrity Rule**: Status 200 without verified effect is strictly `INCONCLUSIVE`. It is never treated as an authorization bypass.

---

## 3. Side-Effect Detection Mechanisms

### A. Secret Canary Disclosure (`disclosure_effects`)
Private resources in the benchmark application contain randomly generated high-entropy canary tokens. The oracle inspects response bodies against multiple encodings:
- Plaintext string search.
- Base64 encoding: `base64.b64encode(raw)`.
- URL-safe Base64: `base64.urlsafe_b64encode(raw).rstrip("=")`.
- Hexadecimal encoding: `raw.hex()`.
- Nested/Reverse Base64 regex scanning: discovers base64 chunks embedded in JSON strings.

### B. State Mutation & Deletion Diffs (`mutation_effects`, `deletion_effects`)
The diff engine tracks modifications to target entity IDs:
- Field modifications are mapped to explicit column names.
- Complete entity purges are flagged as deletions.

### C. Differential Existence Leakage (`differential_leakage_effects`)
If an unauthorized attacker receives `403 Forbidden` when querying an existing document, but receives `404 Not Found` when querying a non-existent document, the API leaks resource existence. The oracle identifies this disparity.

---

## 4. Independent Verification (`authlineage.oracle.sqlcheck`)

To eliminate single-point-of-failure bias in the primary diff engine, AuthLineage incorporates an independent per-row verification layer:
- `independent_mutation_check(before, after, target_id)` computes row-level deltas through an independent code path.
- `agrees(main_effects, indep)` validates that the primary oracle and independent checker reach identical conclusions regarding mutations and deletions.
- If disagreement occurs, `OracleResult.agreement` is set to `False` for human audit.

