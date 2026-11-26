"""Evidence Quality and Completeness Assessor for AuthLineage.

Evaluates security findings across 9 objective audit dimensions to quantify
evidence completeness, reproducibility, and audit readiness.

CRITICAL INVARIANT:
This component assesses the completeness and transparency of the supporting evidence.
It NEVER modifies, overrides, or weakens the underlying security finding or triage outcome.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from authlineage.storage.db import Database, db


class QualityBand(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INSUFFICIENT = "INSUFFICIENT"


@dataclass
class DimensionResult:
    name: str
    score: float
    max_score: float
    passed: bool
    details: str
    remediation: Optional[str] = None


@dataclass
class EvidenceQualityReport:
    finding_id: str
    overall_score: float  # 0.0 to 100.0
    quality_band: str  # QualityBand
    is_audit_ready: bool
    dimensions: Dict[str, DimensionResult]
    missing_items: List[str]
    remediation_recommendations: List[str]
    total_evidence_count: int
    review_status: str  # unreviewed, verified, disputed, needs_more_evidence


class EvidenceQualityAssessor:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def assess_finding(self, finding_id: str) -> EvidenceQualityReport:
        """Perform comprehensive 9-dimension audit of evidence supporting a finding."""
        finding = self.db.fetchone("SELECT * FROM findings WHERE id = ?", (finding_id,))
        if not finding:
            return self._empty_report(finding_id, "Finding not found")

        # Fetch evidence rows from table or evidence_json
        evidence_rows = []
        try:
            evidence_rows = self.db.fetchall(
                "SELECT * FROM evidence WHERE finding_id = ?",
                (finding_id,),
            )
        except Exception:
            evidence_rows = []

        raw_ev = finding.get("evidence_json")
        if isinstance(raw_ev, str):
            try:
                raw_ev = json.loads(raw_ev)
            except Exception:
                raw_ev = {}
        elif not isinstance(raw_ev, dict):
            raw_ev = {}

        raw_witness = finding.get("witness_json")
        if isinstance(raw_witness, str):
            try:
                raw_witness = json.loads(raw_witness)
            except Exception:
                raw_witness = {}
        elif not isinstance(raw_witness, dict):
            raw_witness = {}

        # Fetch route record if available
        route = None
        if finding.get("route_id"):
            route = self.db.fetchone("SELECT * FROM routes WHERE id = ?", (finding["route_id"],))
        if not route:
            r_str = finding.get("original_route") or finding.get("path_template") or ""
            target_path = r_str.split(" ")[1] if " " in r_str else r_str
            if target_path:
                try:
                    route = self.db.fetchone("SELECT * FROM routes WHERE path_template = ? LIMIT 1", (target_path,))
                except Exception:
                    route = None

        # Fetch evidence reviews if any
        reviews = []
        try:
            reviews = self.db.fetchall(
                "SELECT * FROM evidence_reviews WHERE finding_id = ? ORDER BY created_at DESC",
                (finding_id,),
            )
        except Exception:
            reviews = []
        review_status = reviews[0].get("review_status", "unreviewed") if reviews else "unreviewed"

        dimensions: Dict[str, DimensionResult] = {}
        missing_items: List[str] = []
        recommendations: List[str] = []

        # 1. Baseline Request/Response Completeness (15 pts)
        has_baseline = False
        baseline_details = "No baseline probe execution evidence recorded."
        for ev in evidence_rows:
            details = ev.get("details") or {}
            if isinstance(details, str):
                try:
                    details = json.loads(details)
                except Exception:
                    details = {}
            if details.get("baseline_status") or details.get("baseline_response") or "baseline" in str(ev.get("type", "")).lower():
                has_baseline = True
                baseline_details = f"Baseline probe documented with status: {details.get('baseline_status', 'recorded')}."
                break
        if not has_baseline and (finding.get("baseline_status") or raw_ev.get("baseline_status") or raw_witness.get("baseline_status")):
            has_baseline = True
            st = finding.get("baseline_status") or raw_ev.get("baseline_status") or raw_witness.get("baseline_status")
            baseline_details = f"Baseline execution status {st} recorded in finding."

        d1_score = 15.0 if has_baseline else 0.0
        if not has_baseline:
            missing_items.append("Baseline probe response or status code")
            recommendations.append("Execute probe against baseline release to capture baseline status and response body.")
        dimensions["baseline_completeness"] = DimensionResult(
            name="Baseline Completeness",
            score=d1_score,
            max_score=15.0,
            passed=has_baseline,
            details=baseline_details,
            remediation="Re-run baseline probe or import baseline release capture." if not has_baseline else None,
        )

        # 2. Candidate Request/Response Completeness (15 pts)
        has_candidate = False
        candidate_details = "No candidate probe execution evidence recorded."
        for ev in evidence_rows:
            details = ev.get("details") or {}
            if isinstance(details, str):
                try:
                    details = json.loads(details)
                except Exception:
                    details = {}
            if details.get("candidate_status") or details.get("candidate_response") or "candidate" in str(ev.get("type", "")).lower() or ev.get("type") == "http_probe":
                has_candidate = True
                candidate_details = f"Candidate probe documented with status: {details.get('candidate_status', 'recorded')}."
                break
        if not has_candidate and (finding.get("candidate_status") or raw_ev.get("candidate_status") or raw_witness.get("candidate_status")):
            has_candidate = True
            st = finding.get("candidate_status") or raw_ev.get("candidate_status") or raw_witness.get("candidate_status")
            candidate_details = f"Candidate execution status {st} recorded in finding."

        d2_score = 15.0 if has_candidate else 0.0
        if not has_candidate:
            missing_items.append("Candidate probe response or status code")
            recommendations.append("Execute HTTP probe against candidate release to capture actual status code and headers.")
        dimensions["candidate_completeness"] = DimensionResult(
            name="Candidate Completeness",
            score=d2_score,
            max_score=15.0,
            passed=has_candidate,
            details=candidate_details,
            remediation="Execute dynamic probe against candidate endpoint." if not has_candidate else None,
        )

        # 3. Principal Context Completeness (10 pts)
        has_principal = False
        principal_info = []
        for ev in evidence_rows:
            if ev.get("principal_id") or ev.get("principal_role"):
                has_principal = True
                principal_info.append(f"Principal ID: {ev.get('principal_id')}, Role: {ev.get('principal_role')}")
        if not has_principal:
            p_val = finding.get("principal_id") or raw_ev.get("principal_id") or raw_ev.get("principal") or raw_witness.get("principal")
            if p_val:
                has_principal = True
                principal_info.append(f"Principal: {p_val}")

        d3_score = 10.0 if has_principal else 0.0
        if not has_principal:
            missing_items.append("Authenticated principal context (role, permissions, or tenant ID)")
            recommendations.append("Attach test principal profile (role, tenant_id, auth credentials) used during probe.")
        dimensions["principal_context"] = DimensionResult(
            name="Principal Context",
            score=d3_score,
            max_score=10.0,
            passed=has_principal,
            details="; ".join(principal_info) if has_principal else "No principal identity or role attached.",
            remediation="Attach principal definition to evidence." if not has_principal else None,
        )

        # 4. Effect Traceability (15 pts)
        has_effect = False
        effect_desc = "No state mutation or side effect captured."
        for ev in evidence_rows:
            details = ev.get("details") or {}
            if isinstance(details, str):
                try:
                    details = json.loads(details)
                except Exception:
                    details = {}
            if details.get("effect_oracle") or details.get("db_diff") or details.get("effect_divergence") is not None:
                has_effect = True
                effect_desc = f"Effect oracle verified: {details.get('effect_oracle', 'db diff recorded')}."
                break
        eff_cat = (finding.get("effect_category") or raw_ev.get("effect_category") or "").upper()
        if not has_effect and (finding.get("effect_divergence") or eff_cat in ("STATE_MUTATION", "UNAUTHORIZED_MUTATION", "UNAUTHORIZED_ALLOW", "RELAXATION_CONFIRMED") or raw_witness.get("witness_mutation")):
            has_effect = True
            effect_desc = f"Observed effect category: {eff_cat or 'divergence recorded'}."

        d4_score = 15.0 if has_effect else 0.0
        if not has_effect:
            missing_items.append("Observable effect or database mutation audit trace")
            recommendations.append("Execute effect oracle or DB diff snapshot to confirm whether unauthorized write/read occurred.")
        dimensions["effect_traceability"] = DimensionResult(
            name="Effect Traceability",
            score=d4_score,
            max_score=15.0,
            passed=has_effect,
            details=effect_desc,
            remediation="Run effect verification probe to capture database mutation traces." if not has_effect else None,
        )

        # 5. Route Localization Certainty (10 pts)
        has_loc = False
        loc_desc = "No source code location mapped."
        handler = route.get("handler") if route else finding.get("handler")
        file_path = route.get("file_path") if route else finding.get("file_path")
        line_num = route.get("line_number") if route else finding.get("line_number")

        if handler or (file_path and line_num):
            has_loc = True
            loc_desc = f"Mapped to {file_path or 'handler'}:{line_num or ''} ({handler or 'route'})"

        d5_score = 10.0 if has_loc else 0.0
        if not has_loc:
            missing_items.append("Source code localization (file, handler, or AST line number)")
            recommendations.append("Run route extractor on candidate release to locate handler AST node.")
        dimensions["route_localization"] = DimensionResult(
            name="Route Localization",
            score=d5_score,
            max_score=10.0,
            passed=has_loc,
            details=loc_desc,
            remediation="Map finding to AST route node using static analyzer." if not has_loc else None,
        )

        # 6. Differential Verification (15 pts)
        has_diff = False
        diff_desc = "No behavioral divergence demonstrated."
        triage = (finding.get("triage_outcome") or finding.get("triage_status") or "").upper()
        b_status = finding.get("baseline_status") or raw_ev.get("baseline_status")
        c_status = finding.get("candidate_status") or raw_ev.get("candidate_status")
        if (b_status and c_status and b_status != c_status) or triage in ("REGRESSION", "RELAXATION"):
            has_diff = True
            diff_desc = f"Differential demonstrated: baseline={b_status} vs candidate={c_status} (triage={triage})"

        d6_score = 15.0 if has_diff else 5.0
        if not has_diff:
            missing_items.append("Definite differential behavior comparison")
            recommendations.append("Compare baseline vs candidate responses side-by-side.")
        dimensions["differential_verification"] = DimensionResult(
            name="Differential Verification",
            score=d6_score,
            max_score=15.0,
            passed=has_diff,
            details=diff_desc,
            remediation="Execute differential replay comparing candidate against baseline." if not has_diff else None,
        )

        # 7. Reproducibility Assurance (10 pts)
        route_str = finding.get("original_route") or finding.get("path_template") or ""
        has_repro = bool(route_str or (finding.get("method") and finding.get("path_template")) or finding.get("reproduction_steps"))
        d7_score = 10.0 if has_repro else 0.0
        if not has_repro:
            missing_items.append("Deterministic reproduction parameters (HTTP method and path template)")
            recommendations.append("Store complete HTTP request template and query parameters.")
        dimensions["reproducibility"] = DimensionResult(
            name="Reproducibility Assurance",
            score=d7_score,
            max_score=10.0,
            passed=has_repro,
            details=f"Target: {route_str}".strip() if has_repro else "Missing route target specification",
            remediation="Ensure method and path_template are populated." if not has_repro else None,
        )

        # 8. Classification Justification (5 pts)
        has_just = bool(finding.get("title") or finding.get("remediation") or finding.get("description"))
        d8_score = 5.0 if has_just else 0.0
        if not has_just:
            missing_items.append("Detailed justification narrative")
            recommendations.append("Provide explanatory narrative on why this policy change causes unauthorized access.")
        dimensions["classification_justification"] = DimensionResult(
            name="Classification Justification",
            score=d8_score,
            max_score=5.0,
            passed=has_just,
            details="Narrative justification provided." if has_just else "No descriptive justification found.",
            remediation="Add description explaining the security impact." if not has_just else None,
        )

        # 9. Evidence Tamper-Resistance (5 pts)
        ev_count = len(evidence_rows) + (1 if raw_ev else 0)
        has_tamper = ev_count > 0
        d9_score = 5.0 if has_tamper else 0.0
        dimensions["evidence_tamper_resistance"] = DimensionResult(
            name="Evidence Tamper-Resistance",
            score=d9_score,
            max_score=5.0,
            passed=has_tamper,
            details=f"{ev_count} evidence items recorded.",
            remediation="Ensure all evidence rows record creation timestamps." if not has_tamper else None,
        )

        # Total score
        total_score = sum(d.score for d in dimensions.values())
        total_score = round(min(100.0, max(0.0, total_score)), 1)

        if total_score >= 80.0:
            band = QualityBand.HIGH.value
        elif total_score >= 50.0:
            band = QualityBand.MEDIUM.value
        elif total_score >= 25.0:
            band = QualityBand.LOW.value
        else:
            band = QualityBand.INSUFFICIENT.value

        has_differential = dimensions["differential_verification"].passed
        is_audit_ready = bool(total_score >= 70.0 and has_differential)

        return EvidenceQualityReport(
            finding_id=finding_id,
            overall_score=total_score,
            quality_band=band,
            is_audit_ready=is_audit_ready,
            dimensions=dimensions,
            missing_items=missing_items,
            remediation_recommendations=recommendations,
            total_evidence_count=ev_count,
            review_status=review_status,
        )

    def _empty_report(self, finding_id: str, reason: str) -> EvidenceQualityReport:
        return EvidenceQualityReport(
            finding_id=finding_id,
            overall_score=0.0,
            quality_band=QualityBand.INSUFFICIENT.value,
            is_audit_ready=False,
            dimensions={},
            missing_items=[reason],
            remediation_recommendations=["Verify finding ID and rerun analysis."],
            total_evidence_count=0,
            review_status="unreviewed",
        )
