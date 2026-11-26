"""SQLite persistence layer for AuthLineage.

Stores projects, releases, routes, analyses, security findings, benchmarks, and audit logs.
Uses local SQLite file (authlineage.db) with thread-safe connections and JSON serialization.
"""
from __future__ import annotations

import json
import os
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

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workspace_members (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'ENGINEER',
    created_at TEXT NOT NULL,
    FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS api_keys (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    prefix TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'ENGINEER',
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    expires_at TEXT,
    FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL DEFAULT 'default-workspace',
    job_type TEXT NOT NULL,
    status TEXT NOT NULL,
    progress REAL NOT NULL DEFAULT 0.0,
    message TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL DEFAULT '{}',
    result_json TEXT NOT NULL DEFAULT '{}',
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL DEFAULT 'default-workspace',
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    level TEXT NOT NULL DEFAULT 'info',
    link TEXT,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS finding_comments (
    id TEXT PRIMARY KEY,
    finding_id TEXT NOT NULL,
    author TEXT NOT NULL,
    comment_text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(finding_id) REFERENCES findings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS finding_audit_logs (
    id TEXT PRIMARY KEY,
    finding_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    previous_state TEXT,
    new_state TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY(finding_id) REFERENCES findings(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_workspace_members_ws ON workspace_members(workspace_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_ws ON api_keys(workspace_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX IF NOT EXISTS idx_jobs_workspace ON jobs(workspace_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_notifications_ws ON notifications(workspace_id);
CREATE INDEX IF NOT EXISTS idx_finding_comments_finding ON finding_comments(finding_id);
CREATE INDEX IF NOT EXISTS idx_finding_audit_finding ON finding_audit_logs(finding_id);

CREATE TABLE IF NOT EXISTS principals (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    principal_type TEXT NOT NULL,
    identity_json TEXT DEFAULT '{}',
    credentials_secret_json TEXT DEFAULT '{}',
    permissions_json TEXT DEFAULT '[]',
    tenant_id TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    method TEXT NOT NULL,
    route TEXT NOT NULL,
    principal_id TEXT,
    resource_id TEXT,
    tenant_id TEXT,
    operation_type TEXT NOT NULL,
    expected_legitimate_status INTEGER DEFAULT 200,
    expected_unauthorized_status INTEGER DEFAULT 403,
    config_json TEXT DEFAULT '{}',
    is_active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS monitors (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    trigger_type TEXT NOT NULL,
    schedule_cron TEXT,
    enabled INTEGER DEFAULT 1,
    comparison_strategy TEXT DEFAULT 'parent_release',
    baseline_release_id TEXT,
    retry_count INTEGER DEFAULT 2,
    timeout_seconds INTEGER DEFAULT 60,
    webhook_secret_hash TEXT,
    last_run_at TEXT,
    last_status TEXT,
    config_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS timeline_events (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    release_id TEXT,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'INFO',
    title TEXT NOT NULL,
    description TEXT,
    actor TEXT NOT NULL DEFAULT 'system',
    metadata_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_principals_project ON principals(project_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_project ON scenarios(project_id);
CREATE INDEX IF NOT EXISTS idx_monitors_project ON monitors(project_id);
CREATE INDEX IF NOT EXISTS idx_timeline_project ON timeline_events(project_id);
CREATE INDEX IF NOT EXISTS idx_timeline_release ON timeline_events(release_id);
CREATE INDEX IF NOT EXISTS idx_timeline_type ON timeline_events(event_type);
CREATE INDEX IF NOT EXISTS idx_timeline_created ON timeline_events(created_at);

CREATE TABLE IF NOT EXISTS investigation_notes (
    id TEXT PRIMARY KEY,
    finding_id TEXT NOT NULL,
    workspace_id TEXT NOT NULL DEFAULT 'default-workspace',
    author TEXT NOT NULL,
    note_text TEXT NOT NULL,
    status_override TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(finding_id) REFERENCES findings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS evidence_reviews (
    id TEXT PRIMARY KEY,
    finding_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    reviewed_by TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'VERIFIED',
    review_notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(finding_id) REFERENCES findings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS finding_links (
    id TEXT PRIMARY KEY,
    source_finding_id TEXT NOT NULL,
    target_finding_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL DEFAULT 'RELATED',
    created_by TEXT NOT NULL DEFAULT 'system',
    created_at TEXT NOT NULL,
    FOREIGN KEY(source_finding_id) REFERENCES findings(id) ON DELETE CASCADE,
    FOREIGN KEY(target_finding_id) REFERENCES findings(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_investigation_notes_finding ON investigation_notes(finding_id);
CREATE INDEX IF NOT EXISTS idx_investigation_notes_ws ON investigation_notes(workspace_id);
CREATE INDEX IF NOT EXISTS idx_evidence_reviews_finding ON evidence_reviews(finding_id);
CREATE INDEX IF NOT EXISTS idx_finding_links_source ON finding_links(source_finding_id);
CREATE INDEX IF NOT EXISTS idx_finding_links_target ON finding_links(target_finding_id);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    is_superuser INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    csrf_token TEXT NOT NULL,
    workspace_id TEXT NOT NULL DEFAULT 'default-workspace',
    ip_address TEXT,
    user_agent TEXT,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_active_at TEXT NOT NULL,
    revoked_at TEXT,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_user_sessions_token ON user_sessions(token_hash);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_ws ON user_sessions(workspace_id);
"""


class Database:
    """Thread-local SQLite connection manager."""

    def __init__(self, db_path: Optional[str | Path] = None):
        if db_path:
            self.db_path = Path(db_path)
        elif os.getenv("AUTHLINEAGE_DB_PATH"):
            self.db_path = Path(os.environ["AUTHLINEAGE_DB_PATH"])
        else:
            self.db_path = DB_FILE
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
            self._apply_migrations(conn)

    def _apply_migrations(self, conn: sqlite3.Connection) -> None:
        """Apply incremental non-destructive migrations."""
        # 1. Ensure projects.workspace_id exists
        try:
            conn.execute("ALTER TABLE projects ADD COLUMN workspace_id TEXT DEFAULT 'default-workspace';")
        except sqlite3.OperationalError:
            pass

        # 2. Ensure findings columns exist: workflow_status, priority_score, notes
        try:
            conn.execute("ALTER TABLE findings ADD COLUMN workflow_status TEXT DEFAULT 'OPEN';")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE findings ADD COLUMN priority_score REAL DEFAULT 0.0;")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE findings ADD COLUMN notes TEXT DEFAULT '';")
        except sqlite3.OperationalError:
            pass

        # 3. Phase 13: Project environment and auth configs
        try:
            conn.execute("ALTER TABLE projects ADD COLUMN environment_type TEXT DEFAULT 'local_dev';")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE projects ADD COLUMN target_url TEXT;")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE projects ADD COLUMN auth_config_json TEXT DEFAULT '{}';")
        except sqlite3.OperationalError:
            pass

        # 4. Phase 13: Release parent and provenance
        try:
            conn.execute("ALTER TABLE releases ADD COLUMN parent_release_id TEXT;")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE releases ADD COLUMN provenance_json TEXT DEFAULT '{}';")
        except sqlite3.OperationalError:
            pass

        # 5. Ensure default workspace exists
        now = _utcnow()
        conn.execute(
            """INSERT OR IGNORE INTO workspaces (id, name, slug, created_at, updated_at)
               VALUES ('default-workspace', 'Primary Workspace', 'primary-workspace', ?, ?)""",
            (now, now),
        )

        # 6. Phase 16: Job resilience columns
        for col_def in [
            ("retry_count", "INTEGER NOT NULL DEFAULT 0"),
            ("max_retries", "INTEGER NOT NULL DEFAULT 3"),
            ("timeout_seconds", "INTEGER NOT NULL DEFAULT 300"),
            ("heartbeat_at", "TEXT"),
        ]:
            try:
                conn.execute(f"ALTER TABLE jobs ADD COLUMN {col_def[0]} {col_def[1]};")
            except sqlite3.OperationalError:
                pass

        # 7. Phase 16: Audit log enterprise metadata columns
        for col_def in [
            ("workspace_id", "TEXT DEFAULT 'default-workspace'"),
            ("outcome", "TEXT DEFAULT 'SUCCESS'"),
            ("ip_address", "TEXT"),
            ("user_id", "TEXT"),
        ]:
            try:
                conn.execute(f"ALTER TABLE audit_logs ADD COLUMN {col_def[0]} {col_def[1]};")
            except sqlite3.OperationalError:
                pass

        # 8. Record migration entries
        conn.execute(
            """INSERT OR IGNORE INTO schema_migrations (version, name, applied_at)
               VALUES (1, 'initial_schema', ?), (2, 'phase7_benchmarks_and_localization', ?), (3, 'phase12_production_readiness', ?), (4, 'phase13_workflows_and_continuous_monitoring', ?), (5, 'phase15_advanced_security_intelligence_and_investigation', ?), (6, 'phase16_enterprise_production', ?)""",
            (now, now, now, now, now, now),
        )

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

