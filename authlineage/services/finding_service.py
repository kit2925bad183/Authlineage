"""Actionable Finding Management & Prioritization Service for AuthLineage.

Provides evidence-backed severity and risk scoring, workflow status transitions,
investigation comment threads, and immutable audit logs for security findings.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional, Tuple

from authlineage.storage.db import db, _utcnow

VALID_WORKFLOW_STATUSES = {
    "OPEN",
    "TRIAGED",
    "IN_PROGRESS",
    "RESOLVED",
    "FALSE_POSITIVE",
}

SEVERITY_WEIGHTS = {
    "CRITICAL": 40.0,
    "HIGH": 30.0,
    "MEDIUM": 20.0,
    "LOW": 10.0,
    "INFO": 5.0,
}

TRIAGE_WEIGHTS = {
    "REGRESSION": 30.0,
    "UNCERTAIN": 15.0,
    "INTENDED": 0.0,
    "NO_RELAXATION": 0.0,
}

EFFECT_WEIGHTS = {
    "STATE_MUTATION": 20.0,
    "SENSITIVE_READ": 15.0,
    "METADATA_READ": 10.0,
    "PURE_ALLOW": 5.0,
    "NO_EFFECT": 0.0,
}


class FindingService:
    """Manages finding prioritization scoring, triage workflows, comments, and audit trails."""

    @staticmethod
    def calculate_priority_score(
        severity: str,
        triage_outcome: str,
        effect_category: str,
        confidence: float = 1.0,
    ) -> Tuple[float, Dict[str, Any]]:
        """Calculate a composite risk prioritization score between 0.0 and 100.0 with full audit breakdown."""
        sev_score = SEVERITY_WEIGHTS.get(severity.upper(), 15.0)
        triage_score = TRIAGE_WEIGHTS.get(triage_outcome.upper(), 10.0)
        eff_score = EFFECT_WEIGHTS.get(effect_category.upper(), 10.0)
        conf_score = max(0.0, min(1.0, float(confidence))) * 10.0

        total = round(sev_score + triage_score + eff_score + conf_score, 1)
        clamped = max(0.0, min(100.0, total))

        breakdown = {
            "severity_weight": sev_score,
            "triage_outcome_weight": triage_score,
            "effect_impact_weight": eff_score,
            "witness_confidence_weight": round(conf_score, 1),
            "total_score": clamped,
            "tier": "CRITICAL" if clamped >= 80 else ("HIGH" if clamped >= 60 else ("MEDIUM" if clamped >= 35 else "LOW")),
        }
        return clamped, breakdown

    def update_finding(
        self,
        finding_id: str,
        actor: str,
        workflow_status: Optional[str] = None,
        notes: Optional[str] = None,
        priority_override: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Update workflow status, notes, or priority score for a finding, logging audit change."""
        current = db.fetchone("SELECT * FROM findings WHERE id = ?;", (finding_id,))
        if not current:
            raise ValueError(f"Finding with ID '{finding_id}' not found.")

        updates = []
        params = []
        audit_actions = []

        if workflow_status is not None:
            norm_status = workflow_status.upper()
            if norm_status not in VALID_WORKFLOW_STATUSES:
                raise ValueError(f"Invalid workflow status '{workflow_status}'. Must be one of: {sorted(VALID_WORKFLOW_STATUSES)}")
            old_status = current.get("workflow_status") or "OPEN"
            if old_status != norm_status:
                updates.append("workflow_status = ?")
                params.append(norm_status)
                audit_actions.append(("STATUS_CHANGED", old_status, norm_status))

        if notes is not None:
            updates.append("notes = ?")
            params.append(notes)
            audit_actions.append(("NOTES_UPDATED", current.get("notes") or "", notes))

        if priority_override is not None:
            clamped = max(0.0, min(100.0, float(priority_override)))
            updates.append("priority_score = ?")
            params.append(clamped)
            audit_actions.append(("PRIORITY_OVERRIDDEN", str(current.get("priority_score") or 0.0), str(clamped)))

        if updates:
            params.append(finding_id)
            query = f"UPDATE findings SET {', '.join(updates)} WHERE id = ?;"
            db.execute(query, tuple(params))

            now = _utcnow()
            for action, prev, new in audit_actions:
                audit_id = f"fa-{uuid.uuid4().hex[:10]}"
                db.execute(
                    """INSERT INTO finding_audit_logs (id, finding_id, actor, action, previous_state, new_state, details_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, '{}', ?)""",
                    (audit_id, finding_id, actor, action, prev, new, now),
                )
            db.commit()

        updated = db.fetchone("SELECT * FROM findings WHERE id = ?;", (finding_id,))
        res = dict(updated)
        res["evidence"] = json.loads(res.get("evidence_json") or "{}")
        return res

    def add_comment(self, finding_id: str, author: str, comment_text: str) -> Dict[str, Any]:
        """Add an investigation comment to a finding."""
        if not comment_text or not comment_text.strip():
            raise ValueError("Comment text cannot be empty.")

        finding = db.fetchone("SELECT id FROM findings WHERE id = ?;", (finding_id,))
        if not finding:
            raise ValueError(f"Finding with ID '{finding_id}' not found.")

        comment_id = f"fc-{uuid.uuid4().hex[:10]}"
        now = _utcnow()
        db.execute(
            """INSERT INTO finding_comments (id, finding_id, author, comment_text, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (comment_id, finding_id, author or "Security Engineer", comment_text.strip(), now),
        )

        # Log audit entry
        audit_id = f"fa-{uuid.uuid4().hex[:10]}"
        db.execute(
            """INSERT INTO finding_audit_logs (id, finding_id, actor, action, previous_state, new_state, details_json, created_at)
               VALUES (?, ?, ?, 'COMMENT_ADDED', '', ?, '{}', ?)""",
            (audit_id, finding_id, author or "Security Engineer", comment_id, now),
        )
        db.commit()

        return {
            "id": comment_id,
            "finding_id": finding_id,
            "author": author or "Security Engineer",
            "comment_text": comment_text.strip(),
            "created_at": now,
        }

    def list_comments(self, finding_id: str) -> List[Dict[str, Any]]:
        """List all investigation comments for a finding."""
        rows = db.fetchall(
            "SELECT * FROM finding_comments WHERE finding_id = ? ORDER BY created_at ASC;",
            (finding_id,),
        )
        return [dict(r) for r in rows]

    def list_audit_trail(self, finding_id: str) -> List[Dict[str, Any]]:
        """List complete audit history for a finding."""
        rows = db.fetchall(
            "SELECT * FROM finding_audit_logs WHERE finding_id = ? ORDER BY created_at DESC;",
            (finding_id,),
        )
        return [dict(r) for r in rows]


# Singleton finding service
finding_service = FindingService()

