# Investigation Context Engine & Secret Sanitization

## 1. Overview
The **Investigation Context Engine** (`authlineage/intelligence/context_engine.py`) aggregates and formats structured, access-controlled security context for findings. It acts as the intermediary between raw database storage and consumer surfaces (the Security Assistant, Investigation Workspace, and Export Reports).

Context assembly is subject to two mandatory operational constraints:
1. **Workspace & Project Isolation**: Enforces tenant boundary controls so that investigations cannot view or traverse assets belonging to other projects.
2. **Comprehensive Secret & Credential Scrubbing**: Automatically scrubs sensitive auth tokens, passwords, private keys, and session cookies from HTTP headers, request payloads, and route metadata before any data is passed to UI panels or AI assistants.

---

## 2. Redaction Architecture & Patterns

The sanitization pipeline executes recursive deep-scrubbing across strings, dictionaries, and nested JSON payloads using regular expressions and key matching:

| Secret Type | Regex Pattern / Keyword Trigger | Redacted Replacement |
| :--- | :--- | :--- |
| **Bearer Tokens** | `Bearer\s+[A-Za-z0-9_\-\.]{8,}` | `Bearer [REDACTED_TOKEN]` |
| **Basic Auth** | `Basic\s+[A-Za-z0-9+/=]{8,}` | `Basic [REDACTED_CREDENTIALS]` |
| **JSON Password Keys** | `("password"\s*:\s*)"[^"]+"` | `"password": "[REDACTED]"` |
| **API / Access Keys** | `("(?:api_key|secret|token)"\s*:\s*)"[^"]+"` | `"$1": "[REDACTED]"` |
| **Session Cookies** | `(session\|connect\.sid\|csrf_token)=[^;&\s]+` | `$1=[REDACTED_COOKIE]` |
| **Private Keys** | `-----BEGIN [A-Z ]+ PRIVATE KEY-----[^-]+-----END...` | `[REDACTED_PRIVATE_KEY]` |

---

## 3. Structured Context Data Model

For any queried finding, the engine builds a multi-level context dictionary:
```json
{
  "finding": {
    "id": "finding-uuid",
    "project_id": "proj-uuid",
    "triage_outcome": "REGRESSION",
    "severity": "CRITICAL",
    "category": "BAC",
    "method": "DELETE",
    "path_template": "/api/v1/accounts/{id}",
    "description": "Unauthorized deletion allowed in candidate release",
    "baseline_status": 403,
    "candidate_status": 204
  },
  "route_metadata": {
    "id": "route-uuid",
    "handler": "accounts.delete",
    "file_path": "src/views/accounts.py",
    "line_number": 42,
    "guards": null
  },
  "releases": {
    "baseline": { "version": "v1.0.0", "commit_hash": "a1b2c3d" },
    "candidate": { "version": "v1.1.0", "commit_hash": "e4f5g6h" }
  },
  "evidence": [
    {
      "id": "ev-1",
      "type": "http_probe",
      "principal_id": "unprivileged_user",
      "details": {
        "status": 204,
        "authorization": "Bearer [REDACTED_TOKEN]"
      }
    }
  ],
  "related_findings": [...],
  "links": [...],
  "notes": [...]
}
```

---

## 4. Markdown Rendering Mode
In addition to JSON serialization, `InvestigationContextEngine.format_context_markdown()` renders human-readable investigation briefs suitable for copy-pasting into Jira tickets, GitHub issues, or SOC incident reports.

---

## 5. API Specification

- **Endpoint**: `GET /api/v1/intelligence/context/{finding_id}?project_id={project_id}`
- **Security Check**: Rejects access if `project_id` does not match finding ownership.
- **Output**: JSON object containing both `finding`, `route_metadata`, `releases`, `evidence`, and formatted `markdown_summary`.
