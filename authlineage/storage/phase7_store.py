"""Database persistence, migrations, and repositories for Phase 7 (Localization, Evidence, Benchmarks)."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from authlineage.benchmark.case_models import BenchmarkCase, BenchmarkManifest, MethodResult
from authlineage.localization.models import LocalizationResult, ReleaseObservation
from authlineage.storage.db import db

PHASE7_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS localization_runs (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    outcome TEXT NOT NULL,
    first_affected_release TEXT,
    previous_unaffected_release TEXT,
    lower_bound TEXT,
    upper_bound TEXT,
    candidate_operation TEXT,
    route TEXT,
    method TEXT,
    input_fingerprint TEXT NOT NULL,
    result_fingerprint TEXT NOT NULL,
    algorithm_version TEXT NOT NULL DEFAULT '1.0.0',
    reasoning_trace_json TEXT DEFAULT '[]',
    oracle_outcomes_json TEXT DEFAULT '{}',
    releases_evaluated_json TEXT DEFAULT '[]',
    releases_skipped_json TEXT DEFAULT '[]',
    build_failures_json TEXT DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS release_observations (
    id TEXT PRIMARY KEY,
    localization_run_id TEXT NOT NULL,
    release_id TEXT NOT NULL,
    state TEXT NOT NULL,
    buildable INTEGER NOT NULL DEFAULT 1,
    build_error TEXT,
    oracle_verdict TEXT,
    effect_category TEXT,
    status_code INTEGER,
    probed_route TEXT,
    probed_method TEXT,
    evidence_hash TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(localization_run_id) REFERENCES localization_runs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS benchmark_datasets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    master_seed INTEGER NOT NULL,
    n_instances INTEGER NOT NULL,
    total_cases INTEGER NOT NULL,
    category_counts_json TEXT DEFAULT '{}',
    manifest_hash TEXT NOT NULL,
    manifest_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS benchmark_cases (
    id TEXT PRIMARY KEY,
    dataset_id TEXT NOT NULL,
    case_uid TEXT NOT NULL,
    category TEXT NOT NULL,
    instance_seed INTEGER NOT NULL,
    target_id TEXT NOT NULL,
    expected_regression INTEGER NOT NULL,
    expected_triage TEXT NOT NULL,
    case_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(dataset_id) REFERENCES benchmark_datasets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS benchmark_runs (
    id TEXT PRIMARY KEY,
    dataset_id TEXT NOT NULL,
    method_id TEXT NOT NULL,
    cases_evaluated INTEGER NOT NULL,
    probe_count INTEGER NOT NULL,
    duration_ms REAL NOT NULL,
    summary_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY(dataset_id) REFERENCES benchmark_datasets(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_localization_project ON localization_runs(project_id);
CREATE INDEX IF NOT EXISTS idx_localization_fingerprint ON localization_runs(input_fingerprint);
CREATE INDEX IF NOT EXISTS idx_release_observations_run ON release_observations(localization_run_id);
CREATE INDEX IF NOT EXISTS idx_benchmark_cases_dataset ON benchmark_cases(dataset_id);
CREATE INDEX IF NOT EXISTS idx_benchmark_cases_category ON benchmark_cases(category);
CREATE INDEX IF NOT EXISTS idx_benchmark_runs_dataset ON benchmark_runs(dataset_id);
"""

ROLLBACK_PHASE7_SCHEMA_SQL = """
DROP TABLE IF EXISTS benchmark_runs;
DROP TABLE IF EXISTS benchmark_cases;
DROP TABLE IF EXISTS benchmark_datasets;
DROP TABLE IF EXISTS release_observations;
DROP TABLE IF EXISTS localization_runs;
"""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def apply_migration_phase7() -> None:
    """Applies the Phase 7 database schema migration."""
    conn = db.get_connection()
    with conn:
        conn.executescript(PHASE7_SCHEMA_SQL)


def rollback_migration_phase7() -> None:
    """Rolls back the Phase 7 database schema migration (for migration testing)."""
    conn = db.get_connection()
    with conn:
        conn.executescript(ROLLBACK_PHASE7_SCHEMA_SQL)


class LocalizationStore:
    """Persistence repository for localization runs and individual release observations."""

    def __init__(self) -> None:
        apply_migration_phase7()

    def save_run(
        self,
        result: LocalizationResult,
        project_id: Optional[str] = None,
        candidate_operation: Optional[str] = None,
        route: Optional[str] = None,
        method: Optional[str] = None,
        observations: Optional[Dict[str, ReleaseObservation]] = None,
    ) -> str:
        loc_id = f"loc-{uuid.uuid4().hex[:12]}"
        now = _utcnow()

        db.execute(
            """
            INSERT INTO localization_runs (
                id, project_id, outcome, first_affected_release,
                previous_unaffected_release, lower_bound, upper_bound,
                candidate_operation, route, method, input_fingerprint,
                result_fingerprint, algorithm_version, reasoning_trace_json,
                oracle_outcomes_json, releases_evaluated_json,
                releases_skipped_json, build_failures_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                loc_id,
                project_id,
                result.outcome,
                result.first_affected_release,
                result.previous_unaffected_release,
                result.lower_bound,
                result.upper_bound,
                candidate_operation,
                route,
                method,
                result.input_fingerprint,
                result.result_fingerprint,
                result.algorithm_version,
                json.dumps(result.reasoning_trace),
                json.dumps(result.oracle_outcomes),
                json.dumps(result.releases_evaluated),
                json.dumps(result.releases_skipped),
                json.dumps(result.build_failures),
                now,
            ),
        )

        if observations:
            for rid, obs in observations.items():
                obs_id = f"robs-{uuid.uuid4().hex[:12]}"
                db.execute(
                    """
                    INSERT INTO release_observations (
                        id, localization_run_id, release_id, state,
                        buildable, build_error, oracle_verdict, effect_category,
                        status_code, probed_route, probed_method, evidence_hash, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        obs_id,
                        loc_id,
                        obs.release_id,
                        obs.state,
                        1 if obs.buildable else 0,
                        obs.build_error,
                        obs.oracle_verdict,
                        obs.effect_category,
                        obs.status_code,
                        obs.probed_route,
                        obs.probed_method,
                        obs.evidence_hash,
                        now,
                    ),
                )

        db.commit()
        return loc_id

    def get_run(self, loc_id: str) -> Optional[Dict[str, Any]]:
        row = db.fetchone("SELECT * FROM localization_runs WHERE id = ?;", (loc_id,))
        if not row:
            return None
        d = dict(row)
        d["reasoning_trace"] = json.loads(d.get("reasoning_trace_json") or "[]")
        d["oracle_outcomes"] = json.loads(d.get("oracle_outcomes_json") or "{}")
        d["releases_evaluated"] = json.loads(d.get("releases_evaluated_json") or "[]")
        d["releases_skipped"] = json.loads(d.get("releases_skipped_json") or "[]")
        d["build_failures"] = json.loads(d.get("build_failures_json") or "[]")
        return d

    def list_runs(
        self,
        project_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM localization_runs WHERE 1=1"
        params: List[Any] = []
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        if outcome:
            query += " AND outcome = ?"
            params.append(outcome)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        rows = db.fetchall(query, tuple(params))
        results = []
        for r in rows:
            d = dict(r)
            d["reasoning_trace"] = json.loads(d.get("reasoning_trace_json") or "[]")
            d["oracle_outcomes"] = json.loads(d.get("oracle_outcomes_json") or "{}")
            d["releases_evaluated"] = json.loads(d.get("releases_evaluated_json") or "[]")
            d["releases_skipped"] = json.loads(d.get("releases_skipped_json") or "[]")
            d["build_failures"] = json.loads(d.get("build_failures_json") or "[]")
            results.append(d)
        return results

    def get_observations(self, loc_id: str) -> List[Dict[str, Any]]:
        rows = db.fetchall(
            "SELECT * FROM release_observations WHERE localization_run_id = ? ORDER BY release_id ASC;",
            (loc_id,),
        )
        return [dict(r) for r in rows]


class BenchmarkStore:
    """Persistence repository for benchmark datasets, generated cases, and method run evaluations."""

    def __init__(self) -> None:
        apply_migration_phase7()

    def save_dataset(self, manifest: BenchmarkManifest, cases: List[BenchmarkCase]) -> str:
        ds_id = f"bds-{uuid.uuid4().hex[:12]}"
        now = _utcnow()

        db.execute(
            """
            INSERT INTO benchmark_datasets (
                id, name, version, master_seed, n_instances, total_cases,
                category_counts_json, manifest_hash, manifest_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ds_id,
                manifest.dataset_name,
                manifest.dataset_version,
                manifest.master_seed,
                manifest.n_instances,
                manifest.total_cases,
                json.dumps(manifest.category_counts),
                manifest.manifest_hash,
                json.dumps(manifest.model_dump()),
                now,
            ),
        )

        for c in cases:
            case_row_id = f"bcase-{uuid.uuid4().hex[:12]}"
            db.execute(
                """
                INSERT INTO benchmark_cases (
                    id, dataset_id, case_uid, category, instance_seed,
                    target_id, expected_regression, expected_triage,
                    case_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_row_id,
                    ds_id,
                    c.case_id,
                    c.category,
                    c.instance_seed,
                    c.target_id,
                    1 if c.expected_regression_status else 0,
                    c.expected_triage_label,
                    json.dumps(c.model_dump()),
                    now,
                ),
            )

        db.commit()
        return ds_id

    def get_dataset(self, ds_id: str) -> Optional[Dict[str, Any]]:
        row = db.fetchone("SELECT * FROM benchmark_datasets WHERE id = ?;", (ds_id,))
        if not row:
            return None
        d = dict(row)
        d["category_counts"] = json.loads(d.get("category_counts_json") or "{}")
        d["manifest"] = json.loads(d.get("manifest_json") or "{}")
        return d

    def list_datasets(self, limit: int = 20) -> List[Dict[str, Any]]:
        rows = db.fetchall("SELECT * FROM benchmark_datasets ORDER BY created_at DESC LIMIT ?;", (limit,))
        results = []
        for r in rows:
            d = dict(r)
            d["category_counts"] = json.loads(d.get("category_counts_json") or "{}")
            results.append(d)
        return results

    def list_cases(
        self,
        dataset_id: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM benchmark_cases WHERE 1=1"
        params: List[Any] = []
        if dataset_id:
            query += " AND dataset_id = ?"
            params.append(dataset_id)
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY case_uid ASC LIMIT ?"
        params.append(limit)

        rows = db.fetchall(query, tuple(params))
        results = []
        for r in rows:
            d = dict(r)
            d["case_spec"] = json.loads(d.get("case_json") or "{}")
            results.append(d)
        return results

    def save_run(
        self,
        dataset_id: str,
        method_id: str,
        results: List[MethodResult],
        summary: Optional[Dict[str, Any]] = None,
    ) -> str:
        run_id = f"brun-{uuid.uuid4().hex[:12]}"
        now = _utcnow()
        summary = summary or {}

        total_probes = sum(r.probe_count for r in results)
        total_duration = sum(r.duration_ms for r in results)

        summary_data = {
            "total_cases": len(results),
            "total_probes": total_probes,
            "total_duration_ms": total_duration,
            "results": [r.model_dump() for r in results],
            **summary,
        }

        db.execute(
            """
            INSERT INTO benchmark_runs (
                id, dataset_id, method_id, cases_evaluated,
                probe_count, duration_ms, summary_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                dataset_id,
                method_id,
                len(results),
                total_probes,
                total_duration,
                json.dumps(summary_data),
                now,
            ),
        )
        db.commit()
        return run_id

    def list_runs(
        self,
        dataset_id: Optional[str] = None,
        method_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM benchmark_runs WHERE 1=1"
        params: List[Any] = []
        if dataset_id:
            query += " AND dataset_id = ?"
            params.append(dataset_id)
        if method_id:
            query += " AND method_id = ?"
            params.append(method_id)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        rows = db.fetchall(query, tuple(params))
        results = []
        for r in rows:
            d = dict(r)
            d["summary"] = json.loads(d.get("summary_json") or "{}")
            results.append(d)
        return results

