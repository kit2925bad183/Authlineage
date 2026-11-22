"""Database persistence layer and migrations for Policy Evolution Triage (Phase 6 §6).

Manages storage of:
  - Triage runs with deterministic fingerprints and rule traces
  - Typed evidence records with provenance
  - Migration and rollback routines
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from authlineage.storage.db import db
from authlineage.triage.models import EvidenceItem, TriageResult

TRIAGE_SCHEMA_SQL = """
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

CREATE INDEX IF NOT EXISTS idx_triage_runs_project ON triage_runs(project_id);
CREATE INDEX IF NOT EXISTS idx_triage_runs_finding ON triage_runs(finding_id);
CREATE INDEX IF NOT EXISTS idx_triage_runs_fingerprint ON triage_runs(input_fingerprint);
CREATE INDEX IF NOT EXISTS idx_triage_evidence_run ON triage_evidence(triage_run_id);
CREATE INDEX IF NOT EXISTS idx_triage_evidence_hash ON triage_evidence(content_hash);
"""

ROLLBACK_TRIAGE_SCHEMA_SQL = """
DROP TABLE IF EXISTS triage_evidence;
DROP TABLE IF EXISTS triage_runs;
"""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def apply_migration_phase6() -> None:
    """Applies the Phase 6 triage schema migration."""
    conn = db.get_connection()
    with conn:
        conn.executescript(TRIAGE_SCHEMA_SQL)


def rollback_migration_phase6() -> None:
    """Rolls back the Phase 6 triage schema migration (for migration tests)."""
    conn = db.get_connection()
    with conn:
        conn.executescript(ROLLBACK_TRIAGE_SCHEMA_SQL)


class TriageStore:
    """Repository for storing and querying triage runs and evidence."""

    def __init__(self) -> None:
        apply_migration_phase6()

    def save_triage_run(
        self,
        result: TriageResult,
        project_id: Optional[str] = None,
        release_id: Optional[str] = None,
        finding_id: Optional[str] = None,
        route: Optional[str] = None,
        operation: Optional[str] = None,
        evidence_items: Optional[List[EvidenceItem]] = None,
    ) -> str:
        """Persists a triage run and associated evidence items."""
        triage_id = f"trg-{uuid.uuid4().hex[:12]}"
        now = _utcnow()

        db.execute(
            """
            INSERT INTO triage_runs (
                id, project_id, release_id, finding_id, route, operation,
                outcome, rule_id, mode, human_explanation, machine_explanation_json,
                supporting_evidence_ids_json, contradicting_evidence_ids_json,
                missing_evidence_json, mapping_status, relaxation_status,
                input_fingerprint, result_fingerprint, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                triage_id,
                project_id,
                release_id,
                finding_id,
                route,
                operation,
                result.outcome,
                result.rule_id,
                result.triage_mode,
                result.human_explanation,
                json.dumps(result.machine_explanation),
                json.dumps(result.supporting_evidence_ids),
                json.dumps(result.contradicting_evidence_ids),
                json.dumps(result.missing_evidence),
                result.mapping_status,
                1 if result.relaxation_status else 0,
                result.input_fingerprint,
                result.result_fingerprint,
                now,
            ),
        )

        # Persist associated evidence records
        if evidence_items:
            for item in evidence_items:
                ev_row_id = f"tev-{uuid.uuid4().hex[:12]}"
                db.execute(
                    """
                    INSERT INTO triage_evidence (
                        id, triage_run_id, evidence_id, evidence_type,
                        polarity, strength, source_file, source_commit,
                        line_range, description, verified, content_hash,
                        provenance_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ev_row_id,
                        triage_id,
                        item.evidence_id,
                        item.evidence_type,
                        item.polarity,
                        item.strength,
                        item.source_file,
                        item.source_commit,
                        item.line_range,
                        item.description,
                        1 if item.verified else 0,
                        item.content_hash or item.compute_content_hash(),
                        json.dumps(item.provenance),
                        now,
                    ),
                )

        db.commit()
        return triage_id

    def get_triage_run(self, triage_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a triage run with parsed JSON structures."""
        row = db.fetchone("SELECT * FROM triage_runs WHERE id = ?;", (triage_id,))
        if not row:
            return None

        d = dict(row)
        d["machine_explanation"] = json.loads(d.get("machine_explanation_json") or "{}")
        d["supporting_evidence_ids"] = json.loads(d.get("supporting_evidence_ids_json") or "[]")
        d["contradicting_evidence_ids"] = json.loads(d.get("contradicting_evidence_ids_json") or "[]")
        d["missing_evidence"] = json.loads(d.get("missing_evidence_json") or "[]")
        return d

    def list_triage_runs(
        self,
        project_id: Optional[str] = None,
        release_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Lists historical triage runs with filtering."""
        query = "SELECT * FROM triage_runs WHERE 1=1"
        params: List[Any] = []

        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        if release_id:
            query += " AND release_id = ?"
            params.append(release_id)
        if outcome:
            query += " AND outcome = ?"
            params.append(outcome)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = db.fetchall(query, tuple(params))
        results: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["machine_explanation"] = json.loads(d.get("machine_explanation_json") or "{}")
            d["supporting_evidence_ids"] = json.loads(d.get("supporting_evidence_ids_json") or "[]")
            d["contradicting_evidence_ids"] = json.loads(d.get("contradicting_evidence_ids_json") or "[]")
            d["missing_evidence"] = json.loads(d.get("missing_evidence_json") or "[]")
            results.append(d)
        return results

    def get_triage_evidence(self, triage_run_id: str) -> List[Dict[str, Any]]:
        """Retrieves all evidence records associated with a triage run."""
        rows = db.fetchall("SELECT * FROM triage_evidence WHERE triage_run_id = ?;", (triage_run_id,))
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["provenance"] = json.loads(d.get("provenance_json") or "{}")
            out.append(d)
        return out


triage_store = TriageStore()
