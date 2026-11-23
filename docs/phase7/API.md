# Phase 7: REST API Specification

The following endpoints extend the AuthLineage REST API under `/api/v1/` to support Regression Localization, Content-Addressed Storage, and the Controlled Benchmark Framework.

---

## 1. Regression Localization Endpoints

### `POST /api/v1/localization/evaluate`
Executes bisection or linear regression localization across a sequence of releases.

**Request Body**:
```json
{
  "project_id": "proj_demo",
  "releases": [
    {"release_id": "rel_v10", "version": "1.0.0", "commit_hash": "a1b2c3", "build_status": "BUILDABLE", "order_index": 0},
    {"release_id": "rel_v11", "version": "1.1.0", "commit_hash": "b2c3d4", "build_status": "BUILDABLE", "order_index": 1},
    {"release_id": "rel_v12", "version": "1.2.0", "commit_hash": "c3d4e5", "build_status": "UNBUILDABLE", "order_index": 2},
    {"release_id": "rel_v13", "version": "1.3.0", "commit_hash": "d4e5f6", "build_status": "BUILDABLE", "order_index": 3}
  ],
  "reference_fixed_release_id": "rel_v10",
  "reference_vulnerable_release_id": "rel_v13",
  "witness_id": "wit_user_delete_01",
  "target_route": "/api/users/{id}",
  "strategy": "BISECTION"
}
```

**Response (200 OK)**:
```json
{
  "id": "loc_run_9f4e2a",
  "outcome": "AMBIGUOUS_RANGE",
  "first_regressed_release": null,
  "last_safe_release": "rel_v11",
  "ambiguous_interval": ["rel_v11", "rel_v13"],
  "evaluations_performed": 2,
  "releases_skipped": 1,
  "reasoning_trace": [
    "Confirmed baseline rel_v10 is DENIED.",
    "Target rel_v13 is ALLOWED.",
    "Release rel_v12 is unbuildable; searching adjacent buildable release rel_v11.",
    "Evaluated rel_v11: DENIED.",
    "Interval [rel_v11, rel_v13] contains unbuildable releases; returning AMBIGUOUS_RANGE."
  ],
  "observations": [ ... ],
  "fingerprint_sha256": "4b68ef..."
}
```

### `GET /api/v1/localization/runs`
Lists historical localization runs, optionally filtered by `?project_id=...`.

### `GET /api/v1/localization/{id}`
Retrieves a specific localization run by ID with its full observation trace.

---

## 2. Content-Addressed Storage (CAS) Endpoints

### `GET /api/v1/storage/record/{content_hash}`
Retrieves a stored record by its SHA-256 address.
- Verifies integrity upon reading. Returns `404 Not Found` if missing, or `400 Bad Request` if tampered on disk.

### `GET /api/v1/storage/verify/{content_hash}`
Verifies the cryptographic integrity of a stored record on disk.

**Response (200 OK)**:
```json
{
  "content_hash": "a1b2c3d4e5f6...",
  "verified": true,
  "record_type": "witness",
  "byte_size": 1420
}
```

### `POST /api/v1/storage/export-bundle`
Exports a self-contained ZIP archive bundle containing canonical records and a manifest of the specified hashes.

---

## 3. Benchmark Framework Endpoints

### `POST /api/v1/benchmark/datasets`
Generates and persists a reproducible benchmark suite.
- Body: `{"master_seed": 42, "n_instances": 5}`

### `GET /api/v1/benchmark/manifest`
Retrieves the standard pre-generated benchmark manifest (`benchmarks/controlled/manifest.json`).

### `GET /api/v1/benchmark/cases`
Lists benchmark cases with optional query filters: `?dataset_id=...&category=REG_moved`.

### `POST /api/v1/benchmark/run-method`
Executes an evaluation method (`authlineage_full`, `poc_replay`, etc.) over a benchmark dataset with probe budget enforcement.

