# AUTHLINEAGE — API DEVELOPER GUIDE
**Complete REST Specification, Authentication Headers, Python SDK & CI/CD Examples**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. OVERVIEW

The AuthLineage REST API enables CI/CD pipelines, security orchestration platforms (SOAR), and developers to automate authorization regression checks as part of continuous delivery.

### Base URLs
- **Local Development / Docker:** `http://localhost:5000`
- **OpenAPI 3.0 Specification:** `GET /api/openapi.json`

---

## 2. AUTHENTICATION & HEADERS

AuthLineage accepts authentication via either:
1. `X-API-Key: al_live_<token>`
2. `Authorization: Bearer al_live_<token>`

### Multi-Tenancy Scoping Header
Include `X-Workspace-ID: <workspace_id>` to scope requests to a specific team workspace (defaults to `default-workspace`).

### Correlation Tracking Header
You may supply an optional `X-Correlation-ID: <uuid>` to trace requests through the backend logs.

---

## 3. CORE ENDPOINT RECIPES

### 3.1 Probing a Release Candidate Service (SSRF-Protected)
```bash
curl -X POST http://localhost:5000/api/onboarding/probe \
  -H "Content-Type: application/json" \
  -H "X-API-Key: al_live_test_key" \
  -d '{"target_url": "http://127.0.0.1:8000"}'
```

### 3.2 Submitting an Asynchronous Release Analysis
```bash
curl -X POST http://localhost:5000/api/jobs \
  -H "Content-Type: application/json" \
  -H "X-API-Key: al_live_test_key" \
  -d '{
    "job_type": "ANALYSIS",
    "payload": {
      "project_id": "proj-doc-bench",
      "name": "CI-Automated-Release-Check-v1.2.0",
      "config": {
        "baseline_release_id": "rel-v110",
        "candidate_release_id": "rel-v120-direct"
      }
    }
  }'
```
*Response (HTTP 202 Accepted):*
```json
{
  "job_id": "job-4f81c9a012de",
  "status": "QUEUED",
  "message": "Job queued for processing"
}
```

### 3.3 Polling Job Progress
```bash
curl http://localhost:5000/api/jobs/job-4f81c9a012de \
  -H "X-API-Key: al_live_test_key"
```

### 3.4 Triage Status Update for a Finding
```bash
curl -X PATCH http://localhost:5000/api/findings/finding-doc-bench-direct-read \
  -H "Content-Type: application/json" \
  -H "X-API-Key: al_live_test_key" \
  -d '{
    "workflow_status": "IN_PROGRESS",
    "notes": "Remediation patch scheduled for hotfix branch."
  }'
```

### 3.5 Adding an Investigation Note
```bash
curl -X POST http://localhost:5000/api/findings/finding-doc-bench-direct-read/comments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: al_live_test_key" \
  -d '{
    "author": "Alice (AppSec)",
    "comment_text": "Verified with development team: intentional role change not documented in PR #412."
  }'
```

---

## 4. PYTHON SDK EXAMPLE

```python
import requests

class AuthLineageClient:
    def __init__(self, base_url="http://localhost:5000", api_key=None, workspace_id="default-workspace"):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        if api_key:
            self.session.headers["X-API-Key"] = api_key
        self.session.headers["X-Workspace-ID"] = workspace_id

    def check_health(self):
        return self.session.get(f"{self.base_url}/api/health").json()

    def submit_analysis(self, project_id, baseline_id, candidate_id):
        payload = {
            "job_type": "ANALYSIS",
            "payload": {
                "project_id": project_id,
                "config": {
                    "baseline_release_id": baseline_id,
                    "candidate_release_id": candidate_id,
                }
            }
        }
        return self.session.post(f"{self.base_url}/api/jobs", json=payload).json()

    def get_job_status(self, job_id):
        return self.session.get(f"{self.base_url}/api/jobs/{job_id}").json()
```

