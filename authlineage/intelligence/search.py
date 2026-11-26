"""Natural Language Security Search for AuthLineage.

Parses natural language security queries into validated, injection-safe
AST filter representations and executes them with workspace isolation.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from authlineage.intelligence.evidence_quality import EvidenceQualityAssessor
from authlineage.intelligence.risk.scoring import RiskPrioritizer
from authlineage.storage.db import Database, db


@dataclass
class FilterAST:
    triage_status: Optional[List[str]] = None
    severity: Optional[List[str]] = None
    methods: Optional[List[str]] = None
    resource_keywords: Optional[List[str]] = None
    min_risk_score: Optional[float] = None
    min_quality_score: Optional[float] = None
    max_quality_score: Optional[float] = None
    category: Optional[str] = None
    has_effect_divergence: Optional[bool] = None


@dataclass
class SearchResult:
    query: str
    parsed_ast: Dict[str, Any]
    explanation: str
    total_matches: int
    matches: List[Dict[str, Any]]


class NaturalLanguageSecuritySearch:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db
        self.risk_prioritizer = RiskPrioritizer(self.db)
        self.quality_assessor = EvidenceQualityAssessor(self.db)

    def parse_query(self, query: str) -> Tuple[FilterAST, str]:
        """Convert natural language query into validated FilterAST and human explanation."""
        q = query.lower()
        ast = FilterAST()
        explanations = []

        # Triage status detection
        statuses = []
        if "regression" in q:
            statuses.append("REGRESSION")
        if "relaxation" in q or "relaxed" in q:
            statuses.append("RELAXATION")
        if "uncertain" in q or "indeterminate" in q:
            statuses.append("UNCERTAIN")
        if "intended" in q or "safe" in q:
            statuses.append("INTENDED")
        if statuses:
            ast.triage_status = statuses
            explanations.append(f"Triage status in {statuses}")

        # Risk score qualifiers (check first)
        if "critical risk" in q:
            ast.min_risk_score = 85.0
            explanations.append("Risk score >= 85.0")
        elif "high risk" in q or "highest risk" in q:
            ast.min_risk_score = 70.0
            explanations.append("Risk score >= 70.0")

        # Evidence quality qualifiers
        if "low quality" in q or "incomplete evidence" in q or "missing evidence" in q:
            ast.max_quality_score = 50.0
            explanations.append("Evidence quality <= 50.0")
        elif "high quality" in q or "audit ready" in q:
            ast.min_quality_score = 70.0
            explanations.append("Evidence quality >= 70.0")

        # Severity detection (avoid matching 'high' in 'high risk' or 'high quality')
        severities = []
        if re.search(r"\bcritical\b(?!\s+risk)", q):
            severities.append("CRITICAL")
        if re.search(r"\bhigh\b(?!\s+(risk|quality|band|confidence|driver))", q):
            severities.append("HIGH")
        if re.search(r"\bmedium\b(?!\s+(risk|quality|band))", q):
            severities.append("MEDIUM")
        if re.search(r"\blow\b(?!\s+(risk|quality|band|confidence))", q):
            severities.append("LOW")
        if severities:
            ast.severity = severities
            explanations.append(f"Severity in {severities}")

        # HTTP methods
        methods = []
        for m in ("get", "post", "put", "delete", "patch"):
            if re.search(rf"\b{m}\b", q):
                methods.append(m.upper())
        if "mutating" in q or "state-changing" in q:
            methods.extend(["POST", "PUT", "PATCH", "DELETE"])
            methods = list(set(methods))
        if methods:
            ast.methods = methods
            explanations.append(f"HTTP method in {methods}")

        # Effect divergence
        if "mutation" in q or "effect" in q or "side effect" in q or "db write" in q:
            ast.has_effect_divergence = True
            explanations.append("Observed state effect / DB divergence")

        # Resource keywords (extract key nouns)
        common_resources = [
            "billing", "user", "users", "admin", "tenant", "org", "account", "accounts",
            "payment", "order", "document", "file", "token", "auth", "role",
            "report", "project", "data", "profile"
        ]
        found_resources = [res for res in common_resources if re.search(rf"\b{res}\b", q)]
        if found_resources:
            ast.resource_keywords = found_resources
            explanations.append(f"Target path/resource matches: {found_resources}")

        summary = "Searching for findings matching: " + ("; ".join(explanations) if explanations else "all criteria")
        return ast, summary

    def execute_search(
        self,
        query: str,
        project_id: str,
        limit: int = 50,
    ) -> SearchResult:
        """Execute validated AST query against project findings."""
        ast, explanation = self.parse_query(query)

        # Base query with workspace isolation
        sql = "SELECT * FROM findings WHERE project_id = ?"
        params: List[Any] = [project_id]

        if ast.severity:
            placeholders = ",".join("?" for _ in ast.severity)
            sql += f" AND severity IN ({placeholders})"
            params.extend(ast.severity)

        sql += " ORDER BY created_at DESC"

        raw_findings = self.db.fetchall(sql, tuple(params))
        filtered_matches = []

        for row in raw_findings:
            f = dict(row)
            triage = (f.get("triage_outcome") or f.get("triage_status") or "").upper()
            route_str = (f.get("original_route") or f.get("regressed_route") or f.get("path_template") or "").lower()
            method = (f.get("method") or (route_str.split(" ")[0] if " " in route_str else "GET")).upper()

            # Filter by triage status
            if ast.triage_status and triage not in ast.triage_status:
                continue

            # Filter by HTTP method
            if ast.methods and method not in ast.methods:
                if not any(m.lower() in route_str.split(" ") for m in ast.methods):
                    continue

            # Filter by resource keyword if specified
            if ast.resource_keywords:
                if not any(kw in route_str for kw in ast.resource_keywords):
                    continue

            # Check effect divergence if specified
            if ast.has_effect_divergence:
                eff_cat = (f.get("effect_category") or "").upper()
                if not (f.get("effect_divergence") or eff_cat in ("STATE_MUTATION", "UNAUTHORIZED_MUTATION", "UNAUTHORIZED_ALLOW")):
                    continue

            # Compute risk and quality scores
            risk = self.risk_prioritizer.score_finding(f["id"])
            quality = self.quality_assessor.assess_finding(f["id"])

            if ast.min_risk_score is not None and risk.score < ast.min_risk_score:
                continue
            if ast.min_quality_score is not None and quality.overall_score < ast.min_quality_score:
                continue
            if ast.max_quality_score is not None and quality.overall_score > ast.max_quality_score:
                continue

            f["risk_score"] = risk.score
            f["risk_level"] = risk.level.value
            f["evidence_quality_score"] = quality.overall_score
            f["quality_band"] = quality.quality_band
            filtered_matches.append(f)

            if len(filtered_matches) >= limit:
                break

        return SearchResult(
            query=query,
            parsed_ast=asdict(ast),
            explanation=explanation,
            total_matches=len(filtered_matches),
            matches=filtered_matches,
        )
