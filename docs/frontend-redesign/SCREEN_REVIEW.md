# Screen-by-Screen Visual & Functional Review

This document audits all 14 screens of the redesigned AuthLineage application, detailing visual layout, interactive controls, live API connections, and infographic enhancements.

---

## 1. Screen 1: Executive Security Dashboard (`DashboardPage.tsx`)
- **Visual Design**:
  - Top radial mesh banner with live telemetry capsules (Host guard, egress boundary, CAS storage).
  - 4 KPI stat cards with 3D icons (`shield`, `applications`, `routes`, `triage`) and inline trend sparklines.
  - 12-column infographic analytics grid featuring interactive Donut Chart (route protection status) and Horizontal Bar Chart (per-framework endpoint defense).
  - 4 Framework validation circular progress rings (Flask, Django, MLflow, Wagtail) at 100% verified.
  - Release-to-release invariant comparison bars with delta markers.
  - Real-time finding stream with severity chips and direct inspection navigation.
- **Data Binding**: Binds directly to `api.getStats()`, `api.getIntegrationsMatrix()`, and `api.getFindings()`.

---

## 2. Screen 2: Monitored Application Repositories (`ProjectsPage.tsx`)
- **Visual Design**:
  - Header with 3D applications cube icon, quick search, and onboarding trigger.
  - 4 KPI cards for registered apps, releases, routes, and regressions.
  - Dual-mode view: Soft 3D cards with framework badges and micro progress tracks, or high-density table.
  - Application onboarding wizard modal with connection testing.
- **Data Binding**: Binds to `api.getProjects()`, `api.createProject()`, `api.deleteProject()`.

---

## 3. Screen 3: Release Topologies & Provenance (`ReleasesPage.tsx`)
- **Visual Design**:
  - Header with 3D releases icon and role distribution breakdown.
  - Release lineage progression timeline with glowing connectors and topology roles (`vulnerable`, `fixed`, `later`).
  - Side-by-side Release Delta & Comparison Inspector with `ComparisonBar` endpoint comparator.
  - Specification modal with syntax-highlighted JSON configurations.
- **Data Binding**: Binds to `api.getReleases()`, `api.createRelease()`.

---

## 4. Screen 4: Route Inventory & URL Maps (`RoutesPage.tsx`)
- **Visual Design**:
  - Header with 3D routes icon and AST-verified badge.
  - Multi-method interactive filter pills (ALL, GET, POST, PUT, DELETE, PATCH) with counts.
  - High-density table with route paths, handler symbols, confidence score badges, and parameter pills.
  - Deep inspection drawer with parameter roles, inferred database mutation capabilities, and quick SRE navigation.
- **Data Binding**: Binds to `api.getRoutes()`.

---

## 5. Screen 5: Semantic Route Equivalence (SRE) Inspector (`SreInspectorPage.tsx`)
- **Visual Design**:
  - Header with 3D routes icon and Specification §5 research tag.
  - SRE Probing Integrity Guarantee alert banner (legitimate principals only).
  - Cross-Release Route Pairing Visualizer showing baseline route, candidate route, transition arrow, and soft score `S = 1.000`.
  - Formal SRE Evidence & Hard Constraint Decomposition matrix with gate types (e1, e2, e5, e6) and weights (e4, e7).
- **Data Binding**: Binds to `api.getAnalyses()`.

---

## 6. Screen 6: Policy-Evolution Triage Engine (`TriageInspectorPage.tsx`)
- **Visual Design**:
  - Header with 3D triage scale icon, mode selector (`default`, `strict`, `lenient`), and re-evaluation trigger.
  - Mandatory Integrity Axiom banner: "Commit messages alone never prove intent".
  - Outcome classification cards with 100% deterministic badge.
  - Formal Decision Rationale banner with detailed explanation.
  - Side-by-side Intent vs. Anti-Intent Evidence Indicator cards.
  - Deterministic Decision Rule Precedence Hierarchy table (R1 to R6).
- **Data Binding**: Binds to `api.evaluateTriage()` and `api.getAnalyses()`.

---

## 7. Screen 7: Regression Timeline & Bisection Localization (`TimelinePage.tsx`)
- **Visual Design**:
  - Header with 3D timeline icon and "Run Bisection Localization" action button.
  - Active Localization Verdict card with first affected release and last safe release callouts.
  - Chronological bisection path visualizer highlighting regressed, safe, and skipped commits.
- **Data Binding**: Binds to `api.evaluateLocalization()`, `api.getLocalizationRuns()`.

---

## 8. Screen 8: Security Regression Findings (`FindingsPage.tsx`)
- **Visual Design**:
  - Header with 3D findings icon and severity breakdown.
  - KPI cards for Critical, High, Confirmed Regressions, and Intended Evolutions.
  - Findings table with route transition arrows, severity pills, and triage badges.
  - Inspection drawer with workflow status buttons (`open`, `under_review`, `confirmed_bug`, `fixed`), attack witness traces, notes thread, and audit trail.
- **Data Binding**: Binds to `api.getFindings()`, `api.updateFinding()`, `api.getFindingComments()`.

---

## 9. Screen 9: Controlled Benchmark Lab (`BenchmarkLabPage.tsx`)
- **Visual Design**:
  - Header with 3D experiments icon and Fair Comparison Framework capsule.
  - Benchmark configuration card (sample instances N, seed PRNG).
  - 7 Benchmark Categories reference cards.
  - Comparative evaluation results table with bootstrap CI95 bounds.
  - `ConfusionMatrixView` displaying AL-full precision, recall, and F1 calculations.
  - Collapsible Ground Truth Manifest table with category pills.
- **Data Binding**: Binds to `api.runBenchmark()`, `api.getBenchmarkManifest()`.

---

## 10. Screen 10: Research Evaluation & Statistical Analysis (`ExperimentsPage.tsx`)
- **Visual Design**:
  - Header with 3D analysis icon and canonical seed badges.
  - 4 Sub-Tabs: Executive Overview, 7-Method Comparison Table, Hypotheses Evaluation (H1-H5), Case Explorer.
  - Deep Navy statistical headline card with cluster sign-flip permutation details (`p < 0.0001`).
  - Interactive Recharts bar graphs for Detection Performance and FPR on INTENDED.
  - Export cards for `metrics_by_method.csv`, `summary.json`, and publication figures.
- **Data Binding**: Binds to `api.getLatestExperiment()`, `api.getExperimentCases()`.

---

## 11. Screen 11: Real-World Application Integrations (`IntegrationsPage.tsx`)
- **Visual Design**:
  - Header with 3D integrations icon and Phase 9 validation layer pill.
  - Docker Environment status alert.
  - 4 Application selector tabs: Flask, Django, MLflow, Wagtail.
  - Integration profile card with vulnerable/fixed versions, test pass rate, and capability lists.
  - Introspected endpoints list and SHA-256 evidence pack hash vault cards with copy buttons.
- **Data Binding**: Binds to `api.getIntegrationsMatrix()`, `api.getIntegrationReport()`.

---

## 12. Screen 12: Evidence Explorer & Immutable CAS Storage (`EvidenceExplorerPage.tsx`)
- **Visual Design**:
  - Header with 3D evidence icon and SHA-256 CAS vault capsule.
  - Secret masking security notice.
  - Content-Addressed Evidence Store (CAS) Verifier input with cryptographic hash verification and export JSON action.
  - Evidence pack partitioned into Anti-Intent, Tests, Documentation, and Commits.
- **Data Binding**: Binds to `api.verifyStorageRecord()`, `api.getStorageRecord()`.

---

## 13. Screen 13: Audit Report Generator (`ReportsPage.tsx`)
- **Visual Design**:
  - Header with 3D reports icon.
  - Configuration card with report scope (Project, Benchmark, Compliance) and format toggles (Markdown, JSON, CSV).
  - Generated report document viewer with copy text, file download, and syntax highlighting.
- **Data Binding**: Binds to `api.generateReport()`.

---

## 14. Screen 14: Settings & System Telemetry (`SettingsPage.tsx`)
- **Visual Design**:
  - Header with 3D settings icon and operational status pill.
  - 4 Health KPI cards: Engine Status, SQLite WAL, Network Isolation, Audit Trail.
  - Runtime environment telemetry and security allow-list cards.
  - Live sandbox host validator testing URLs against `assert_sandbox_host()`.
  - Operator audit log table with live search.
- **Data Binding**: Binds to `api.getSettings()`, `api.getHealth()`.

