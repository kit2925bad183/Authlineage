"""SQLite persistence layer for AuthLineage.

Stores projects, releases, routes, analyses, security findings, benchmarks, and audit logs.
Uses local SQLite file (authlineage.db) with thread-safe connections and JSON serialization.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_FILE = Path(__file__).resolve().parent.parent.parent / "authlineage.db"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    description TEXT,
    framework TEXT NOT NULL,
    repo_url TEXT,
    settings_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS releases (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    version TEXT NOT NULL,
    tag TEXT NOT NULL,
    commit_hash TEXT,
    role TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ready',
    config_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS routes (
    id TEXT PRIMARY KEY,
    release_id TEXT NOT NULL,
    method TEXT NOT NULL,
    path_template TEXT NOT NULL,
    handler TEXT,
    param_roles_json TEXT DEFAULT '{}',
    source TEXT DEFAULT 'introspection',
    confidence REAL DEFAULT 1.0,
    raw_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY(release_id) REFERENCES releases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analyses (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    config_json TEXT DEFAULT '{}',
    witness_json TEXT DEFAULT '{}',
    results_json TEXT DEFAULT '{}',
    summary_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    completed_at TEXT,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS findings (
    id TEXT PRIMARY KEY,
    analysis_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    release_id TEXT,
    finding_uid TEXT NOT NULL,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    category TEXT NOT NULL,
    original_route TEXT NOT NULL,
    regressed_route TEXT,
    effect_category TEXT NOT NULL,
    triage_outcome TEXT NOT NULL,
    evidence_json TEXT DEFAULT '{}',
    witness_json TEXT DEFAULT '{}',
    sre_json TEXT DEFAULT '{}',
    reproduction_steps TEXT,
    remediation TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(analysis_id) REFERENCES analyses(id) ON DELETE CASCADE,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS benchmarks (
    id TEXT PRIMARY KEY,
    run_uid TEXT NOT NULL,
    config_json TEXT DEFAULT '{}',
    status TEXT NOT NULL,
    n_instances INTEGER NOT NULL,
    n_cases INTEGER NOT NULL,
    seed INTEGER NOT NULL,
    summary_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    operator TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    details_json TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS triage_runs (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    release_id TEXT,
    finding_id TEXT,
    route TEXT,
    operation TEXT,
    outcome TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'default',
    human_explanation TEXT NOT NULL,
    machine_explanation_json TEXT DEFAULT '{}',
    supporting_evidence_ids_json TEXT DEFAULT '[]',
    contradicting_evidence_ids_json TEXT DEFAULT '[]',
    missing_evidence_json TEXT DEFAULT '[]',
    mapping_status TEXT NOT NULL,
    relaxation_status INTEGER NOT NULL,
    input_fingerprint TEXT NOT NULL,
    result_fingerprint TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS triage_evidence (
    id TEXT PRIMARY KEY,
    triage_run_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    evidence_type TEXT NOT NULL,
    polarity TEXT NOT NULL,
    strength TEXT NOT NULL,
    source_file TEXT,
    source_commit TEXT,
    line_range TEXT,
    description TEXT,
    verified INTEGER NOT NULL DEFAULT 1,
    content_hash TEXT NOT NULL,
    provenance_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY(triage_run_id) REFERENCES triage_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_releases_project ON releases(project_id);
CREATE INDEX IF NOT EXISTS idx_routes_release ON routes(release_id);
CREATE INDEX IF NOT EXISTS idx_analyses_project ON analyses(project_id);
CREATE INDEX IF NOT EXISTS idx_findings_analysis ON findings(analysis_id);
CREATE INDEX IF NOT EXISTS idx_findings_project ON findings(project_id);
CREATE INDEX IF NOT EXISTS idx_triage_runs_project ON triage_runs(project_id);
CREATE INDEX IF NOT EXISTS idx_triage_runs_finding ON triage_runs(finding_id);
CREATE INDEX IF NOT EXISTS idx_triage_runs_fingerprint ON triage_runs(input_fingerprint);
CREATE INDEX IF NOT EXISTS idx_triage_evidence_run ON triage_evidence(triage_run_id);
CREATE INDEX IF NOT EXISTS idx_triage_evidence_hash ON triage_evidence(content_hash);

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


class Database:
    """Thread-local SQLite connection manager."""

    def __init__(self, db_path: Optional[str | Path] = None):
        self.db_path = Path(db_path) if db_path else DB_FILE
        self._local = threading.local()
        self.init_schema()

    def get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            self._local.conn = conn
        return self._local.conn

    def init_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = self.get_connection()
        with conn:
            conn.executescript(SCHEMA_SQL)

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        conn = self.get_connection()
        return conn.execute(query, params)

    def commit(self) -> None:
        conn = self.get_connection()
        conn.commit()

    def fetchone(self, query: str, params: tuple = ()) -> Optional[dict]:
        cur = self.execute(query, params)
        row = cur.fetchone()
        return dict(row) if row else None

    def fetchall(self, query: str, params: tuple = ()) -> List[dict]:
        cur = self.execute(query, params)
        return [dict(r) for r in cur.fetchall()]


# Global singleton instance
db = Database()

