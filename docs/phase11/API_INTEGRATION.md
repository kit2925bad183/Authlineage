# AuthLineage API Integration Specification
**Phase 11 Deliverable: Backend REST Endpoints, Data Flow & Client Synchronization**
**Generated**: November 2026

---

## 1. Overview & Architectural Decoupling

The AuthLineage frontend interacts with the local research engine through a dedicated REST API service layer implemented in `frontend/src/services/api.ts`.

Key architectural principles:
1. **Single Source of Truth**: All data displayed across all 15 views originates from live backend endpoints served by `authlineage.api.app`.
2. **Zero Fabrication**: No mock datasets, fake percentages, or synthetic delays are injected into the frontend client.
3. **Optimistic & Safe Mutation**: Write operations (registering projects, releases, running analyses) invalidate queries and trigger clean data refetches.
4. **Resilient Error Propagation**: All HTTP 4xx and 5xx responses are normalized into human-readable error messages displayed via actionable `Alert` banners and `Toast` notifications.

---

## 2. API Endpoint Catalog

| Endpoint | Method | Component / Page | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/health` | `GET` | `App.tsx`, `Sidebar`, `SettingsPage` | Engine liveliness, Python runtime, SQLite WAL status |
| `/api/dashboard/summary` | `GET` | `DashboardPage` | KPI metric counters, recent findings, topology snapshot |
| `/api/projects` | `GET`, `POST` | `ProjectsPage`, `Navbar` | List and register application repositories |
| `/api/projects/<id>` | `DELETE` | `ProjectsPage` | Remove monitored application repository and cascades |
| `/api/projects/<id>/releases` | `GET`, `POST` | `ReleasesPage`, `AnalysisRunnerPage` | List and register release topologies (vuln, fixed, later) |
| `/api/routes` | `GET` | `RoutesPage` | Query introspected routes with search, method, and release filters |
| `/api/analyses` | `GET`, `POST` | `AnalysisRunnerPage`, `SreInspectorPage` | Execute 8-stage verification pipeline and list historical runs |
| `/api/triage/evaluate` | `POST` | `TriageInspectorPage` | Deterministic re-evaluation of 18-rule priority hierarchy |
| `/api/localization/runs` | `GET` | `TimelinePage` | Query bisection localization execution history |
| `/api/localization/evaluate` | `POST` | `TimelinePage` | Trigger bisection algorithm over ordered release lineage |
| `/api/findings` | `GET` | `FindingsPage`, `DashboardPage` | List confirmed broken access control findings |
| `/api/benchmarks` | `GET` | `BenchmarkLabPage` | List historical benchmark suite runs |
| `/api/benchmark/run` | `POST` | `BenchmarkLabPage` | Trigger multi-tenant benchmark suite generation & evaluation |
| `/api/benchmark/manifest` | `GET` | `BenchmarkLabPage` | Retrieve 7-category controlled ground-truth manifest |
| `/api/v1/experiments/latest` | `GET` | `ExperimentsPage` | Canonical experimental outputs, metrics by method, CIs |
| `/api/v1/experiments/latest/cases` | `GET` | `ExperimentsPage` | Detailed per-case predictions across 210 instances |
| `/api/integrations/matrix` | `GET` | `IntegrationsPage` | Real-world application validation results & Docker daemon status |
| `/api/integrations/<app>/report` | `GET` | `IntegrationsPage` | Specific application integration report & introspected routes |
| `/api/integrations/<app>/evidence` | `GET` | `IntegrationsPage` | Specific application cryptographic evidence pack |
| `/api/storage/verify/<hash>` | `GET` | `EvidenceExplorerPage` | Verify SHA-256 cryptographic content address integrity |
| `/api/storage/record/<hash>` | `GET` | `EvidenceExplorerPage` | Retrieve immutable CAS evidence payload |
| `/api/reports/generate` | `POST` | `ReportsPage` | Generate security compliance and benchmark evaluation audit reports |
| `/api/settings` | `GET` | `SettingsPage` | Operator audit logs, host allowlist, system telemetry |

---

## 3. Data Flow Architecture

```mermaid
sequenceDiagram
    autonumber
    actor User as Security Researcher / Auditor
    participant UI as React UI (Browser)
    participant Client as api.ts Client Service
    participant API as Flask REST Server (Port 5000)
    participant Engine as AuthLineage Core Engine
    participant DB as SQLite WAL Database

    User->>UI: Selects project and initiates "Execute Analysis"
    UI->>Client: api.runAnalysis(project_id, vuln_id, fixed_id, later_id)
    Client->>API: POST /api/analyses
    API->>Engine: Run 8-Stage Verification Pipeline
    Note over Engine: AST Route Introspection -> Witness Construction -> SRE Matching -> Oracle Probing -> Policy Triage -> Evidence CAS
    Engine->>DB: Store Findings, SRE Matches, CAS Records
    Engine-->>API: Return Analysis Results JSON
    API-->>Client: 200 OK + Payload
    Client-->>UI: Update State + Toast Notification
    UI-->>User: Display SRE Outcome, Soft Score & Finding Cards
```

---

## 4. Error Handling & Reconnection

The client service in `frontend/src/services/api.ts` implements defensive JSON parsing and HTTP status handling:
- **Network Failures**: When the backend server is temporarily unavailable or restarting, the global navbar displays an amber `"ENGINE OFFLINE"` status indicator, and toast notifications guide the operator without freezing the UI.
- **Validation Errors (400)**: Form validation errors from Flask/Marshmallow are returned with detailed messages and highlighted in inline form alerts.
- **Entity Not Found (404)**: Resource lookups (such as missing CAS hashes) return graceful error states with retry options.

