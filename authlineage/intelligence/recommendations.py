"""Next-Step Recommendation Engine for AuthLineage.

Generates deterministic, evidence-grounded investigation actions and remediation
recommendations tailored to specific findings and authorization risk profiles.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from authlineage.intelligence.evidence_quality import EvidenceQualityAssessor
from authlineage.intelligence.risk.scoring import RiskPrioritizer
from authlineage.storage.db import Database, db


class ActionCategory(str, Enum):
    IMMEDIATE_CONTAINMENT = "IMMEDIATE_CONTAINMENT"
    CODE_LOCALIZATION = "CODE_LOCALIZATION"
    EVIDENCE_COLLECTION = "EVIDENCE_COLLECTION"
    POLICY_REMEDIATION = "POLICY_REMEDIATION"
    REGRESSION_VERIFICATION = "REGRESSION_VERIFICATION"


@dataclass
class RecommendationItem:
    id: str
    category: str  # ActionCategory
    priority: str  # P0_CRITICAL, P1_HIGH, P2_MEDIUM, P3_LOW
    title: str
    description: str
    action_type: str  # manual_inspection, run_probe, code_patch, run_analysis
    repro_command: Optional[str] = None


class NextStepRecommendationEngine:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db
        self.quality_assessor = EvidenceQualityAssessor(self.db)
        self.risk_prioritizer = RiskPrioritizer(self.db)

    def generate_recommendations(self, finding_id: str) -> List[Dict[str, Any]]:
        """Compute structured next-step investigation recommendations for a finding."""
        finding = self.db.fetchone("SELECT * FROM findings WHERE id = ?", (finding_id,))
        if not finding:
            return []

        # Get quality assessment and risk score
        quality = self.quality_assessor.assess_finding(finding_id)
        risk = self.risk_prioritizer.score_finding(finding_id)

        route = None
        if finding.get("route_id"):
            route = self.db.fetchone("SELECT * FROM routes WHERE id = ?", (finding["route_id"],))

        method = (finding.get("method") or "GET").upper()
        path = finding.get("path_template") or "/"
        triage = (finding.get("triage_status") or "FINDING").upper()
        severity = (finding.get("severity") or "MEDIUM").upper()
        is_mutating = method in ("POST", "PUT", "PATCH", "DELETE")

        recommendations: List[RecommendationItem] = []

        # 1. Immediate Containment if Critical / High Regression on Mutating Route
        if triage == "REGRESSION" and (severity in ("CRITICAL", "HIGH") or risk.score >= 70.0) and is_mutating:
            recommendations.append(RecommendationItem(
                id="rec-contain-1",
                category=ActionCategory.IMMEDIATE_CONTAINMENT.value,
                priority="P0_CRITICAL",
                title="Evaluate Route Gate or Immediate Circuit Breaker",
                description=(
                    f"Finding represents an active authorization regression on state-mutating endpoint "
                    f"'{method} {path}'. Check if endpoint should be gated behind a feature flag or temporarily restricted."
                ),
                action_type="manual_inspection",
            ))

        # 2. Code Localization
        file_path = route.get("file_path") if route else finding.get("file_path")
        line_num = route.get("line_number") if route else finding.get("line_number")
        handler = route.get("handler") if route else finding.get("handler")

        loc_desc = f"Inspect handler '{handler or path}'"
        if file_path:
            loc_desc += f" in file '{file_path}'"
            if line_num:
                loc_desc += f" around line {line_num}"

        recommendations.append(RecommendationItem(
            id="rec-loc-1",
            category=ActionCategory.CODE_LOCALIZATION.value,
            priority="P1_HIGH" if triage == "REGRESSION" else "P2_MEDIUM",
            title="Inspect Authorization Guards in Source AST",
            description=f"{loc_desc}. Verify decorators (@login_required, @permission_required), middleware chain, and permissions mapping.",
            action_type="code_patch",
        ))

        # 3. Evidence Collection based on Missing Dimensions
        eff_dim = quality.dimensions.get("effect_traceability")
        if not eff_dim or not eff_dim.passed:
            recommendations.append(RecommendationItem(
                id="rec-ev-effect",
                category=ActionCategory.EVIDENCE_COLLECTION.value,
                priority="P1_HIGH" if is_mutating else "P2_MEDIUM",
                title="Capture Observable Database Mutations (Effect Oracle)",
                description=(
                    f"No state mutation trace is currently associated with finding {finding_id}. "
                    f"Run effect oracle or database snapshot diff against candidate release to verify persistent impact."
                ),
                action_type="run_probe",
            ))

        p_dim = quality.dimensions.get("principal_context")
        if not p_dim or not p_dim.passed:
            recommendations.append(RecommendationItem(
                id="rec-ev-principal",
                category=ActionCategory.EVIDENCE_COLLECTION.value,
                priority="P2_MEDIUM",
                title="Attach Authenticated Test Principal Profile",
                description="Associate test principal identity, roles, and tenant metadata with probe evidence.",
                action_type="run_probe",
            ))

        # 4. Policy Remediation Guidance
        patch_guidance = (
            f"Restore missing authorization check on '{method} {path}'. "
            f"Ensure principal role is verified against resource ownership before executing handler logic."
        )
        if "tenant" in path.lower() or "org" in path.lower():
            patch_guidance += " Ensure database queries strictly filter by session tenant_id to prevent multi-tenant data leaks."

        recommendations.append(RecommendationItem(
            id="rec-remed-1",
            category=ActionCategory.POLICY_REMEDIATION.value,
            priority="P1_HIGH" if triage in ("REGRESSION", "RELAXATION") else "P3_LOW",
            title="Implement Guard & Tenant Scope Enforcement",
            description=patch_guidance,
            action_type="code_patch",
        ))

        # 5. Regression Verification
        recommendations.append(RecommendationItem(
            id="rec-verify-1",
            category=ActionCategory.REGRESSION_VERIFICATION.value,
            priority="P2_MEDIUM",
            title="Re-run Differential Authorization Analysis",
            description="After deploying patch, execute candidate probe to confirm HTTP 401/403 is restored.",
            action_type="run_analysis",
            repro_command=f"python -m authlineage.cli analyze --finding-id {finding_id}",
        ))

        return [asdict(r) for r in recommendations]
