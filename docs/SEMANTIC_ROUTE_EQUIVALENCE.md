# AuthLineage — Semantic Route Equivalence (SRE) Specification

## 1. Research Motivation and Problem Definition

In modern web applications, software evolution continually refactors route structures:
- Routes are renamed (e.g., `/api/docs/{id}` $\rightarrow$ `/api/documents/{id}`).
- Routes are moved or versioned (e.g., `/api/v1/docs/{id}` $\rightarrow$ `/api/v2/docs/{id}`).
- Protected operations are nested under tenant/project hierarchies (e.g., `/api/tenants/{tenant_id}/documents/{document_id}`).
- Operations are aggregated into bulk endpoints (e.g., `POST /api/docs/export` or `POST /api/docs/batch`).
- Duplicate or alternate endpoints are created that return similar data but perform fundamentally different actions (e.g., creating a copy or archiving).

### Why Route-Name Matching Fails
Traditional regression testing relies on static string matching or URL similarity (e.g. edit distance or embedding similarity). This heuristic is fragile:
1. **False Negatives**: A renamed route (`/api/documents/{id}`) or nested route (`/api/tenants/{tid}/docs/{id}`) has high string distance from the original path, causing syntactic scanners to miss re-introduced vulnerabilities entirely.
2. **False Positives**: A route like `POST /api/docs/{id}/duplicate` has nearly identical path structure to `/api/docs/{id}`, but performs a different state lifecycle operation (entity cloning vs. read).
3. **Circular Reasoning**: Probing candidates with attack payloads to see if they are leaky couples route equivalence to security posture. A secure candidate endpoint would appear "different" from an insecure original endpoint.

**AuthLineage Semantic Route Equivalence (SRE)** solves this through **Behavioral Equivalence under Legitimate Control Probes**.

---

## 2. SRE Architecture

```mermaid
flowchart TD
    W[Witness: Protected Op, Canary, Target ID, Legit Principal] --> CandGen[Candidate Routes in Later Release]
    CandGen --> IterCandidates[Iterate Candidate Route]
    
    subgraph SRE_Evaluation["SRE Matching Engine (Legitimate Principals Only)"]
        IterCandidates --> E1_Check{E1: Method Compatible?}
        E1_Check -- No --> RejectE1[REJECT: Incompatible Method]
        E1_Check -- Yes --> Norm[Normalize Path / Bind Parameters / Bulk Payload]
        Norm --> Probe[Probe Later Target with Legitimate Principal]
        Probe --> StateRestore[Guaranteed State Restoration]
        Probe --> ObsEffects[Capture Observed Effects & Diff]
        
        ObsEffects --> E2_Check{E2: Resource Identity Bound?}
        E2_Check -- No/Indet --> AbstainE2[UNKNOWN / ABSTAIN]
        E2_Check -- Yes --> E5_Check{E5: Effect Kind Equality?}
        E5_Check -- No --> RejectE5[REJECT: Effect Mismatch]
        E5_Check -- Yes --> E6_Check{E6: Transition Class Equality?}
        E6_Check -- No --> RejectE6[REJECT: Transition Class Mismatch]
        
        E6_Check -- Yes --> SoftScore[Compute Soft Score: E4 Schema + Column Similarity]
        SoftScore --> ThresholdCheck{Score >= Threshold?}
        ThresholdCheck -- Yes --> MatchDec[MATCH]
        ThresholdCheck -- No --> WeakDec[WEAK]
    end
    
    MatchDec --> Agg[Aggregate Outcome]
    WeakDec --> Agg
    RejectE1 --> Agg
    RejectE5 --> Agg
    RejectE6 --> Agg
    AbstainE2 --> Agg
    
    Agg --> FinalOutcome{Aggregate Outcome}
    FinalOutcome --> O_Matched[MATCHED]
    FinalOutcome --> O_Weak[MATCHED_WEAK]
    FinalOutcome --> O_NotFound[NOT_FOUND_VERIFIED]
    FinalOutcome --> O_Abstain[ABSTAIN]
```

---

## 3. Strict Legitimate-Only Probing Invariant

A foundational research integrity requirement of SRE is **Non-Circularity**:
- Probes dispatched during SRE matching use **ONLY legitimate principals** (e.g. the resource owner).
- Attack principals and flip-set classes are **NEVER** dispatched to determine route equivalence.
- Route equivalence answers: *"Does this endpoint perform the same operation on the same resource for an authorized user?"*
- Whether an endpoint leaks data to an unauthorized caller is evaluated strictly by the downstream regression detector, never by the route matcher.

---

## 4. Hard Constraints vs. Soft Evidence

| Constraint / Evidence | Type | Description | Failure Action |
| :--- | :--- | :--- | :--- |
| **E1: Method Compatibility** | Hard | HTTP method must be semantically compatible with the operation kind | Reject |
| **E2: Resource Identity Binding** | Hard | Legitimate probe must touch the *same* canary entity, not an unlinked copy | Reject / Abstain |
| **E5: Effect-Kind Equality** | Hard | Observed effect kind must equal witness effect kind (read, update, delete) | Reject |
| **E6: Transition-Class Equality** | Hard | Observed resource lifecycle transition must match (none, field-update, delete) | Reject |
| **E4: Response Schema Similarity** | Soft | Jaccard similarity across response JSON structural keys | Weighted Score |
| **Column-Set Similarity** | Soft | Jaccard similarity of modified column sets for mutations | Weighted Score |

**Non-Negotiable Rule**: Soft evidence can **never** override a failed hard constraint. If any hard constraint fails, the candidate is rejected regardless of high response similarity.

---

## 5. Bulk and Nested Route Handling

### Bulk Endpoints
APIs often collapse individual resource operations into bulk export or batch query handlers:
- Routes matching `bulk`, `batch`, or `export` with method `POST` or `GET` are automatically recognized.
- The witness `target_id` is encapsulated into a collection query: `{"ids": [target_id]}`.
- Hard constraints verify that the bulk handler discloses the canary without mutating or duplicating state.

### Nested Routes
Complex REST APIs nest resources under ownership hierarchies:
- E.g., `/api/tenants/{tenant_id}/documents/{document_id}`
- SRE extracts path parameter templates and binds `document_id` to `target_id`.
- Contextual parent identifiers (e.g. `tenant_id`) are resolved from witness fixture context (e.g. tenant `t0`).
- If parent parameters cannot be resolved from legitimate context, SRE fails safely by marking the candidate `UNKNOWN`, leading to `ABSTAIN`.

---

## 6. Typed Outcomes

SRE produces exactly four typed outcomes:

1. **`MATCHED`**: At least one candidate passed all hard constraints and achieved a soft score $\ge \tau$ (default 0.5).
2. **`MATCHED_WEAK`**: All hard constraints passed, but soft evidence scored below $\tau$.
3. **`NOT_FOUND_VERIFIED`**: All candidate routes were successfully instantiated, probed, and rejected by hard or soft constraints. (Does *not* mean "no regression"; it indicates the operation is absent from the scanned surface).
4. **`ABSTAIN`**: One or more candidates could not be instantiated or legitimate control execution crashed/erred. Prevents false negatives resulting from infrastructure failure.

