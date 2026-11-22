# AuthLineage: REST API Design & Specification

**Platform:** AuthLineage (Authorization Regression Intelligence Platform)  
**Document ID:** `docs/API_DESIGN.md`  
**Base URL:** `/api/v1`  
**Specification Version:** 1.0.0-PROD  
**Status:** COMPLETE (Phase 1 Baseline)  

---

## 1. API Architecture & Standards

The AuthLineage API is structured according to RESTful principles under the `/api/v1` namespace. It provides full, typed, asynchronous endpoints powering both the React web interface and automated CI/CD security regression workflows.

### 1.1 Global Conventions
- **Request Payloads:** `application/json; charset=utf-8`
- **Response Payloads:** `application/json; charset=utf-8`
- **Date/Time Formatting:** ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`)
- **Error Format:** RFC 7807 Problem Details:
  ```json
  {
    "type": "https://authlineage.local/errors/validation-error",
    "title": "Invalid Request Parameters",
    "status": 400,
    "detail": "Field 'project_id' is required.",
    "instance": "/api/v1/analyses"
  }
  ```
- **CORS Policy:** Allowed in development (`*`), restricted to configured origins in production.
- **Security Boundaries:** Enforced on every execution probe via `assert_sandbox_host(url)`.

---

## 2. API Endpoints Overview

| Area | HTTP Method | Endpoint Path | Description |
|---|---|---|---|
| **System** | `GET` | `/api/v1/health` | Health check, sandbox mode, OS, and DB status |
| **Projects** | `GET` | `/api/v1/projects` | List all tracked projects |
| **Projects** | `POST` | `/api/v1/projects` | Register a new target project |
| **Projects** | `GET` | `/api/v1/projects/{id}` | Retrieve project details and release summaries |
| **Projects** | `PUT` | `/api/v1/projects/{id}` | Update project metadata |
| **Projects** | `DELETE` | `/api/v1/projects/{id}` | Remove a project and cascade delete associated runs |
| **Releases** | `GET` | `/api/v1/projects/{id}/releases` | List chronological releases for a project |
| **Releases** | `POST` | `/api/v1/projects/{id}/releases` | Register a new release version |
| **Routes** | `GET` | `/api/v1/releases/{id}/routes` | List introspected routes for a release |
| **Routes** | `POST` | `/api/v1/releases/{id}/routes/discover`| Trigger AST / runtime route extraction |
| **Analyses** | `GET` | `/api/v1/analyses` | List historical analysis workflows |
| **Analyses** | `POST` | `/api/v1/analyses` | Trigger an 11-step authorization regression analysis |
| **Analyses** | `GET` | `/api/v1/analyses/{id}` | Get status, progress, and finding summaries |
| **Findings** | `GET` | `/api/v1/findings` | Filter and search security findings |
| **Findings** | `GET` | `/api/v1/findings/{id}` | Retrieve full finding details with witness and curl |
| **SRE** | `POST` | `/api/v1/sre/inspect` | Test SRE candidate matching on arbitrary routes |
| **Triage** | `POST` | `/api/v1/triage/evaluate` | Evaluate policy triage rule engine against evidence |
| **Benchmark**| `POST` | `/api/v1/benchmark/run` | Execute controlled benchmark across 7 categories |
| **Benchmark**| `GET` | `/api/v1/benchmark/results`| Retrieve comparative results (Full, Ablations, Baselines)|
| **Evidence** | `GET` | `/api/v1/evidence/{sha256}` | Fetch sanitized content-addressed JSON record |
| **Reports** | `POST` | `/api/v1/reports/export` | Generate exportable Markdown, JSON, or CSV report |
| **Audit** | `GET` | `/api/v1/audit/logs` | Fetch audit trail events with pagination |

---

## 3. Detailed Endpoint Contracts

### 3.1 System Health
- **Endpoint:** `GET /api/v1/health`
- **Response (200 OK):**
  ```json
  {
    "status": "healthy",
    "version": "1.0.0",
    "environment": {
      "python": "3.14.6",
      "os": "Windows",
      "database": "healthy",
      "docker_available": false,
      "sandbox_mode": "enforced (no-egress)"
    }
  }
  ```

### 3.2 Projects Management
- **Endpoint:** `POST /api/v1/projects`
- **Request Body:**
  ```json
  {
    "name": "Document Management Microservice",
    "description": "Multi-tenant document repository with BAC checks",
    "repo_path": "c:\\repos\\doc-service",
    "framework": "flask"
  }
  ```
- **Validation:**
  - `name`: string, 3 to 100 characters, unique.
  - `framework`: enum in `['flask', 'django', 'fastapi', 'generic']`.
  - `repo_path`: string representing valid directory.
- **Response (201 Created):**
  ```json
  {
    "id": "proj-9d4f2b1a",
    "name": "Document Management Microservice",
    "framework": "flask",
    "repo_path": "c:\\repos\\doc-service",
    "created_at": "2026-11-22T12:00:00Z"
  }
  ```

### 3.3 Authorization Analysis Execution
- **Endpoint:** `POST /api/v1/analyses`
- **Request Body:**
  ```json
  {
    "project_id": "proj-9d4f2b1a",
    "vuln_release_id": "rel-v1.0.0",
    "fixed_release_id": "rel-v1.0.1",
    "later_release_id": "rel-v2.0.0",
    "probe_budget": 50,
    "mode": "default"
  }
  ```
- **Validation:**
  - `project_id`, `vuln_release_id`, `fixed_release_id`, `later_release_id` must exist.
  - `probe_budget`: integer between 5 and 500.
  - `mode`: enum in `['default', 'strict', 'lenient']`.
- **Response (202 Accepted):**
  ```json
  {
    "analysis_id": "an-4c7b8e9f",
    "status": "RUNNING",
    "progress": 0.09,
    "current_step": "Extracting route inventories",
    "estimated_seconds": 1.5
  }
  ```

### 3.4 Findings Retrieval
- **Endpoint:** `GET /api/v1/findings?severity=CRITICAL&triage=REGRESSION`
- **Query Parameters:**
  - `project_id` (optional): Filter by project.
  - `severity` (optional): `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`.
  - `triage` (optional): `REGRESSION`, `INTENDED`, `UNCERTAIN`, `NO_RELAXATION`.
- **Response (200 OK):**
  ```json
  {
    "total": 1,
    "findings": [
      {
        "id": "find-1a8c3d",
        "project_id": "proj-9d4f2b1a",
        "title": "Authorization Bypass Reintroduced on Bulk Export Endpoint",
        "severity": "CRITICAL",
        "triage_label": "REGRESSION",
        "orig_route": "GET /api/docs/{id}",
        "regressed_route": "POST /api/docs/export",
        "sre_score": 0.88,
        "rule_id": "R1_FIX_REVERTED_IN_BATCH",
        "remediation": "Apply TenantAccessCheck guard to each item in the export loop.",
        "created_at": "2026-11-22T12:05:00Z"
      }
    ]
  }
  ```

### 3.5 Semantic Route Equivalence (SRE) Probe Evaluation
- **Endpoint:** `POST /api/v1/sre/inspect`
- **Request Body:**
  ```json
  {
    "witness": {
      "route": "GET /api/docs/{id}",
      "op_kind": "READ",
      "target_canary_id": "doc-sec-99"
    },
    "candidate_route": {
      "method": "POST",
      "path": "/api/docs/export"
    }
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "outcome": "MATCHED",
    "score": 0.88,
    "threshold": 0.50,
    "hard_constraints": {
      "e1_method_compatibility": 1.0,
      "e2_resource_identity_binding": 1.0,
      "e5_effect_kind_equality": 1.0,
      "e6_transition_class_equality": 1.0
    },
    "soft_signals": {
      "e3_column_set_similarity": 0.75,
      "e4_schema_cosine_similarity": 0.82
    },
    "is_bulk": true
  }
  ```

### 3.6 Benchmark Execution & Comparative Evaluation
- **Endpoint:** `POST /api/v1/benchmark/run`
- **Request Body:**
  ```json
  {
    "seeds": 30,
    "categories": [
      "REG_direct", "REG_moved", "REG_bulk", "REG_archived",
      "INTENDED", "UNCERTAIN", "NOCHANGE"
    ]
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "run_id": "bench-7f8e1a",
    "total_cases": 210,
    "methods": {
      "Full AuthLineage": { "precision": 1.0, "recall": 1.0, "f1": 1.0, "fpr_intended": 0.0 },
      "No-SRE Ablation": { "precision": 1.0, "recall": 0.25, "f1": 0.40, "fpr_intended": 0.0 },
      "No-Triage Ablation": { "precision": 0.80, "recall": 1.0, "f1": 0.889, "fpr_intended": 1.0 },
      "PoC Replay Baseline": { "precision": 1.0, "recall": 0.25, "f1": 0.40, "fpr_intended": 0.0 },
      "Differential Replay Baseline": { "precision": 0.80, "recall": 1.0, "f1": 0.889, "fpr_intended": 1.0 },
      "Path Similarity Baseline": { "precision": 1.0, "recall": 0.50, "f1": 0.667, "fpr_intended": 0.0 },
      "Effect-Kind Only Baseline": { "precision": 0.80, "recall": 1.0, "f1": 0.889, "fpr_intended": 1.0 }
    },
    "statistics": {
      "headline_p_value": 0.0001,
      "cluster_bootstrap_95_ci": [0.985, 1.000]
    }
  }
  ```

---

## 4. Error Handling & Status Codes

| HTTP Status | Semantic Meaning | Usage in AuthLineage |
|---|---|---|
| `200 OK` | Request succeeded | Successful GET, PUT, or synchronous computation |
| `201 Created` | Entity created | Successful resource registration (Project, Release) |
| `202 Accepted` | Processing started | Long-running workflow queued (Analysis, Benchmark) |
| `400 Bad Request` | Client error | Schema validation failure, missing required field |
| `403 Forbidden` | Access denied | Unauthorized operation attempted |
| `404 Not Found` | Entity missing | Requested project, release, or finding ID does not exist |
| `422 Unprocessable` | Semantic error | Unsafe probe destination rejected by `assert_sandbox_host` |
| `500 Server Error` | Internal failure | Unhandled backend exception |

