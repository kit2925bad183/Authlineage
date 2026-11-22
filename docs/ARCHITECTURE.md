# AuthLineage: System Architecture & Technical Design

**Platform:** AuthLineage (Authorization Regression Intelligence Platform)  
**Document ID:** `docs/ARCHITECTURE.md`  
**Version:** 1.0.0-PROD  
**Status:** COMPLETE (Phase 1 Architecture Baseline)  

---

## 1. High-Level Architecture Overview

AuthLineage is architected as a decoupled, multi-layered research engineering platform. It cleanly isolates user presentation, application logic, core research algorithms, persistent storage, and execution sandboxes into five distinct layers:

1. **Presentation Layer:** Modern React 19 + TypeScript + Vite SPA providing 14 specialized research and operational modules with responsive Tailwind CSS typography and Recharts visual analytics.
2. **API and Application Layer:** Flask REST API with Pydantic contract validation, CORS security headers, thread-safe database connection pooling, and static SPA serving.
3. **Research and Analysis Engine:** Independent Python package implementing AST route discovery, Semantic Route Equivalence (SRE), Side-Effect Oracles, Proof-of-Concept Witness synthesis, Policy-Evolution Triage, and Bisection Localization.
4. **Persistence and Evidence Layer:** High-performance local SQLite database (`authlineage.db`) operating in Write-Ahead Logging (WAL) mode for metadata, combined with immutable Content-Addressed Storage (CAS) with SHA-256 integrity hashing for forensic evidence.
5. **Infrastructure and Security Layer:** Sandboxed execution engine supporting zero-overhead in-process WSGI test execution alongside strict `assert_sandbox_host` HTTP boundaries, credential redaction, and audit trail logging.

---

## 2. System Architecture Diagrams

### Diagram A: High-Level System Architecture
```mermaid
graph TD
    subgraph PresentationLayer["Presentation Layer (React 19 + TypeScript + Vite)"]
        UI_Dash["Overview Dashboard"]
        UI_Analysis["Analysis Runner"]
        UI_SRE["SRE Inspector"]
        UI_Triage["Triage Inspector"]
        UI_Timeline["Regression Timeline"]
        UI_Findings["Security Findings"]
        UI_Bench["Benchmark Lab & Experiments"]
    end

    subgraph APILayer["API & Application Layer (Flask REST API)"]
        API_Router["Flask Routing & Dispatcher"]
        API_Authz["CORS & Request Security Filter"]
        Svc_Project["Project & Release Service"]
        Svc_Analysis["Analysis Workflow Service"]
        Svc_Bench["Benchmark & Experiment Service"]
        Svc_Report["Report Generation Service"]
    end

    subgraph ResearchEngine["Research & Analysis Engine"]
        Mod_Disc["AST Route Discovery"]
        Mod_Witness["Witness Builder (Flip-Set)"]
        Mod_SRE["Semantic Route Equivalence (SRE)"]
        Mod_Oracle["Effect Oracle & SQLCheck"]
        Mod_Triage["Policy Evolution Triage"]
        Mod_Localize["Release Localizer (Bisection)"]
    end

    subgraph PersistenceLayer["Persistence & Evidence Layer"]
        DB_SQLite[("SQLite (authlineage.db) WAL Mode")]
        Store_CAS[("Content-Addressed Storage (CAS SHA-256)")]
    end

    subgraph ExecutionLayer["Execution & Sandbox Layer"]
        Guard_Host["Host Guard (assert_sandbox_host)"]
        Exec_InProc["In-Process Target (Flask Test Client)"]
        Exec_Docker["Sandbox HTTP Target (Isolated Bridge)"]
    end

    PresentationLayer -->|HTTP / JSON via Axios| APILayer
    APILayer --> ResearchEngine
    APILayer --> PersistenceLayer
    ResearchEngine --> ExecutionLayer
    ResearchEngine --> PersistenceLayer
    ExecutionLayer --> Guard_Host
```

---

### Diagram B: Frontend-to-Backend Communication
```mermaid
sequenceDiagram
    autonumber
    participant UI as React SPA (Client)
    participant API as Flask REST API (/api/v1/)
    participant SVC as Analysis Service
    participant ENG as Research Engine (SRE/Triage)
    participant DB as SQLite Storage

    UI->>API: POST /api/v1/analyses (project_id, vuln_rel, fixed_rel, later_rel)
    API->>SVC: trigger_analysis(workflow_spec)
    SVC->>DB: create_analysis_record(status='RUNNING')
    API-->>UI: 202 Accepted (analysis_id)
    
    rect rgb(240, 248, 255)
        Note over SVC,ENG: In-Process Stepper Execution
        SVC->>ENG: build_witness(vuln_release, fixed_release)
        ENG-->>SVC: Witness(flip_set=[attack_p1])
        SVC->>ENG: match_equivalent_routes(witness, later_routes)
        ENG-->>SVC: SreResult(outcome=MATCHED, score=0.92)
        SVC->>ENG: evaluate_policy_triage(evidence_pack)
        ENG-->>SVC: TriageResult(label=REGRESSION, rule='R1_FIX_REVERTED')
    end

    SVC->>DB: update_analysis(status='COMPLETED', findings=[...])
    UI->>API: GET /api/v1/analyses/{analysis_id}
    API->>DB: fetch_analysis_with_findings(analysis_id)
    API-->>UI: 200 OK (AnalysisSummary + FindingsList)
```

---

### Diagram C: Authorization Regression Detection Pipeline
```mermaid
flowchart TD
    Start([Start Regression Analysis]) --> Step1[1. Select Project & Releases: Vuln, Fixed, Later]
    Step1 --> Step2[2. Discover & Normalize Route Inventory]
    Step2 --> Step3[3. Synthesize Legitimate & Attacker Principals]
    Step3 --> Step4[4. Construct Authorization Witness via Flip-Set Analysis]
    
    Step4 --> CheckWitness{Flip Set Non-Empty?}
    CheckWitness -- No --> Unbuildable[Mark Witness Unbuildable / Inconclusive]
    CheckWitness -- Yes --> Step5[5. Probe Later Release Routes with LEGITIMATE Principals Only]
    
    Step5 --> Step6[6. Evaluate Hard Constraints: Method, Identity, Effect-Kind, Transition]
    Step6 --> CheckHard{All Hard Passed?}
    CheckHard -- No --> SreReject[SRE Outcome: NOT_FOUND_VERIFIED]
    CheckHard -- Yes --> Step7[7. Calculate SRE Soft Score: Column Jaccard + Schema Cosine]
    
    Step7 --> CheckScore{Score >= 0.50?}
    CheckScore -- No --> SreReject
    CheckScore -- Yes --> Step8[8. Execute Attack Probe on Matched Route via Oracle]
    
    Step8 --> CheckRelaxed{Oracle Fired ALLOWED_EFFECT?}
    CheckRelaxed -- No --> Step9a[Triage: NO_RELAXATION]
    CheckRelaxed -- Yes --> Step9b[9. Multi-Source Policy Evolution Triage]
    
    Step9b --> TriageRules{Evaluate Evidence Hierarchy}
    TriageRules -- Fix Removed & No Intent --> RegOut([CONFIRMED REGRESSION])
    TriageRules -- Test Asserts & Docs Corroborate --> IntOut([INTENDED CHANGE])
    TriageRules -- Single Commit / Contradiction --> UncOut([UNCERTAIN FINDING])
    
    RegOut --> Step10[10. Persist Finding, Provenance & CAS Evidence]
    IntOut --> Step10
    UncOut --> Step10
    Step9a --> Step10
    SreReject --> Step10
    Unbuildable --> Step10
```

---

### Diagram D: Release Comparison Workflow
```mermaid
flowchart LR
    subgraph ReleaseComparison["Release Timeline & Lineage Tracking"]
        R_Vuln["Release v1.0.0 (VULNERABLE)<br/>BAC Flaw Present"]
        R_Fixed["Release v1.0.1 (FIXED)<br/>Security Guard Added"]
        R_Later["Release v2.0.0 (LATER)<br/>Refactored / Renamed Route"]
    end

    subgraph Analysis["Lineage Verification"]
        GitCheck["git merge-base --is-ancestor<br/>(Ancestry Check)"]
        SRE_Eval["SRE Matching<br/>(Legitimate Probes)"]
        Oracle_Eval["Oracle Verification<br/>(State Rollback)"]
    end

    R_Vuln -->|Fix Commit Applied| R_Fixed
    R_Fixed -->|Branch / Tag Lineage| GitCheck
    GitCheck --> R_Later
    R_Later --> SRE_Eval
    SRE_Eval --> Oracle_Eval
```

---

### Diagram E: Evidence and Provenance Lifecycle
```mermaid
flowchart TD
    ProbeExec[Execute Probe on Target Sandbox] --> SnapshotClean[1. Restore Clean State Snapshot]
    SnapshotClean --> SendReq[2. Transmit HTTP / WSGI Request]
    SendReq --> CaptureResp[3. Capture HTTP Status, Headers, Body]
    CaptureResp --> QueryDB[4. Execute Independent SQLCheck Query]
    QueryDB --> ClassifyOracle[5. Classify Side-Effect via Oracle]
    
    ClassifyOracle --> MaskData[6. Mask Sensitive Canaries & Tokens]
    MaskData --> CanonicalJSON[7. Canonicalize JSON newline LF, sorted keys]
    CanonicalJSON --> HashSHA[8. Compute SHA-256 Content Address]
    HashSHA --> WriteCAS[9. Store Record in data/evidence/hash.json]
    WriteCAS --> WriteDB[10. Insert Metadata & Reference in authlineage.db]
```

---

### Diagram F: Benchmark Execution Workflow
```mermaid
flowchart TD
    BenchStart([Benchmark Runner Initiated]) --> GenApp[1. Generate Multi-Tenant Document App]
    GenApp --> SeedLoop[2. Iterate over 30 PRNG Seeds]
    SeedLoop --> CaseLoop[3. Generate 7 Mutation Categories per Seed 210 Total]
    
    CaseLoop --> MethodEval[4. Evaluate 7 Methods under Fixed Probe Budget]
    subgraph Methods["Shared Oracle & Budget Evaluation"]
        M1[Full AuthLineage]
        M2[Ablation: No-SRE]
        M3[Ablation: No-Triage]
        M4[Baseline: PoC Replay]
        M5[Baseline: Diff Replay]
        M6[Baseline: Path Similarity]
        M7[Baseline: Effect-Kind Only]
    end
    MethodEval --> Methods
    
    Methods --> MetricsCalc[5. Compute Precision, Recall, FPR, F1, Triage Accuracy]
    MetricsCalc --> StatsCalc[6. Cluster Bootstrap 10k Resamples & Sign-Flip Permutation Test]
    StatsCalc --> ExportResults[7. Write summary.json, per_case.json, CSV & Figures]
```

---

### Diagram G: Security Sandbox Boundaries
```mermaid
flowchart TD
    subgraph SecurityPerimeter["AuthLineage Security Perimeter"]
        TargetSelector["User / Automation Target Selector"]
        Guard{"assert_sandbox_host(url)"}
        
        subgraph AllowedZones["Permitted Execution Zones"]
            InProc["In-Process Flask Test Client (No Sockets)"]
            Loopback["127.0.0.1 / ::1 / localhost"]
            PrivateRFC["RFC 1918 Private Ranges (10/8, 172.16/12, 192.168/16)"]
            DockerNet["Isolated Internal Docker Bridge (network=none/internal)"]
        end
        
        subgraph ProhibitedZones["Strictly Prohibited Destinations (UnsafeTargetError)"]
            PublicWeb["Public Internet Hosts & Domains"]
            CloudMeta["Cloud Metadata Service (169.254.169.254)"]
            ThirdParty["External Third-Party APIs"]
        end
    end

    TargetSelector --> Guard
    Guard -->|Host Permitted| AllowedZones
    Guard -->|Host Disallowed| ProhibitedZones
    ProhibitedZones --> Halt[HALT: Raise UnsafeTargetError Immediately]
```

---

## 3. Research Engine Module Interfaces & Contracts

### 3.1 `ReleaseManager`
- **Location:** `authlineage/releases/manager.py`
- **Purpose:** Manages application releases, Git commit ancestor relationships, Docker container lifecycles, and snapshot/restore mechanics.
- **Key Methods:**
  - `tag_contains_commit(repo_path: str, tag: str, commit: str) -> bool`: Uses `git merge-base --is-ancestor` to classify whether a release tag incorporates a security fix.
  - `snapshot_db(sandbox: Sandbox) -> str`: Captures current database state into a temporary snapshot file.
  - `restore_db(sandbox: Sandbox, snapshot_id: str) -> float`: Restores database state from snapshot, returning the elapsed restoration duration in seconds.

### 3.2 `Adapter` Protocol
- **Location:** `authlineage/adapters/base.py`, `flask_mlflow.py`, `django_wagtail.py`
- **Purpose:** Abstract interface decoupling framework-specific routing and user authentication from the core analysis engine.
- **Key Methods:**
  - `extract_routes(sandbox: Sandbox) -> List[Route]`: Inspects routing tables, normalizes path variables to `{param}`, and removes non-operational methods (`HEAD`, `OPTIONS`).
  - `create_principal(sandbox: Sandbox, label: str) -> Principal`: Synthesizes legitimate tenant users and attacker personas within the application.
  - `login(sandbox: Sandbox, principal: Principal) -> Dict[str, str]`: Generates valid session headers, cookies, or authorization tokens.

### 3.3 `ExecutionTarget`
- **Location:** `authlineage/execution/executor.py`
- **Purpose:** Dispatches HTTP requests to target applications with microsecond latency (in-process) or over loopback sockets (sandboxed HTTP).
- **Implementations:**
  - `InProcessTarget`: Directly executes against a WSGI application using Flask's test client, injecting `X-User` authorization headers.
  - `SandboxHttpTarget`: Transmits HTTP requests using `httpx.Client`, strictly executing `assert_sandbox_host(url)` prior to connection creation.

### 3.4 `EffectOracle` & `SQLCheck`
- **Location:** `authlineage/oracle/oracle.py`, `authlineage/oracle/sqlcheck.py`
- **Purpose:** Objective classification of application side-effects and access control responses.
- **Classification Priority:**
  1. `AUTHN_FAIL` (401 Unauthorized)
  2. `APP_ERROR` (5xx Server Error or timeout)
  3. `ALLOWED_EFFECT` (State change or canary disclosure confirmed)
  4. `AUTHZ_DENY` (403 Forbidden or denial fingerprint)
  5. `INCONCLUSIVE` (Unclassified response)
- **SQLCheck Functionality:** Performs row-level diffing directly against SQLite/PostgreSQL storage to independently verify row insertion, column updates, and deletions, providing cross-verification for the oracle.

### 3.5 `WitnessBuilder`
- **Location:** `authlineage/witness/witness.py`
- **Purpose:** Generates a minimal, reproducible authorization witness $\mathcal{W}$ from a vulnerable/fixed release pair.
- **Method:** Probes both releases using synthesized attacker principals. Calculates the `flip_set`—the subset of attack principals that transitioned from `ALLOWED_EFFECT` in the vulnerable release to `AUTHZ_DENY` in the fixed release.

### 3.6 `SemanticRouteEquivalence (SRE)`
- **Location:** `authlineage/equivalence/sre.py` (and `authlineage/sre/sre.py`)
- **Purpose:** Matches candidate routes in a later release against the witness using **legitimate principals only**.
- **Constraint Hierarchy:**
  - **Hard Constraints (Must All Equal 1.0):**
    - $e_1$ Method Compatibility
    - $e_2$ Resource Identity Binding (touches identical canary object)
    - $e_5$ Effect-Kind Equality (READ, MUTATION, DELETION)
    - $e_6$ Transition-Class Equality
  - **Soft Signals:**
    - $e_3$ Column-Set Similarity (Jaccard)
    - $e_4$ Response Schema Similarity (Cosine)
- **Output:** `SreResult` with outcome `MATCHED`, `MATCHED_WEAK`, `NOT_FOUND_VERIFIED`, or `ABSTAIN`.

### 3.7 `PolicyEvolutionTriage`
- **Location:** `authlineage/triage/triage.py`
- **Purpose:** Deterministic policy-evolution triage based on an evidence hierarchy:
  - Strong Anti-Intent: `fix_hunk_removed`, `relaxation_localized`.
  - Strong Intent: `test_asserts_new_access` (executable proof).
  - Corroborating Intent: `release_note`, `changelog`.
  - Weak Intent: `commit_msg` (never sufficient alone).
- **Outcomes:** `REGRESSION`, `INTENDED`, `UNCERTAIN`, `NO_RELAXATION`, or `INSUFFICIENT`.

---

## 4. Frontend Architecture Plan

The frontend is structured as a feature-driven, modern single-page application built on React 19, TypeScript, and Vite.

### 4.1 Component Hierarchy & Design System
- **Design Tokens:** Professional cybersecurity dashboard theme; crisp white/light background (`bg-slate-50`), navy typography (`text-slate-900`), brand blue accents (`bg-blue-600`), safe green (`emerald`), warning orange (`amber`), and critical red (`rose`).
- **Shared Components (`frontend/src/components/`):**
  - `Navbar.tsx`: Global status pill, breadcrumbs, project selector, and health indicator.
  - `Sidebar.tsx`: Persistent collapsible navigation across all 14 modules.
  - `Badge.tsx`: Consistent semantic badge indicator for finding severities, triage outcomes, and HTTP methods.
  - `Button.tsx`: Accessible interactive button with loading states and variants.
  - `Card.tsx`: Standard elevation container with headers, actions, and padding.
  - `CodeViewer.tsx`: Syntax-highlighted code and curl command viewer with one-click clipboard copying.
  - `Modal.tsx`: Accessible keyboard-dismissible dialog for interactive creation workflows.

### 4.2 Module Page Mapping
1. `DashboardPage.tsx` (Module A: Overview Dashboard)
2. `ProjectsPage.tsx` (Module B: Project Management)
3. `ReleasesPage.tsx` (Module C: Release Management)
4. `RoutesPage.tsx` (Module D: Route Inventory)
5. `AnalysisRunnerPage.tsx` (Module E: Authorization Analysis Stepper)
6. `SreInspectorPage.tsx` (Module F: Semantic Route Equivalence)
7. `TriageInspectorPage.tsx` (Module G: Policy Evolution Triage)
8. `TimelinePage.tsx` (Module H: Regression Timeline)
9. `FindingsPage.tsx` (Module I: Security Findings)
10. `BenchmarkLabPage.tsx` (Module J: Benchmark Lab)
11. `ExperimentsPage.tsx` (Module K: Experimental Results)
12. `EvidenceExplorerPage.tsx` (Module L: Evidence Explorer)
13. `ReportsPage.tsx` (Module M: Report Generator)
14. `SettingsPage.tsx` (Module N: System Health & Diagnostics)

