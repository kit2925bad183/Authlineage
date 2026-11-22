# Policy Evolution Triage (PET) — REST API Specification

## 1. Overview

The AuthLineage Policy Evolution Triage API exposes deterministic evaluation, historical audit queries, evidence inspection, and live re-evaluation capabilities over HTTP.

- **Base URL**: `/api/v1/triage` (aliases supported under `/api/triage`)
- **Content Type**: `application/json`
- **Data Protection**: All responses are processed through `sanitize_evidence_dict()` to mask credentials, authorization tokens, session cookies, and secrets.

---

## 2. Endpoints

### 2.1 Evaluate Policy Evolution Finding
Evaluates an authorization change observation against ordered decision rules and records the run and evidence in the SQLite database.

- **Method**: `POST`
- **Path**: `/api/v1/triage/evaluate`
- **Request Body**:
  ```json
  {
    "mapping_outcome": "MATCHED",
    "relaxed": true,
    "legit_control_ok": true,
    "observation_stable": true,
    "project_id": "proj-doc-bench",
    "release_id": "rel-v2",
    "finding_id": "find-001",
    "route": "/api/v1/metrics",
    "operation": "read",
    "mode": "default",
    "evidence_items": [
      {
        "evidence_id": "ev-01",
        "evidence_type": "test_asserts_new_access",
        "source_file": "tests/test_metrics.py",
        "line_range": "42-58",
        "description": "Integration test validating public read access",
        "confidence": 1.0,
        "verified": true
      },
      {
        "evidence_id": "ev-02",
        "evidence_type": "release_note",
        "source_file": "docs/RELEASE_NOTES.md",
        "description": "Public telemetry metrics exposed for Prometheus monitoring",
        "confidence": 1.0,
        "verified": true
      }
    ]
  }
  ```
- **Response** (`201 Created`):
  ```json
  {
    "triage_id": "trg-a1b2c3d4e5f6",
    "outcome": "INTENDED",
    "rule_id": "R4_corroborated_intent",
    "human_explanation": "INTENTIONAL POLICY EVOLUTION: The authorization relaxation on this operation is corroborated by both an automated test asserting public access and independent documentation.",
    "machine_explanation": {
      "outcome": "INTENDED",
      "rule_id": "R4_corroborated_intent",
      "triage_mode": "default",
      "supporting_evidence_count": 2,
      "contradicting_evidence_count": 0,
      "missing_evidence_count": 0
    },
    "supporting_evidence_ids": ["ev-01", "ev-02"],
    "contradicting_evidence_ids": [],
    "missing_evidence": [],
    "mapping_status": "MATCHED",
    "relaxation_status": true,
    "triage_mode": "default",
    "engine_version": "1.0.0",
    "input_fingerprint": "c5d1...3a",
    "result_fingerprint": "8e4b...9f"
  }
  ```

---

### 2.2 Retrieve Triage Run Record
Retrieves a single historical triage run with its rule trace, fingerprints, and explanations.

- **Method**: `GET`
- **Path**: `/api/v1/triage/<triage_id>`
- **Response** (`200 OK`):
  ```json
  {
    "id": "trg-a1b2c3d4e5f6",
    "project_id": "proj-doc-bench",
    "release_id": "rel-v2",
    "finding_id": "find-001",
    "route": "/api/v1/metrics",
    "operation": "read",
    "outcome": "INTENDED",
    "rule_id": "R4_corroborated_intent",
    "mode": "default",
    "human_explanation": "...",
    "machine_explanation": {},
    "supporting_evidence_ids": ["ev-01", "ev-02"],
    "contradicting_evidence_ids": [],
    "missing_evidence": [],
    "input_fingerprint": "...",
    "result_fingerprint": "...",
    "created_at": "2026-11-22T17:46:00+00:00"
  }
  ```

---

### 2.3 Retrieve Associated Evidence Pack
Retrieves the raw and verified evidence records associated with a triage run.

- **Method**: `GET`
- **Path**: `/api/v1/triage/<triage_id>/evidence`
- **Response** (`200 OK`):
  ```json
  {
    "triage_id": "trg-a1b2c3d4e5f6",
    "evidence": [
      {
        "id": "tev-998877665544",
        "evidence_id": "ev-01",
        "evidence_type": "test_asserts_new_access",
        "polarity": "intent",
        "strength": "strong",
        "source_file": "tests/test_metrics.py",
        "line_range": "42-58",
        "description": "Integration test validating public read access",
        "verified": 1,
        "content_hash": "..."
      }
    ]
  }
  ```

---

### 2.4 Retrieve Explanation Package
Retrieves human and machine explanation structures for a triage run.

- **Method**: `GET`
- **Path**: `/api/v1/triage/<triage_id>/explanation`
- **Response** (`200 OK`):
  ```json
  {
    "triage_id": "trg-a1b2c3d4e5f6",
    "outcome": "INTENDED",
    "rule_id": "R4_corroborated_intent",
    "mode": "default",
    "human_explanation": "...",
    "machine_explanation": {},
    "supporting_evidence_ids": ["ev-01", "ev-02"],
    "contradicting_evidence_ids": [],
    "missing_evidence": []
  }
  ```

---

### 2.5 Live Re-Evaluate Triage Record
Re-evaluates an existing triage run under a different mode or updated evidence set without modifying the historical run record. A new historical run record is created and linked.

- **Method**: `POST`
- **Path**: `/api/v1/triage/<triage_id>/re-evaluate`
- **Request Body**:
  ```json
  {
    "mode": "strict"
  }
  ```
- **Response** (`200 OK`):
  ```json
  {
    "triage_id": "trg-f1e2d3c4b5a6",
    "previous_triage_id": "trg-a1b2c3d4e5f6",
    "outcome": "UNCERTAIN",
    "rule_id": "R5_strict_doc_only",
    "triage_mode": "strict"
  }
  ```

---

### 2.6 List Historical Triage Runs
Lists historical triage runs with filtering options.

- **Method**: `GET`
- **Path**: `/api/v1/triage/runs?project_id=proj-1&outcome=REGRESSION&limit=25`
- **Query Parameters**:
  - `project_id` (optional): Filter by project ID.
  - `release_id` (optional): Filter by release ID.
  - `outcome` (optional): Filter by outcome (`REGRESSION`, `INTENDED`, `UNCERTAIN`, `INSUFFICIENT`, `NO_RELAXATION`).
  - `limit` (default: 50): Number of records.
  - `offset` (default: 0): Pagination offset.
- **Response** (`200 OK`):
  ```json
  {
    "runs": [ ... ],
    "count": 1
  }
  ```
