# Phase 13 API Changes & New Endpoints Specification
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview of New Endpoints

Phase 13 introduces 18 new REST API routes expanding real-world security operations:

| Category | Method | Path | Description |
| :--- | :--- | :--- | :--- |
| **Release Comparison** | `POST` | `/api/releases/compare` | Two-panel structural & behavioral comparison. |
| **Principals** | `GET` | `/api/projects/<id>/principals` | List test principals with HMAC-masked secrets. |
| | `POST` | `/api/projects/<id>/principals` | Create test principal persona. |
| | `GET` | `/api/principals/<id>` | Retrieve single principal details. |
| | `PUT` | `/api/principals/<id>` | Update principal config. |
| | `DELETE` | `/api/principals/<id>` | Remove principal persona. |
| | `POST` | `/api/principals/<id>/validate` | Probe and verify synthesized auth headers. |
| **Scenarios** | `GET` | `/api/projects/<id>/scenarios` | List authorization test scenarios. |
| | `POST` | `/api/projects/<id>/scenarios` | Create scenario specification. |
| | `GET` | `/api/scenarios/<id>` | Get scenario by ID. |
| | `PUT` | `/api/scenarios/<id>` | Update scenario specification. |
| | `DELETE` | `/api/scenarios/<id>` | Delete scenario. |
| | `POST` | `/api/scenarios/<id>/run` | Execute single scenario against target. |
| | `POST` | `/api/projects/<id>/scenarios/run-all` | Batch-execute all scenarios for project. |
| **Monitors** | `GET` | `/api/projects/<id>/monitors` | List continuous monitors for project. |
| | `POST` | `/api/projects/<id>/monitors` | Create continuous monitor. |
| | `GET` | `/api/monitors` | List all system monitors. |
| | `GET` | `/api/monitors/<id>` | Get monitor details. |
| | `PUT` | `/api/monitors/<id>` | Update monitor settings. |
| | `DELETE` | `/api/monitors/<id>` | Delete monitor. |
| | `POST` | `/api/monitors/<id>/trigger` | Trigger monitor check. |
| | `POST` | `/api/projects/<id>/webhook` | CI/CD webhook ingestion endpoint. |
| **Timeline** | `GET` | `/api/timeline` | Query chronological security events stream. |
| | `GET` | `/api/timeline/summary` | Timeline metrics aggregated by severity and type. |
| **Reports** | `POST` | `/api/reports/generate` | Enhanced with ReportLab PDF export & 13 sections. |

---

## 2. Request/Response Contracts

### POST `/api/releases/compare`
```json
// Request
{
  "base_release_id": "rel-v1",
  "target_release_id": "rel-v2"
}

// Response (200 OK)
{
  "base_release": { "id": "rel-v1", "version": "1.0.0", "route_count": 42 },
  "target_release": { "id": "rel-v2", "version": "2.0.0", "route_count": 46 },
  "structural_summary": { ... },
  "structural_details": { "added": [...], "removed": [...], ... },
  "behavioral_summary": { ... },
  "behavioral_details": [ ... ]
}
```

### POST `/api/principals/<id>/validate`
```json
// Response (200 OK)
{
  "principal_id": "princ-101",
  "name": "Acme Admin User",
  "role": "admin",
  "status": "VALID",
  "has_tenant_isolation": true,
  "tenant_id": "tenant-corp-a",
  "permission_count": 2,
  "headers_preview": {
    "Authorization": "Bearer [REDACTED_BEARER_TOKEN]"
  },
  "messages": ["Bearer token present and configured."]
}
```
