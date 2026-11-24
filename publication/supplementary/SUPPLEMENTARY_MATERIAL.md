# AUTHLINEAGE — SUPPLEMENTARY MATERIAL
## Architectural Formulas, Triage Formalisms, Evidence Structures, and Benchmark Schemas

**Document Version**: 1.0.0-final  
**Date**: 2026-11-23  
**Authors**: AuthLineage Research Team  

---

### S1. Formal Definitions & Mathematical Model

Let an application release $R \in \mathcal{R}$ be defined as a tuple:
$$R = \langle \mathcal{E}, \mathcal{P}, \mathcal{M}, \Pi \rangle$$
where:
- $\mathcal{E} = \{e_1, e_2, \dots, e_m\}$ is the set of exposed route endpoints.
- $\mathcal{P} = \{p_1, p_2, \dots, p_k\}$ is the set of test principals (identities with role sets).
- $\mathcal{M}$ is the underlying application data model and state storage.
- $\Pi: \mathcal{E} \times \mathcal{P} \rightarrow \{\text{Allow}, \text{Deny}\}$ represents the ground-truth authorization policy governing access.

Each route endpoint $e \in \mathcal{E}$ is defined as:
$$e = \langle \text{method}, \text{path\_template}, \text{params}, \text{handler} \rangle$$
where $\text{method} \in \{\text{GET}, \text{POST}, \text{PUT}, \text{PATCH}, \text{DELETE}\}$.

#### S1.1 The Semantic Route Equivalence (SRE) Scoring Function
Given route $e_1 \in \mathcal{E}_{\text{prior}}$ and $e_2 \in \mathcal{E}_{\text{target}}$, the equivalence score $\text{SRE}(e_1, e_2)$ is defined as:

$$\text{SRE}(e_1, e_2) = \begin{cases} 
0, & \text{if } \neg \text{Compatible}(e_1, e_2) \\
\alpha \cdot \text{BehavioralSim}(e_1, e_2) + (1-\alpha) \cdot \text{LexicalSim}(e_1, e_2), & \text{if Compatible}(e_1, e_2)
\end{cases}$$

where:
1. $\text{Compatible}(e_1, e_2)$ enforces **hard structural constraints**:
   - $\text{method}(e_1) = \text{method}(e_2)$ (or target is documented bulk equivalent).
   - Parameter types of path variables are mutually assignable.
2. $\text{BehavioralSim}(e_1, e_2) \in [0, 1]$ measures observable response structure and state transition under legitimate-principal probing:
   $$\text{BehavioralSim}(e_1, e_2) = \frac{|\text{Keys}(R_1) \cap \text{Keys}(R_2)|}{|\text{Keys}(R_1) \cup \text{Keys}(R_2)|}$$
3. $\text{LexicalSim}(e_1, e_2) \in [0, 1]$ is the normalized token-based Jaccard similarity between path segments.
4. Parameter weights are set to $\alpha = 0.70$ and equivalence threshold $\tau = 0.80$.

If $\text{SRE}(e_1, e_2) \ge \tau$, routes $e_1$ and $e_2$ are deemed semantically equivalent: $e_1 \equiv_{\text{SRE}} e_2$.

---

### S2. Policy Evolution Triage Decision Formalism

Let an authorization relaxation detected on equivalent route pair $e_1 \equiv_{\text{SRE}} e_2$ under unprivileged principal $p \in \mathcal{P}$ be denoted as:
$$\Delta_{\text{relax}}(e_1, e_2, p) \iff (\text{ObsEffect}(e_1, p) = \text{Deny}) \land (\text{ObsEffect}(e_2, p) = \text{Allow})$$

Let $\mathcal{I}_{\text{intent}}$ be the set of intent-supporting evidence items extracted from commit history, pull request descriptions, release notes, and test suites:
- $E_{\text{doc}} \in \mathcal{I}_{\text{intent}}$: Documentation explicitly citing relaxation or scope expansion.
- $E_{\text{test}} \in \mathcal{I}_{\text{intent}}$: An executable test case asserting successful access for previously denied principal $p$.
- $E_{\text{commit}} \in \mathcal{I}_{\text{intent}}$: A commit message referencing access changes.

Let $\mathcal{A}_{\text{anti}}$ be the set of anti-intent evidence items:
- $A_{\text{fix\_removed}}$: Removal or commenting out of an explicit authorization guard without comment.
- $A_{\text{reverted}}$: Commit modifying route handler is reverted in later branch.

#### S2.1 The 18 Ordered Deterministic Triage Rules

```
Rule 1: If SRE abstained on either endpoint -> INSUFFICIENT_EVIDENCE
Rule 2: If endpoint mapping confidence is UNSTABLE (< tau) -> INSUFFICIENT_EVIDENCE
Rule 3: If legitimate control principal failed on target endpoint -> INSUFFICIENT_EVIDENCE
Rule 4: If verified no relaxation occurred -> NO_RELAXATION
Rule 5: If anti-intent evidence A_fix_removed is present -> ACCIDENTAL_REGRESSION
Rule 6: If regression localized to removed access check hunk -> ACCIDENTAL_REGRESSION
Rule 7: If endpoint was later restored to protected state in fix branch -> ACCIDENTAL_REGRESSION
Rule 8: If E_test is present AND E_doc is present -> INTENDED_CHANGE
Rule 8b: If E_test is present AND changelog entry is present -> INTENDED_CHANGE
Rule 9: If E_commit is present alone without test -> UNCERTAIN (Safety Invariant 1)
Rule 10: If E_doc is present alone without executable test -> UNCERTAIN (Safety Invariant 1)
Rule 11: If E_test is present alone without documentation -> UNCERTAIN
Rule 12: If contradictory intent and anti-intent evidence present -> UNCERTAIN
Rule 13: If endpoint is newly introduced without prior release baseline -> UNCERTAIN
Rule 14: If error status code encountered during triage -> INSUFFICIENT_EVIDENCE
Rule 15: If strict mode enabled and documentation unverified -> UNCERTAIN
Rule 16: If lenient mode enabled and no anti-intent evidence -> ACCIDENTAL_REGRESSION
Rule 17: Fallback in default mode -> UNCERTAIN
Rule 18: Fallback in strict mode -> INSUFFICIENT_EVIDENCE
```

---

### S3. Database State Snapshot & Restoration Specifications

To ensure zero state pollution across mutative probes, the `DatabaseSnapshotManager` executes the following sequence:

```mermaid
sequenceDiagram
    participant Executor as Execution Target
    participant SnapMgr as DatabaseSnapshotManager
    participant DB as SQLite Database
    
    Executor->>SnapMgr: create_snapshot()
    SnapMgr->>DB: PRAGMA wal_checkpoint(TRUNCATE)
    SnapMgr->>DB: sqlite3_backup_init(dest, src)
    SnapMgr->>SnapMgr: Compute SHA-256 state hash of backup
    SnapMgr->>SnapMgr: Record table row counts
    
    Executor->>DB: Execute Mutative Probe (e.g. DELETE)
    DB-->>Executor: Response (Status 200, row deleted)
    
    Executor->>SnapMgr: restore_snapshot()
    SnapMgr->>DB: Reverse sqlite3_backup_init(src, dest)
    SnapMgr->>DB: PRAGMA wal_checkpoint(TRUNCATE)
    SnapMgr->>SnapMgr: Compute post-restore SHA-256 state hash
    
    alt Hash matches exactly
        SnapMgr-->>Executor: State verified, restore successful
    else Hash mismatch
        SnapMgr->>SnapMgr: Latch is_unsafe = True
        SnapMgr-->>Executor: DatabaseStateError! Abort future probes
    end
```

