"""Security Intelligence Service for AuthLineage.

Unifies cross-release analysis, graph intelligence, risk prioritization,
evidence quality evaluation, investigation context assembly, read-only assistant,
deterministic recommendations, and collaboration records (notes, reviews, links).
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Set

from authlineage.intelligence import (
    AuthorizationGraph,
    CrossReleaseAnalyzer,
    EvidenceQualityAssessor,
    InvestigationContextEngine,
    NaturalLanguageSecuritySearch,
    NextStepRecommendationEngine,
    RiskPrioritizer,
    SecurityInvestigationAssistant,
)
from authlineage.storage.db import Database, db, _utcnow


class IntelligenceService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db
        self.cross_release = CrossReleaseAnalyzer(self.db)
        self.graph = AuthorizationGraph(self.db)
        self.risk = RiskPrioritizer(self.db)
        self.quality = EvidenceQualityAssessor(self.db)
        self.context = InvestigationContextEngine(self.db)
        self.assistant = SecurityInvestigationAssistant(self.db)
        self.recommendations = NextStepRecommendationEngine(self.db)
        self.search = NaturalLanguageSecuritySearch(self.db)

    def get_cross_release_analysis(self, project_id: str) -> Dict[str, Any]:
        """Perform longitudinal cross-release analysis for a project."""
        return self.cross_release.analyze_project(project_id)

    def get_project_graph(
        self,
        project_id: str,
        release_ids: Optional[List[str]] = None,
        max_depth: Optional[int] = None,
        node_types: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        """Generate interactive relationship graph for a project."""
        graph_builder = AuthorizationGraph(self.db)
        return graph_builder.build_project_graph(
            project_id=project_id,
            release_ids=release_ids,
            max_depth=max_depth,
            node_types=node_types,
        )

    def get_subgraph(
        self,
        project_id: str,
        center_node_id: str,
        max_depth: int = 2,
        node_types: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        """Extract localized subgraph centered on a specific node."""
        graph_builder = AuthorizationGraph(self.db)
        graph_builder.build_project_graph(project_id=project_id)
        return graph_builder.get_subgraph(
            center_node_id=center_node_id,
            max_depth=max_depth,
            node_types=node_types,
        )

    def get_finding_risk(self, finding_id: str) -> Dict[str, Any]:
        """Calculate multi-factor risk score for a finding."""
        res = self.risk.score_finding(finding_id)
        return {
            "finding_id": res.finding_id,
            "score": res.score,
            "level": res.level.value,
            "factor_scores": res.factor_scores,
            "weights": res.weights,
            "explanation": res.explanation,
        }

    def batch_score_findings(self, finding_ids: List[str]) -> List[Dict[str, Any]]:
        """Compute risk scores for multiple findings."""
        results = []
        for fid in finding_ids:
            results.append(self.get_finding_risk(fid))
        return results

    def get_evidence_quality(self, finding_id: str) -> Dict[str, Any]:
        """Assess evidence quality and auditability for a finding."""
        rep = self.quality.assess_finding(finding_id)
        return {
            "finding_id": rep.finding_id,
            "overall_score": rep.overall_score,
            "quality_band": rep.quality_band,
            "is_audit_ready": rep.is_audit_ready,
            "dimensions": {k: v.__dict__ for k, v in rep.dimensions.items()},
            "missing_items": rep.missing_items,
            "remediation_recommendations": rep.remediation_recommendations,
            "total_evidence_count": rep.total_evidence_count,
            "review_status": rep.review_status,
        }

    def get_finding_context(
        self,
        finding_id: str,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build structured, scrubbed context for a finding."""
        ctx = self.context.build_finding_context(finding_id, project_id=project_id)
        if "error" not in ctx:
            ctx["markdown_summary"] = self.context.format_context_markdown(ctx)
        return ctx

    def query_assistant(
        self,
        finding_id: str,
        query: str,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Ask read-only security assistant a question about a finding."""
        resp = self.assistant.query_finding(finding_id, query, project_id=project_id)
        return {
            "finding_id": resp.finding_id,
            "query": resp.query,
            "answer": resp.answer,
            "citations": resp.citations,
            "missing_evidence": resp.missing_evidence,
            "confidence": resp.confidence,
            "injection_detected": resp.injection_detected,
        }

    def get_recommendations(self, finding_id: str) -> List[Dict[str, Any]]:
        """Get deterministic next-step recommendations for a finding."""
        return self.recommendations.generate_recommendations(finding_id)

    def search_security(
        self,
        project_id: str,
        query: str,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Natural language search across project findings."""
        res = self.search.execute_search(query, project_id=project_id, limit=limit)
        return {
            "query": res.query,
            "parsed_ast": res.parsed_ast,
            "explanation": res.explanation,
            "total_matches": res.total_matches,
            "matches": res.matches,
        }

    # Collaboration & Review APIs
    def add_investigation_note(
        self,
        finding_id: str,
        author_email: str,
        note_text: str,
    ) -> Dict[str, Any]:
        """Save an analyst investigation note."""
        note_id = str(uuid.uuid4())
        now = _utcnow()
        self.db.execute(
            """INSERT INTO investigation_notes (id, finding_id, workspace_id, author, note_text, created_at, updated_at)
               VALUES (?, ?, 'default-workspace', ?, ?, ?, ?)""",
            (note_id, finding_id, author_email, note_text, now, now),
        )
        return {
            "id": note_id,
            "finding_id": finding_id,
            "author_email": author_email,
            "author": author_email,
            "note_text": note_text,
            "created_at": now,
        }

    def get_investigation_notes(self, finding_id: str) -> List[Dict[str, Any]]:
        """Retrieve all analyst notes for a finding."""
        notes = self.db.fetchall(
            "SELECT * FROM investigation_notes WHERE finding_id = ? ORDER BY created_at ASC",
            (finding_id,),
        )
        return [dict(n) for n in notes]

    def submit_evidence_review(
        self,
        evidence_id: str,
        finding_id: str,
        reviewer_email: str,
        status: str,
        notes: str = "",
    ) -> Dict[str, Any]:
        """Submit a formal evidence verification review."""
        rev_id = str(uuid.uuid4())
        now = _utcnow()
        self.db.execute(
            """INSERT INTO evidence_reviews (id, finding_id, evidence_id, reviewed_by, review_status, review_notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (rev_id, finding_id, evidence_id, reviewer_email, status, notes, now),
        )
        return {
            "id": rev_id,
            "evidence_id": evidence_id,
            "finding_id": finding_id,
            "reviewer_email": reviewer_email,
            "reviewed_by": reviewer_email,
            "status": status,
            "review_status": status,
            "notes": notes,
        }

    def link_findings(
        self,
        project_id: str,
        source_finding_id: str,
        target_finding_id: str,
        link_type: str = "RELATED",
        notes: str = "",
        verified: bool = True,
    ) -> Dict[str, Any]:
        """Create a bi-directional or typed relationship link between findings."""
        link_id = str(uuid.uuid4())
        now = _utcnow()
        self.db.execute(
            """INSERT INTO finding_links (id, source_finding_id, target_finding_id, relationship_type, created_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (link_id, source_finding_id, target_finding_id, link_type, notes or "system", now),
        )
        return {
            "id": link_id,
            "project_id": project_id,
            "source_finding_id": source_finding_id,
            "target_finding_id": target_finding_id,
            "link_type": link_type,
            "relationship_type": link_type,
            "notes": notes,
            "verified": verified,
        }

    def get_finding_links(self, finding_id: str) -> List[Dict[str, Any]]:
        """Retrieve linked findings."""
        links = self.db.fetchall(
            """SELECT * FROM finding_links 
               WHERE source_finding_id = ? OR target_finding_id = ?""",
            (finding_id, finding_id),
        )
        return [dict(l) for l in links]


# Singleton instance
intelligence_service = IntelligenceService()
