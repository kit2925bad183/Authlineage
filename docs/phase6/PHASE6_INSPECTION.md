# AuthLineage — Phase 6 Inspection & Architectural Readiness Report
## Policy Evolution Triage Engine & Application Integration

- **Date:** November 22, 2026
- **Status:** Complete Inspection & Implementation Blueprint

---

## 1. Existing System State & Completed Foundations

### Phase 2: Domain Models & Release Lifecycle
- **Models (`authlineage.core.models`)**: Strongly typed Pydantic models for `Provenance`, `Release`, `Sandbox`, `Route`, and `Principal` with deterministic JSON hashing (`sha256_json`) and credential masking.
- **Release Repository**: Lifecycle management with git-based ancestry verification and role classification (`VULNERABLE`, `FIXED`, `LATER`).

### Phase 3: Framework Adapters & Route Extraction
- **Adapters (`authlineage.adapters`)**: Werkzeug/Flask AST/URL-map introspection and Django `urlpatterns` resolver.
- **Normalization**: Parameter canonicalization (`{id}`, `<did>`) with 100% recall on controlled benchmarks.

### Phase 4: Execution Engine & Effect Oracle
- **Dual Execution Targets (`authlineage.execution`)**: `InProcessTarget` (Flask WSGI test client) and `SandboxHttpTarget` (`httpx`).
- **Network Safety (`assert_sandbox_host`)**: Fail-closed loopback/RFC1918 enforcement rejecting metadata IPs (`169.254.169.254`) and public destinations.
- **5-Category Effect Oracle (`authlineage.oracle`)**: Strict priority ordering (`AUTHN_FAIL` $\rightarrow$ `APP_ERROR` $\rightarrow$ `ALLOWED_EFFECT` $\rightarrow$ `AUTHZ_DENY` $\rightarrow$ `INCONCLUSIVE`). Bare 200 without canary/mutation is strictly `INCONCLUSIVE`.
- **State Restoration**: Mandatory $\text{SNAPSHOT} \rightarrow \text{PROBE} \rightarrow \text{DIFF} \rightarrow \text{RESTORE} \rightarrow \text{VERIFY}$ cycle.

### Phase 5: Semantic Route Equivalence (SRE)
- **Engine (`authlineage.sre`)**: Hard constraints ($E_1$ method, $E_2$ identity, $E_5$ effect, $E_6$ transition) and soft scoring ($E_4$ schema Jaccard similarity, column-set similarity).
- **Legitimate-Only Invariant**: All candidate probes use authorized principals only; attack outcomes never influence route equivalence.
- **Outcomes**: `MATCHED`, `MATCHED_WEAK`, `NOT_FOUND_VERIFIED`, `ABSTAIN`.

### Storage & APIs
- **Database (`authlineage.storage.db`)**: SQLite with tables `projects`, `releases`, `routes`, `analyses`, `findings`, `benchmarks`, and `audit_logs`.
- **API (`authlineage.api.app`)**: REST endpoints serving health, projects, releases, routes, analyses, findings, evidence, and benchmarks.
- **Frontend (`frontend/`)**: React + TypeScript + Vite + Tailwind CSS dashboard with `TriageInspectorPage.tsx`, `EvidenceExplorerPage.tsx`, `FindingsPage.tsx`, and `AnalysisRunnerPage.tsx`.

---

## 2. Integration Points for Phase 6

```mermaid
flowchart TD
    SRE[Phase 5: SRE MappingResult] --> InputContract[Phase 6 Triage Input Contract]
    Oracle[Phase 4: Legitimate & Attack Observations] --> InputContract
    RepoScan[Evidence Collector: Git Hunks, Docs, Tests] --> InputContract
    
    subgraph TriageEngine["Deterministic Triage Engine (authlineage.triage)"]
        InputContract --> Rule1{Rule 1: Insufficient / Abstained / Broken?}
        Rule1 -- Yes --> R_Insuff[INSUFFICIENT]
        Rule1 -- No --> Rule2{Rule 2: Verified No Relaxation?}
        Rule2 -- Yes --> R_NoRel[NO_RELAXATION]
        Rule2 -- No --> Rule3{Rule 3: Strong Anti-Intent & No Intent?}
        Rule3 -- Yes --> R_Reg[REGRESSION]
        Rule3 -- No --> Rule4{Rule 4: Executable Test AND Corroborating Docs?}
        Rule4 -- Yes --> R_Int[INTENDED]
        Rule4 -- No --> Rule5[Rule 5: Contradictory / Uncorroborated / Borderline -> UNCERTAIN]
    end
    
    TriageEngine --> DB[(SQLite: triage_runs & evidence_records)]
    TriageEngine --> API[/api/v1/triage Endpoints/]
    API --> UI[React Frontend: Triage Inspector & Evidence Explorer]
```

1. **Input Interface**: SRE provides `MappingResult` (`outcome` and `Candidate` details); Execution/Oracle provides `legit_control_ok` and `relaxed` (whether any flip-set attack principal was allowed on the matched route).
2. **Database Integration**: Schema expansion to store `triage_runs` with immutable input fingerprints, rule execution traces, outcome classifications, and foreign-key links to `projects`, `releases`, and `findings`.
3. **API Integration**: RESTful endpoints under `/api/v1/triage/` for triage submission, result retrieval, evidence listing, and re-evaluation.
4. **Frontend Integration**: Wiring `TriageInspectorPage.tsx` and `EvidenceExplorerPage.tsx` to live backend triage services, supporting interactive mode switching (`default`, `strict`, `lenient`), real-time re-evaluation, and detailed rule-trace cards.

---

## 3. Missing Functionality to Implement

1. **`authlineage.triage` Subsystem**:
   - `models.py`: Strongly typed Pydantic models for evidence items, evidence collections, triage inputs, and triage results.
   - `evidence.py`: Evidence collectors, deduplication (content hashing), and source aggregation (release note + changelog = 1 doc source).
   - `rules.py`: Deterministic ordered evaluation rules (R1 through R5).
   - `modes.py`: Behavioral policy configurations for `default`, `strict`, and `lenient` modes.
   - `explanations.py`: Machine-readable and human-readable explanation generators with evidence pointers.
   - `exceptions.py`: Domain-specific exceptions (`TriageError`, `InvalidEvidenceError`, `MissingInputError`).
   - `triage.py`: Main `triage_policy_change(input_data)` entry point.
2. **Database Migration**:
   - Create table `triage_runs` and `triage_evidence`.
   - Indexing on `finding_id`, `project_id`, `input_fingerprint`.
3. **Backend API Endpoints**:
   - `POST /api/v1/triage/evaluate`: Run triage on an authorization change.
   - `GET /api/v1/triage/<triage_id>`: Retrieve triage result with rule trace.
   - `GET /api/v1/triage/<triage_id>/evidence`: Retrieve evidence records.
   - `GET /api/v1/triage/findings`: List findings with triage filters.
   - `POST /api/v1/triage/<triage_id>/re-evaluate`: Re-run triage under updated mode or evidence.
4. **Frontend Dashboard Updates**:
   - Real-time backend binding in `TriageInspectorPage.tsx` and `EvidenceExplorerPage.tsx`.
   - Interactive triage mode switcher and rule execution trace visualization.
5. **Comprehensive Test Suite**:
   - Unit tests in `tests/unit/triage/`.
   - Acceptance tests in `tests/acceptance/triage/`.

---

## 4. Risks & Mitigations

| Risk | Description | Mitigation |
| :--- | :--- | :--- |
| **Non-Determinism** | Timestamps, random IDs, or hash iteration order altering results. | Strict SHA-256 fingerprinting over sorted, normalized canonical JSON dictionaries. No timestamps in fingerprint calculation. |
| **Commit Message Bias** | Developer commit messages falsely justifying an authorization regression. | **Fundamental Invariant**: A commit message alone NEVER produces `INTENDED` in any mode. |
| **Documentation Duplication** | Same text in release notes and changelog counting as multiple corroborations. | Single-source collation: Release notes and changelogs referencing the same change count as one documentation source. |
| **Silent False Positives** | SRE abstention or broken endpoint flagged as a security regression. | Ordered Rule 1 immediately returns `INSUFFICIENT` if SRE abstained or legitimate control failed. |

---

## 5. Step-by-Step Implementation Plan

1. **Step 1: Module Structure & Exceptions**: Create `authlineage/triage/exceptions.py`.
2. **Step 2: Typed Evidence & Models**: Create `authlineage/triage/models.py` and `authlineage/triage/evidence.py`.
3. **Step 3: Triage Modes & Explanations**: Create `authlineage/triage/modes.py` and `authlineage/triage/explanations.py`.
4. **Step 4: Ordered Decision Rules**: Create `authlineage/triage/rules.py`.
5. **Step 5: Engine Orchestrator**: Create `authlineage/triage/triage.py` and `authlineage/triage/__init__.py`.
6. **Step 6: Database Migration & Schema**: Update `authlineage/storage/db.py` to create `triage_runs` and `triage_evidence`.
7. **Step 7: REST API Integration**: Add `/api/v1/triage/*` endpoints in `authlineage/api/app.py`.
8. **Step 8: Frontend UI Integration**: Connect React components to live API endpoints.
9. **Step 9: Comprehensive Test Suite**: Implement unit and acceptance tests.
10. **Step 10: Regression Verification**: Run full platform test suite (255+ tests).
11. **Step 11: Documentation & Reporting**: Produce full phase 6 reports.
12. **Step 12: Git Commit & Stop**: Commit with exact message and stop for user review.
