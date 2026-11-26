# AUTHLINEAGE — MULTI-USER WORKSPACES & ROLE-BASED ACCESS CONTROL
## 5-Tier RBAC Taxonomy, Workspace Boundaries & Multi-Tenant Isolation
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Identity, Tenant Scoping & Authorization Matrix  

---

## 1. 5-TIER ENTERPRISE ROLE HIERARCHY

AuthLineage defines 5 discrete workspace roles structured hierarchically:

$$\text{VIEWER} \le \text{DEVELOPER} \le \text{SECURITY\_ANALYST} \le \text{ADMIN} \le \text{OWNER}$$

| Role | Level | Primary Persona | Key Responsibilities |
| :--- | :---: | :--- | :--- |
| `OWNER` | **5** | Platform Executive / Team Lead | Full workspace ownership, billing, member role elevation to Admin/Owner, workspace deletion. |
| `ADMIN` | **4** | AppSec Lead / DevSecOps Admin | Manage members, configure CI/CD integrations, generate API keys, trigger hot backups, manage background jobs. |
| `SECURITY_ANALYST`| **3** | Security Engineer / Penetration Tester | Run differential authorization analyses, triage policy shifts, manage test attack scenarios, write investigation notes. |
| `DEVELOPER` | **2** | Software Developer / Engineering Lead | View discovered routes, execute local development probes, view source code regression locations. |
| `VIEWER` | **1** | Compliance Auditor / Read-Only Stakeholder| View findings, export executive reports, inspect authorization graphs, inspect security timeline. |

*(Note: Legacy `"ENGINEER"` tokens are automatically aliased to `DEVELOPER` (Level 2) to preserve backward compatibility.)*

---

## 2. GRANULAR PERMISSION MATRIX

| Permission | Minimum Required Role | VIEWER | DEVELOPER | SECURITY_ANALYST | ADMIN | OWNER |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `view_findings` | `VIEWER` | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `view_reports` | `VIEWER` | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `view_graph` | `VIEWER` | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `view_timeline` | `VIEWER` | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `view_routes` | `DEVELOPER` | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `trigger_probe` | `DEVELOPER` | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `view_code_locations` | `DEVELOPER` | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `run_analysis` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `triage_finding` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `write_notes` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `manage_scenarios` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `manage_monitors` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `link_findings` | `SECURITY_ANALYST` | :x: | :x: | :white_check_mark: | :white_check_mark: | :white_check_mark: |
| `manage_projects` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `manage_releases` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `manage_members` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `manage_integrations`| `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `manage_api_keys` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `trigger_backup` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `manage_jobs` | `ADMIN` | :x: | :x: | :x: | :white_check_mark: | :white_check_mark: |
| `delete_workspace` | `OWNER` | :x: | :x: | :x: | :x: | :white_check_mark: |
| `transfer_ownership` | `OWNER` | :x: | :x: | :x: | :x: | :white_check_mark: |

---

## 3. MULTI-TENANT WORKSPACE ISOLATION

AuthLineage enforces strict data isolation across tenant boundaries:

1. **Relational Isolation:** Every project, release, route, finding, evidence record, job, monitor, and investigation note is scoped by `workspace_id`.
2. **Backend Enforcement:** The backend intercepts all requests and evaluates the user's active workspace membership against the targeted resource. If a user attempts to access an asset belonging to another workspace, the API returns `403 Forbidden` or `404 Not Found`.
3. **Multi-Workspace Membership:** Users may belong to multiple workspaces with different roles (e.g., `ADMIN` in Workspace A, `VIEWER` in Workspace B). The `POST /api/v1/auth/switch-workspace` endpoint securely updates the active workspace context in the session store.
