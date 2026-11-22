# AuthLineage: Database Design & Storage Architecture

**Platform:** AuthLineage (Authorization Regression Intelligence Platform)  
**Document ID:** `docs/DATABASE_DESIGN.md`  
**Version:** 1.0.0-PROD  
**Database Engine:** SQLite 3 (WAL Mode) + Content-Addressed JSON Storage (CAS)  
**Status:** COMPLETE (Phase 1 Baseline)  

---

## 1. Storage Philosophy & Dual-Tier Design

AuthLineage separates application data into two complementary tiers:
1. **Relational Metadata Tier (`authlineage.db`):** SQLite database configured with Write-Ahead Logging (`PRAGMA journal_mode=WAL`) and foreign key enforcement (`PRAGMA foreign_keys=ON`). Manages mutable operational entities: projects, release metadata, introspected routes, analysis runs, security findings, benchmark execution jobs, and operator audit trails.
2. **Content-Addressed Evidence Tier (`data/evidence/*.json`):** Immutable, append-only, content-addressed files indexed by the SHA-256 hash of their canonical JSON representation. Stores raw HTTP request/response payloads, independent SQLCheck diffs, and forensic traces. This guarantees evidentiary integrity and prevents database bloating.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ PROJECTS : owns
    
    PROJECTS ||--o{ RELEASES : contains
    PROJECTS ||--o{ ANALYSES : analyzes
    PROJECTS ||--o{ FINDINGS : discovers
    
    RELEASES ||--o{ ROUTES : registers
    RELEASES ||--o{ ANALYSES : evaluated_in
    
    ANALYSES ||--o{ FINDINGS : produces
    ANALYSES ||--o{ EVIDENCE : references
    
    FINDINGS ||--o{ EVIDENCE : backed_by
    
    BENCHMARK_RUNS ||--o{ EXPERIMENT_RESULTS : contains
    
    PROJECTS ||--o{ REPORTS : summarizes

    USERS {
        text id PK
        text username UK
        text password_hash
        text role
        text created_at
    }

    PROJECTS {
        text id PK
        text name UK
        text description
        text repo_path
        text framework
        text created_at
        text updated_at
    }

    RELEASES {
        text id PK
        text project_id FK
        text version
        text role
        text git_commit
        text tag
        text status
        text created_at
    }

    ROUTES {
        text id PK
        text release_id FK
        text method
        text path_template
        text handler
        text auth_policy
        text param_roles
        real confidence
        text created_at
    }

    ANALYSES {
        text id PK
        text project_id FK
        text vuln_release_id FK
        text fixed_release_id FK
        text later_release_id FK
        text status
        real progress
        text current_step
        text summary
        text created_at
        text completed_at
    }

    FINDINGS {
        text id PK
        text project_id FK
        text analysis_id FK
        text title
        text severity
        text category
        text triage_label
        text orig_route
        text regressed_route
        real sre_score
        text rule_id
        text remediation
        text created_at
    }

    EVIDENCE {
        text id PK
        text sha256_hash UK
        text analysis_id FK
        text finding_id FK
        text probe_type
        text request_meta
        text response_meta
        text effect_category
        text state_diff
        text storage_path
        text created_at
    }

    BENCHMARK_RUNS {
        text id PK
        text name
        integer seed
        integer num_instances
        text status
        real duration_sec
        text created_at
    }

    EXPERIMENT_RESULTS {
        text id PK
        text benchmark_run_id FK
        text method_name
        real precision
        real recall
        real f1_score
        real fpr
        real triage_accuracy
        real duration_sec
    }

    REPORTS {
        text id PK
        text project_id FK
        text title
        text format
        text content
        text generated_by
        text created_at
    }

    AUDIT_LOGS {
        text id PK
        text user_id FK
        text action
        text entity_type
        text entity_id
        text details
        text ip_address
        text created_at
    }
```

---

## 3. Schema Definitions & Table Specifications

### 3.1 Table: `users`
Manages application operator identities. Passwords are never stored in plain text (argon2 or bcrypt hashing).
```sql
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'researcher' CHECK (role IN ('admin', 'researcher', 'auditor')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
```

### 3.2 Table: `projects`
Security evaluation target repositories and systems.
```sql
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    repo_path TEXT NOT NULL,
    framework TEXT NOT NULL CHECK (framework IN ('flask', 'django', 'fastapi', 'generic')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
CREATE INDEX IF NOT EXISTS idx_projects_name ON projects (name);
```

### 3.3 Table: `releases`
Version tracking for comparative regression analysis.
```sql
CREATE TABLE IF NOT EXISTS releases (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    version TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('vulnerable', 'fixed', 'intermediate', 'later')),
    git_commit TEXT NOT NULL,
    tag TEXT,
    status TEXT NOT NULL DEFAULT 'available',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    UNIQUE (project_id, version)
);
CREATE INDEX IF NOT EXISTS idx_releases_project_version ON releases (project_id, version);
```

### 3.4 Table: `routes`
Introspected and AST-extracted endpoint catalog.
```sql
CREATE TABLE IF NOT EXISTS routes (
    id TEXT PRIMARY KEY,
    release_id TEXT NOT NULL REFERENCES releases(id) ON DELETE CASCADE,
    method TEXT NOT NULL CHECK (method IN ('GET', 'POST', 'PUT', 'DELETE', 'PATCH')),
    path_template TEXT NOT NULL,
    handler TEXT NOT NULL,
    auth_policy TEXT NOT NULL DEFAULT 'unknown',
    param_roles TEXT DEFAULT '{}',
    confidence REAL NOT NULL DEFAULT 1.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    UNIQUE (release_id, method, path_template)
);
CREATE INDEX IF NOT EXISTS idx_routes_release ON routes (release_id);
CREATE INDEX IF NOT EXISTS idx_routes_path ON routes (path_template);
```

### 3.5 Table: `analyses`
Workflow execution tracking the 11-step analysis process.
```sql
CREATE TABLE IF NOT EXISTS analyses (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    vuln_release_id TEXT NOT NULL REFERENCES releases(id),
    fixed_release_id TEXT NOT NULL REFERENCES releases(id),
    later_release_id TEXT NOT NULL REFERENCES releases(id),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')),
    progress REAL NOT NULL DEFAULT 0.0,
    current_step TEXT DEFAULT 'Initialized',
    summary TEXT DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_analyses_project ON analyses (project_id);
CREATE INDEX IF NOT EXISTS idx_analyses_status ON analyses (status);
```

### 3.6 Table: `findings`
Identified authorization regressions and policy modifications.
```sql
CREATE TABLE IF NOT EXISTS findings (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO')),
    category TEXT NOT NULL,
    triage_label TEXT NOT NULL CHECK (triage_label IN ('REGRESSION', 'INTENDED', 'UNCERTAIN', 'NO_RELAXATION', 'INSUFFICIENT')),
    orig_route TEXT NOT NULL,
    regressed_route TEXT,
    sre_score REAL DEFAULT 0.0,
    rule_id TEXT NOT NULL,
    remediation TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
CREATE INDEX IF NOT EXISTS idx_findings_project ON findings (project_id);
CREATE INDEX IF NOT EXISTS idx_findings_analysis ON findings (analysis_id);
CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings (severity);
CREATE INDEX IF NOT EXISTS idx_findings_triage ON findings (triage_label);
```

### 3.7 Table: `evidence`
Pointer table linking findings to content-addressed evidence files on disk.
```sql
CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    sha256_hash TEXT NOT NULL UNIQUE,
    analysis_id TEXT REFERENCES analyses(id) ON DELETE SET NULL,
    finding_id TEXT REFERENCES findings(id) ON DELETE SET NULL,
    probe_type TEXT NOT NULL,
    request_meta TEXT NOT NULL,
    response_meta TEXT NOT NULL,
    effect_category TEXT NOT NULL,
    state_diff TEXT,
    storage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
CREATE INDEX IF NOT EXISTS idx_evidence_hash ON evidence (sha256_hash);
CREATE INDEX IF NOT EXISTS idx_evidence_finding ON evidence (finding_id);
```

### 3.8 Table: `benchmark_runs` and `experiment_results`
Stores repeatable benchmark experimental runs and per-method evaluation metrics.
```sql
CREATE TABLE IF NOT EXISTS benchmark_runs (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    seed INTEGER NOT NULL,
    num_instances INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'COMPLETED',
    duration_sec REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);

CREATE TABLE IF NOT EXISTS experiment_results (
    id TEXT PRIMARY KEY,
    benchmark_run_id TEXT NOT NULL REFERENCES benchmark_runs(id) ON DELETE CASCADE,
    method_name TEXT NOT NULL,
    precision REAL NOT NULL,
    recall REAL NOT NULL,
    f1_score REAL NOT NULL,
    fpr REAL NOT NULL,
    triage_accuracy REAL NOT NULL,
    duration_sec REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_exp_run_method ON experiment_results (benchmark_run_id, method_name);
```

### 3.9 Table: `reports`
Saved export packages (Markdown, JSON, CSV).
```sql
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    format TEXT NOT NULL CHECK (format IN ('markdown', 'json', 'csv')),
    content TEXT NOT NULL,
    generated_by TEXT NOT NULL DEFAULT 'system',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
```

### 3.10 Table: `audit_logs`
Cryptographically traceable operator actions and security policy enforcement events.
```sql
CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT,
    details TEXT,
    ip_address TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs (created_at);
```

---

## 4. Sensitive Data Masking Policy

To comply with research security rules, no plain-text canary secrets or raw authorization tokens may be stored in `authlineage.db` or written to unredacted JSON records:
- **Authorization Headers:** Bearer tokens are transformed to `Bearer [REDACTED_TOKEN_16CHARS]` via `mask_sensitive_data()`.
- **Canary Objects:** Target secret values (`secret_canary_...`) are truncated and hashed with SHA-256 for identification while suppressing the raw payload.
- **Session Cookies:** Sanitized to `session=[MASKED_SESSION_ID]`.

