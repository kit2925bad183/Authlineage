# AUTHLINEAGE — INFORMATION ARCHITECTURE
## Sitemap, Navigation Taxonomy, Screen Routing, and Workflow States

**Document Version**: 1.0.0  
**Date**: 2026-11-23  
**Design Team**: AuthLineage UX Architecture Group  

---

### 1. Navigation Sitemap and Taxonomy

The redesigned navigation groups AuthLineage's 14 pages into 4 functional tiers:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        AUTHLINEAGE SITEMAP                             │
├────────────────────────────────────────────────────────────────────────┤
│ 1. OVERVIEW                                                            │
│    ├── Dashboard                (/dashboard)                           │
│    └── Security Activity        (/dashboard#activity)                  │
│                                                                        │
│ 2. APPLICATION SECURITY                                                │
│    ├── Applications             (/projects)                            │
│    ├── Release Topologies       (/releases)                            │
│    └── Route Explorer           (/routes)                              │
│                                                                        │
│ 3. ANALYSIS & INVESTIGATION                                            │
│    ├── Run Analysis             (/analysis)                            │
│    ├── SRE Inspector            (/sre)                                 │
│    ├── Policy Triage            (/triage)                              │
│    ├── Regression Timeline      (/timeline)                            │
│    └── Security Findings        (/findings)                            │
│                                                                        │
│ 4. RESEARCH & AUDIT                                                    │
│    ├── Benchmark Lab            (/benchmarks)                          │
│    ├── Experimental Analytics   (/experiments)                         │
│    ├── App Integrations         (/integrations)                        │
│    ├── Evidence Explorer        (/evidence)                            │
│    ├── Report Generator         (/reports)                             │
│    └── Settings & Health        (/settings)                            │
└────────────────────────────────────────────────────────────────────────┘
```

---

### 2. User Journey Workflows

#### Journey 1: Route Discovery to Regression Localization
1. **User lands on Dashboard**: Reviews the KPI stat cards (Monitored Apps, Route Inventory, Regressions).
2. **Navigates to Route Explorer**: Filters by `DELETE` methods and views parameterized route templates.
3. **Drills into Security Finding**: Clicks on finding `FINDING-IDOR-01` to view the affected endpoint `/api/v1/documents/{id}`.
4. **Inspects SRE Mapping**: Verifies that `/api/v1/admin/settings` mapped to `/api/v2/system/settings` with SRE score 0.88.
5. **Inspects Policy Triage**: Observes that the authorization relaxation on Tenant B is classified as `ACCIDENTAL_REGRESSION` via Rule 5 (Anti-intent check removed).
6. **Views Regression Timeline**: Pinpoints the introducing commit hash (`feat(routes): migrate admin routes`) across Git release history.
7. **Inspects Immutable Evidence**: Opens the Evidence Explorer, reviews redacted headers, verifies the SHA-256 hash, and exports an audit report.

---

### 3. Global Shortcuts and Command Palette (`Ctrl + K`)

The Command Palette allows instant access from any screen:
- `Ctrl + K` opens the modal.
- Search filters across all navigation links, registered applications, releases, routes, and recent findings.
- Arrow keys navigate items; `Enter` activates the selected action; `Escape` closes the palette.

