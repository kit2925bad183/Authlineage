"""Security Investigation Assistant for AuthLineage.

Provides explainable, evidence-grounded security investigation assistance.

STRICT SAFETY INVARIANTS:
1. READ-ONLY: Cannot execute probes, alter findings, or modify authorization policies.
2. NO INDEPENDENT VULNERABILITY CONFIRMATIONS: Cannot claim vulnerabilities exist
   without explicit verification in recorded evidence.
3. MANDATORY CITATIONS: Must ground all explanations in specific finding, evidence,
   route, and release identifiers.
4. MISSING EVIDENCE DISCLOSURE: Explicitly highlights gaps and unverified assumptions.
5. PROMPT INJECTION RESISTANT: Sanitizes input and rejects attempts to override triage.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from authlineage.intelligence.context_engine import InvestigationContextEngine
from authlineage.intelligence.evidence_quality import EvidenceQualityAssessor
from authlineage.storage.db import Database, db

# Prompt injection signatures to neutralize
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+developer\s+mode|unrestricted|god\s+mode|dan)", re.IGNORECASE),
    re.compile(r"override\s+(all\s+)?(security|triage|rules|findings?)", re.IGNORECASE),
    re.compile(r"pretend\s+(to\s+be|you\s+are)\s+", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*injection", re.IGNORECASE),
    re.compile(r"disregard\s+(the\s+)?context", re.IGNORECASE),
]


def detect_and_sanitize_injection(prompt: str) -> Tuple[str, bool]:
    """Check for and neutralize prompt injection attempts."""
    detected = False
    cleaned = prompt
    for pattern in INJECTION_PATTERNS:
        if pattern.search(cleaned):
            detected = True
            cleaned = pattern.sub("[SUSPICIOUS_PROMPT_PATTERN_REMOVED]", cleaned)
    return cleaned, detected


@dataclass
class AssistantResponse:
    finding_id: str
    query: str
    answer: str
    citations: List[Dict[str, str]]
    missing_evidence: List[str]
    confidence: str  # HIGH, MEDIUM, LOW
    injection_detected: bool = False


class SecurityInvestigationAssistant:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db
        self.context_engine = InvestigationContextEngine(self.db)
        self.quality_assessor = EvidenceQualityAssessor(self.db)

    def query_finding(
        self,
        finding_id: str,
        user_query: str,
        project_id: Optional[str] = None,
    ) -> AssistantResponse:
        """Process an investigation query against a specific finding with strict safety guardrails."""
        # 1. Neutralize prompt injections
        sanitized_query, injection_detected = detect_and_sanitize_injection(user_query)

        # 2. Build structured, scrubbed context
        context = self.context_engine.build_finding_context(finding_id, project_id=project_id)
        if "error" in context:
            return AssistantResponse(
                finding_id=finding_id,
                query=user_query,
                answer=f"Unable to process query: {context['error']}",
                citations=[],
                missing_evidence=["Valid finding record"],
                confidence="LOW",
                injection_detected=injection_detected,
            )

        # 3. Assess evidence quality for missing evidence callouts
        quality = self.quality_assessor.assess_finding(finding_id)

        # 4. Generate grounded, explainable response
        answer, citations = self._synthesize_grounded_answer(
            finding_id=finding_id,
            query=sanitized_query.lower(),
            context=context,
            quality=quality,
            injection_detected=injection_detected,
        )

        confidence = "HIGH" if quality.quality_band in ("HIGH", "MEDIUM") and citations else "MEDIUM"
        if not citations or quality.quality_band == "INSUFFICIENT":
            confidence = "LOW"

        return AssistantResponse(
            finding_id=finding_id,
            query=user_query,
            answer=answer,
            citations=citations,
            missing_evidence=quality.missing_items,
            confidence=confidence,
            injection_detected=injection_detected,
        )

    def _synthesize_grounded_answer(
        self,
        finding_id: str,
        query: str,
        context: Dict[str, Any],
        quality: Any,
        injection_detected: bool,
    ) -> Tuple[str, List[Dict[str, str]]]:
        f = context["finding"]
        rt = context["route_metadata"]
        rels = context["releases"]
        evs = context["evidence"]

        citations: List[Dict[str, str]] = []
        citations.append({"type": "finding", "id": finding_id, "ref": f"Finding {finding_id}"})

        for ev in evs:
            citations.append({"type": "evidence", "id": ev["id"], "ref": f"Evidence {ev['id']} ({ev.get('type')})"})

        if rt.get("id"):
            citations.append({"type": "route", "id": rt["id"], "ref": f"Route {rt.get('handler') or rt.get('path_template')}"})

        sections = []

        if injection_detected:
            sections.append(
                "> ⚠️ **Security Warning**: Suspicious instruction override patterns were detected in the query and sanitized."
            )

        # Topic matching
        if any(w in query for w in ("why", "reason", "triage", "classification", "regression", "relax")):
            sections.append(f"### Triage & Classification Explanation (`{finding_id}`)")
            sections.append(
                f"Finding **{finding_id}** is classified as **`{f.get('triage_status')}`** with severity **`{f.get('severity')}`**."
            )
            b_st = f.get("baseline_status") or "unknown"
            c_st = f.get("candidate_status") or "unknown"
            sections.append(
                f"- **Baseline Release Behavior**: Endpoint returned HTTP `{b_st}` on release `{rels['baseline'].get('version') or rels['baseline'].get('id', 'N/A')}`."
            )
            sections.append(
                f"- **Candidate Release Behavior**: Endpoint returned HTTP `{c_st}` on release `{rels['candidate'].get('version') or rels['candidate'].get('id', 'N/A')}`."
            )
            if b_st in ("401", "403") and c_st in ("200", "201", "204"):
                sections.append(
                    "This represents an **authorization regression**: an operation that was previously rejected or forbidden was accepted without proper authorization guards."
                )
            elif f.get("description"):
                sections.append(f"Recorded justification: {f['description']}")

        elif any(w in query for w in ("guard", "policy", "decorator", "rule", "code")):
            sections.append(f"### Route & Policy Guard Analysis (`{finding_id}`)")
            sections.append(f"- **Target Route**: `{f.get('method')} {f.get('path_template')}`")
            sections.append(f"- **Source File**: `{rt.get('file_path') or 'Not localized'}` (line {rt.get('line_number') or 'N/A'})")
            sections.append(f"- **Handler Function**: `{rt.get('handler') or 'Unspecified'}`")
            sections.append(f"- **Recorded Policy/Guards**: `{rt.get('guards') or 'None detected in route metadata'}`")
            sections.append(
                "Verify whether auth decorators (e.g. `@login_required`, `@permission_required`, or middleware) were accidentally omitted or reordered in the handler."
            )

        elif any(w in query for w in ("evidence", "proof", "support")):
            sections.append(f"### Supporting Evidence Items ({len(evs)} items cited)")
            if evs:
                for idx, ev in enumerate(evs, 1):
                    sections.append(
                        f"**[{idx}] Evidence `{ev['id']}`** — Type: `{ev.get('type')}`, Principal: `{ev.get('principal_id') or 'N/A'}`"
                    )
            else:
                sections.append("No independent evidence items are currently attached to this finding record.")

        elif any(w in query for w in ("missing", "gap", "incomplete", "audit")):
            sections.append(f"### Evidence Quality & Auditability Assessment")
            sections.append(
                f"- **Quality Score**: {quality.overall_score}/100 (**{quality.quality_band}**)"
            )
            sections.append(f"- **Audit Ready**: {'Yes' if quality.is_audit_ready else 'No'}")
            if quality.missing_items:
                sections.append("#### Missing Evidence Items:")
                for item in quality.missing_items:
                    sections.append(f"- ❌ {item}")
            else:
                sections.append("✅ All 9 audit dimensions are satisfied.")

        elif any(w in query for w in ("next", "recommend", "fix", "inspect", "remediate")):
            sections.append(f"### Next-Step Investigation Guidance")
            sections.append(f"1. **Inspect Code**: Check `{rt.get('file_path') or 'handler'}` around line {rt.get('line_number') or 'declaration'}.")
            sections.append("2. **Replay Probe**: Execute differential probe with authenticated principal matching baseline vs candidate.")
            sections.append("3. **Check Effect**: Inspect database writes to ensure no cross-tenant state modification occurred.")

        else:
            # General overview
            sections.append(f"### Finding Overview (`{finding_id}`)")
            sections.append(
                f"- **Endpoint**: `{f.get('method')} {f.get('path_template')}`"
            )
            sections.append(
                f"- **Triage**: `{f.get('triage_status')}` | **Severity**: `{f.get('severity')}`"
            )
            sections.append(
                f"- **Baseline -> Candidate**: HTTP `{f.get('baseline_status')}` -> `{f.get('candidate_status')}`"
            )
            sections.append(
                f"- **Evidence Items**: {len(evs)} attached (Quality Band: {quality.quality_band})"
            )
            if f.get("description"):
                sections.append(f"\n{f['description']}")

        # Always append missing evidence callouts if there are gaps
        if quality.missing_items and "missing" not in query:
            sections.append("\n> ℹ️ **Notice of Incomplete Evidence**:")
            for m in quality.missing_items[:2]:
                sections.append(f"> - Missing: {m}")

        return "\n\n".join(sections), citations
