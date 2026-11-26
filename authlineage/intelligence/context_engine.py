"""Investigation Context Engine for AuthLineage.

Builds structured, workspace-isolated context for security investigations.
Aggregates route history, evidence records, cross-release patterns, and notes,
while strictly scrubbing sensitive credentials, tokens, passwords, and secrets.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Set

from authlineage.storage.db import Database, db

# Regex patterns for credential and secret scrubbing
SCRUB_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9_\-\.]{8,}", re.IGNORECASE), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(Basic\s+)[A-Za-z0-9+/=]{8,}", re.IGNORECASE), r"\1[REDACTED_CREDENTIALS]"),
    (re.compile(r'("?(?:password|token|secret|api_key|access_key|private_key|auth_token)"?\s*[:=]\s*)"[^"]+"', re.IGNORECASE), r'\1"[REDACTED]"'),
    (re.compile(r'("?(?:password|token|secret|api_key|access_key|private_key|auth_token)"?\s*[:=]\s*)[^\s,;}{]+', re.IGNORECASE), r'\1[REDACTED]'),
    (re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[^-]+-----END [A-Z ]+ PRIVATE KEY-----", re.DOTALL), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"(session(?:id)?|connect\.sid|csrf_token)=[^;&\s]+", re.IGNORECASE), r"\1=[REDACTED_COOKIE]"),
]


def scrub_secrets(text: Any) -> Any:
    """Recursively scrub secrets from strings, dictionaries, and lists."""
    if isinstance(text, str):
        cleaned = text
        for pattern, repl in SCRUB_PATTERNS:
            cleaned = pattern.sub(repl, cleaned)
        return cleaned
    elif isinstance(text, dict):
        cleaned_dict = {}
        for k, v in text.items():
            k_lower = str(k).lower()
            if any(s in k_lower for s in ("password", "secret", "token", "api_key", "authorization", "cookie")):
                cleaned_dict[k] = "[REDACTED]"
            else:
                cleaned_dict[k] = scrub_secrets(v)
        return cleaned_dict
    elif isinstance(text, list):
        return [scrub_secrets(item) for item in text]
    return text


class InvestigationContextEngine:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def build_finding_context(
        self,
        finding_id: str,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Assemble complete structured context for a finding with workspace isolation."""
        if project_id:
            finding = self.db.fetchone(
                "SELECT * FROM findings WHERE id = ? AND project_id = ?",
                (finding_id, project_id),
            )
        else:
            finding = self.db.fetchone("SELECT * FROM findings WHERE id = ?", (finding_id,))

        if not finding:
            return {"error": "Finding not found or access denied."}

        p_id = finding.get("project_id")

        # 1. Route information
        route = None
        if finding.get("route_id"):
            route = self.db.fetchone("SELECT * FROM routes WHERE id = ?", (finding["route_id"],))

        # 2. Releases (baseline & candidate)
        baseline_rel = None
        candidate_rel = None
        rel_id = finding.get("release_id") or finding.get("candidate_release_id")
        if rel_id:
            candidate_rel = self.db.fetchone("SELECT * FROM releases WHERE id = ?", (rel_id,))
        if finding.get("baseline_release_id"):
            baseline_rel = self.db.fetchone("SELECT * FROM releases WHERE id = ?", (finding["baseline_release_id"],))

        # 3. Evidence items
        scrubbed_evidence = []
        try:
            evidence_rows = self.db.fetchall(
                "SELECT * FROM evidence WHERE finding_id = ? ORDER BY created_at ASC",
                (finding_id,),
            )
            for ev in evidence_rows:
                details = ev.get("details") or {}
                if isinstance(details, str):
                    try:
                        details = json.loads(details)
                    except Exception:
                        details = {"raw": details}
                scrubbed_evidence.append({
                    "id": ev["id"],
                    "type": ev.get("type"),
                    "principal_id": ev.get("principal_id"),
                    "details": scrub_secrets(details),
                    "created_at": ev.get("created_at"),
                })
        except Exception:
            evidence_rows = []

        # If no separate evidence table rows, check finding's evidence_json
        if not scrubbed_evidence and finding.get("evidence_json"):
            raw_ev = finding["evidence_json"]
            if isinstance(raw_ev, str):
                try:
                    raw_ev = json.loads(raw_ev)
                except Exception:
                    raw_ev = {}
            if raw_ev:
                scrubbed_evidence.append({
                    "id": f"ev-{finding['id'][:8]}",
                    "type": "triage_evidence",
                    "principal_id": raw_ev.get("principal_id") or raw_ev.get("principal"),
                    "details": scrub_secrets(raw_ev),
                    "created_at": finding.get("created_at"),
                })

        # 4. Related findings (same path template or same project)
        related_findings = []
        route_str = finding.get("original_route") or finding.get("path_template")
        if route_str:
            try:
                related = self.db.fetchall(
                    """SELECT id, triage_outcome, severity, category, original_route, created_at 
                       FROM findings 
                       WHERE project_id = ? AND (original_route = ? OR regressed_route = ?) AND id != ? 
                       ORDER BY created_at DESC LIMIT 5""",
                    (p_id, route_str, route_str, finding_id),
                )
                related_findings = [dict(r) for r in related]
            except Exception:
                pass

        # 5. Finding links
        links = []
        try:
            links = self.db.fetchall(
                """SELECT * FROM finding_links 
                   WHERE source_finding_id = ? OR target_finding_id = ?""",
                (finding_id, finding_id),
            )
        except Exception:
            pass

        # 6. Investigation notes
        notes = []
        try:
            notes = self.db.fetchall(
                """SELECT * FROM investigation_notes 
                   WHERE finding_id = ? 
                   ORDER BY created_at ASC""",
                (finding_id,),
            )
        except Exception:
            pass

        triage = finding.get("triage_outcome") or finding.get("triage_status") or "FINDING"
        route_target = finding.get("original_route") or finding.get("path_template") or ""
        method = finding.get("method") or (route_target.split(" ")[0] if " " in route_target else "GET")
        path_tmpl = finding.get("path_template") or (route_target.split(" ")[1] if " " in route_target else route_target)

        if not route and path_tmpl:
            try:
                route = self.db.fetchone("SELECT * FROM routes WHERE path_template = ? LIMIT 1", (path_tmpl,))
            except Exception:
                route = None

        context_data = {
            "finding": {
                "id": finding["id"],
                "project_id": p_id,
                "analysis_id": finding.get("analysis_id"),
                "triage_outcome": triage,
                "triage_status": triage,
                "severity": finding.get("severity"),
                "category": finding.get("category"),
                "method": method,
                "path_template": path_tmpl,
                "description": scrub_secrets(finding.get("title") or finding.get("remediation") or finding.get("description")),
                "baseline_status": finding.get("baseline_status") or raw_ev.get("baseline_status"),
                "candidate_status": finding.get("candidate_status") or raw_ev.get("candidate_status"),
                "created_at": finding.get("created_at"),
            },
            "route_metadata": {
                "id": route.get("id") if route else None,
                "handler": route.get("handler") if route else finding.get("handler"),
                "file_path": route.get("file_path") if route else finding.get("file_path"),
                "line_number": route.get("line_number") if route else finding.get("line_number"),
                "guards": scrub_secrets(route.get("guards")) if route else None,
            },
            "releases": {
                "baseline": {
                    "id": baseline_rel.get("id") if baseline_rel else None,
                    "version": baseline_rel.get("version") if baseline_rel else None,
                    "commit_hash": baseline_rel.get("commit_hash") if baseline_rel else None,
                },
                "candidate": {
                    "id": candidate_rel.get("id") if candidate_rel else None,
                    "version": candidate_rel.get("version") if candidate_rel else None,
                    "commit_hash": candidate_rel.get("commit_hash") if candidate_rel else None,
                },
            },
            "evidence": scrubbed_evidence,
            "related_findings": related_findings,
            "links": [dict(l) for l in links],
            "notes": [dict(n) for n in notes],
        }

        return context_data

    def format_context_markdown(self, context: Dict[str, Any]) -> str:
        """Render context as clean markdown document for human review or assistant ingestion."""
        if "error" in context:
            return f"Error: {context['error']}"

        f = context["finding"]
        rt = context["route_metadata"]
        rels = context["releases"]
        evs = context["evidence"]

        lines = [
            f"# Investigation Context for Finding: `{f['id']}`",
            f"- **Verdict / Triage**: `{f.get('triage_outcome')}`",
            f"- **Severity**: `{f.get('severity')}` | **Category**: `{f.get('category')}`",
            f"- **Target Endpoint**: `{f.get('method')} {f.get('path_template')}`",
            f"- **Baseline vs Candidate Status**: `{f.get('baseline_status')}` -> `{f.get('candidate_status')}`",
            "",
            "## Releases",
            f"- **Baseline**: {rels['baseline'].get('version') or 'N/A'} (`{rels['baseline'].get('commit_hash') or 'N/A'}`)",
            f"- **Candidate**: {rels['candidate'].get('version') or 'N/A'} (`{rels['candidate'].get('commit_hash') or 'N/A'}`)",
            "",
            "## Route Implementation",
            f"- **File**: `{rt.get('file_path') or 'Unknown'}`",
            f"- **Handler**: `{rt.get('handler') or 'Unknown'}` (line {rt.get('line_number') or 'N/A'})",
            f"- **Guards**: `{rt.get('guards') or 'None detected'}`",
            "",
            f"## Supporting Evidence Items ({len(evs)} items)",
        ]

        for i, ev in enumerate(evs, 1):
            lines.append(f"### Evidence Item #{i} (`{ev['id']}`)")
            lines.append(f"- **Type**: `{ev.get('type')}`")
            lines.append(f"- **Principal**: `{ev.get('principal_id') or 'Unspecified'}`")
            lines.append(f"```json\n{json.dumps(ev.get('details', {}), indent=2)}\n```")

        if context.get("notes"):
            lines.append("## Human Investigation Notes")
            for n in context["notes"]:
                author = n.get("author") or n.get("author_email") or "Analyst"
                lines.append(f"- **{author}** ({n.get('created_at')}): {n.get('note_text')}")

        return "\n".join(lines)
