"""Explainable Multi-Factor Authorization Risk Scoring Engine for AuthLineage.

Calculates deterministic, transparent risk scores for findings based on verified unauthorized
effects, resource sensitivity, operation types, cross-tenant isolation breaches, and recurrence.

CRITICAL INVARIANT:
Risk prioritization produces an urgent investigation priority score (0-100) and NEVER modifies
or overrides the underlying oracle or triage outcome (e.g. REGRESSION, UNCERTAIN).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from authlineage.intelligence.risk.config import (
    DEFAULT_RISK_WEIGHTS,
    OPERATION_RISK_MAP,
    RISK_THRESHOLDS,
    SENSITIVE_RESOURCE_KEYWORDS,
)
from authlineage.storage.db import Database, db

MODEL_VERSION = "1.0.0"


class RiskLevel(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class RiskScoreResult:
    finding_id: str
    score: float
    level: RiskLevel
    factor_scores: Dict[str, float]
    weights: Dict[str, float]
    explanation: str
    risk_category: str = ""
    model_version: str = MODEL_VERSION

    def __post_init__(self):
        if not self.risk_category:
            self.risk_category = self.level.value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "score": self.score,
            "level": self.level.value,
            "risk_category": self.risk_category,
            "factor_scores": self.factor_scores,
            "weights": self.weights,
            "explanation": self.explanation,
            "model_version": self.model_version,
        }


def evaluate_resource_sensitivity(route_path: str, resource_name: Optional[str] = None) -> float:
    """Evaluate resource sensitivity score between 0.0 and 1.0."""
    target_str = f"{route_path} {resource_name or ''}".lower()
    for kw in SENSITIVE_RESOURCE_KEYWORDS["critical"]:
        if kw in target_str:
            return 1.0
    for kw in SENSITIVE_RESOURCE_KEYWORDS["high"]:
        if kw in target_str:
            return 0.75
    for kw in SENSITIVE_RESOURCE_KEYWORDS["medium"]:
        if kw in target_str:
            return 0.5
    return 0.25


def determine_risk_category(score: float) -> RiskLevel:
    """Map numeric score (0-100) to standard categorical band."""
    if score >= RISK_THRESHOLDS["CRITICAL"]:
        return RiskLevel.CRITICAL
    if score >= RISK_THRESHOLDS["HIGH"]:
        return RiskLevel.HIGH
    if score >= RISK_THRESHOLDS["MEDIUM"]:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


class RiskPrioritizer:
    """Calculates explainable, multi-factor risk scores."""

    def __init__(
        self,
        database: Optional[Database] = None,
        weights: Optional[Dict[str, float]] = None,
    ):
        self.db = database or db
        self.weights = weights or DEFAULT_RISK_WEIGHTS.copy()
        # Ensure weights sum to 1.0
        total_w = sum(self.weights.values())
        if total_w > 0:
            self.weights = {k: v / total_w for k, v in self.weights.items()}

    def score_finding(
        self,
        finding: Union[str, Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None,
    ) -> RiskScoreResult:
        """Calculate explainable risk score for a single finding (by ID or dict)."""
        finding_dict: Dict[str, Any] = {}
        if isinstance(finding, str):
            row = self.db.fetchone("SELECT * FROM findings WHERE id = ?", (finding,))
            if row:
                finding_dict = dict(row)
            else:
                finding_dict = {"id": finding}
        elif isinstance(finding, dict):
            finding_dict = finding
        else:
            finding_dict = {}

        finding_id = str(finding_dict.get("id") or "")
        ctx = context or {}
        raw_evidence = finding_dict.get("evidence")
        if isinstance(raw_evidence, str):
            try:
                raw_evidence = json.loads(raw_evidence)
            except Exception:
                raw_evidence = {}
        elif not isinstance(raw_evidence, dict):
            raw_evidence = {}

        # 1. Verified unauthorized effect (200/201/204 when expected 401/403)
        effect_cat = (finding_dict.get("effect_category") or raw_evidence.get("effect_category") or "").upper()
        triage_outcome = (finding_dict.get("triage_status") or finding_dict.get("triage_outcome") or "").upper()
        is_regression = triage_outcome == "REGRESSION" or effect_cat in ("RELAXATION_CONFIRMED", "UNAUTHORIZED_ALLOW")
        unauth_effect_val = 1.0 if is_regression else (0.5 if triage_outcome in ("UNCERTAIN", "INSUFFICIENT_EVIDENCE") else 0.1)

        # 2. Cross-tenant access
        orig_route = finding_dict.get("path_template") or finding_dict.get("original_route") or ""
        reg_route = finding_dict.get("regressed_route") or orig_route
        is_cross_tenant = (
            "tenant" in reg_route.lower()
            or "org" in reg_route.lower()
            or ctx.get("is_cross_tenant", False)
            or raw_evidence.get("cross_tenant", False)
        )
        cross_tenant_val = 1.0 if is_cross_tenant else 0.0

        # 3. Unauthorized mutation (DB state changed under unauthorized caller)
        has_mutation = (
            raw_evidence.get("witness_mutation", False)
            or effect_cat == "UNAUTHORIZED_MUTATION"
            or ctx.get("has_mutation", False)
            or bool(finding_dict.get("effect_divergence"))
        )
        mutation_val = 1.0 if has_mutation else 0.0

        # 4. Resource sensitivity
        resource_sensitivity_val = evaluate_resource_sensitivity(
            reg_route or orig_route,
            ctx.get("resource_name"),
        )

        # 5. Operation type (DELETE > BULK > CREATE > UPDATE > READ)
        op_type = (ctx.get("operation_type") or raw_evidence.get("operation") or finding_dict.get("method") or "").lower()
        if not op_type or op_type not in OPERATION_RISK_MAP:
            if "delete" in reg_route.lower() or finding_dict.get("method", "").upper() == "DELETE":
                op_type = "delete"
            elif any(b in reg_route.lower() for b in ("batch", "bulk", "export", "mass")):
                op_type = "bulk"
            elif any(w in reg_route.lower() for w in ("create", "add")) or finding_dict.get("method", "").upper() == "POST":
                op_type = "create"
            elif any(u in reg_route.lower() for u in ("update", "edit")) or finding_dict.get("method", "").upper() in ("PUT", "PATCH"):
                op_type = "update"
            else:
                op_type = "read"
        op_type_val = OPERATION_RISK_MAP.get(op_type, 0.4)

        # 6. Bulk operation
        is_bulk = (
            op_type == "bulk"
            or any(b in reg_route.lower() for b in ("bulk", "batch", "export", "all", "mass"))
            or ctx.get("is_bulk", False)
        )
        bulk_val = 1.0 if is_bulk else 0.0

        # 7. Finding recurrence
        recurrence_count = ctx.get("recurrence_count", 0)
        recurrence_val = min(1.0, recurrence_count * 0.35)

        # 8. Data exposure
        has_data_exposure = (
            ctx.get("has_data_exposure", False)
            or raw_evidence.get("data_exposure", False)
            or any(kw in reg_route.lower() for kw in ("profile", "user", "secret", "token", "export"))
        )
        data_exposure_val = 1.0 if has_data_exposure else 0.15

        # 9. Scope of affected routes
        affected_count = ctx.get("affected_routes_count", 1)
        scope_val = min(1.0, affected_count / 5.0)

        # 10. Evidence confidence
        sre_score = float(finding_dict.get("sre_json", {}).get("confidence", 0.9) if isinstance(finding_dict.get("sre_json"), dict) else 0.9)
        evidence_confidence_val = max(0.2, min(1.0, sre_score))

        factor_values = {
            "verified_unauthorized_effect": unauth_effect_val,
            "cross_tenant_access": cross_tenant_val,
            "unauthorized_mutation": mutation_val,
            "resource_sensitivity": resource_sensitivity_val,
            "operation_type": op_type_val,
            "bulk_operation": bulk_val,
            "finding_recurrence": recurrence_val,
            "data_exposure": data_exposure_val,
            "scope_of_affected_routes": scope_val,
            "evidence_confidence": evidence_confidence_val,
        }

        # Weighted calculation
        total_score = sum(factor_values[k] * self.weights[k] for k in self.weights) * 100.0
        final_score = round(max(0.0, min(100.0, total_score)), 1)
        category = determine_risk_category(final_score)

        # Generate human-readable explanation
        top_factors = sorted(
            [(k, factor_values[k] * self.weights[k] * 100.0) for k in factor_values],
            key=lambda x: x[1],
            reverse=True,
        )
        top_explanations = []
        for factor_name, contribution in top_factors[:3]:
            if contribution > 4.0:
                readable = factor_name.replace("_", " ").title()
                top_explanations.append(f"{readable} (+{contribution:.1f} pts)")

        explanation = (
            f"Risk score {final_score}/100 ({category.value}). "
            f"Key drivers: {', '.join(top_explanations) if top_explanations else 'Baseline route sensitivity'}. "
            f"Original triage verdict: {triage_outcome} (preserved without alteration)."
        )

        return RiskScoreResult(
            finding_id=finding_id,
            score=final_score,
            level=category,
            factor_scores={k: round(v, 3) for k, v in factor_values.items()},
            weights={k: round(v, 3) for k, v in self.weights.items()},
            explanation=explanation,
            risk_category=category.value,
            model_version=MODEL_VERSION,
        )


risk_prioritizer = RiskPrioritizer()
