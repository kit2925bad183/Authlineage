"""Cross-Release Authorization Intelligence Engine for AuthLineage.

Analyzes longitudinal release history across multiple software releases (N >= 2)
to identify:
- High-churn routes (repeatedly modified endpoints)
- Authorization guard flips (guards toggled or removed and restored)
- Repeated broken-access-control regressions
- Recurring uncertain/insufficient triage classifications
- Resource-centric change clusters
- Previously resolved findings that reappear (regressive resurfacing)
"""
from __future__ import annotations

import collections
import json
import re
from typing import Any, Dict, List, Optional, Set, Tuple
from authlineage.storage.db import Database, db


def _extract_resource_token(route_path: str) -> str:
    """Extract primary resource entity name from a path template."""
    clean = route_path.strip("/").split("?")[0]
    segments = clean.split("/")
    # Skip api prefixes like /api, /v1, /v2
    filtered = [s for s in segments if not s.startswith("v") or not s[1:].isdigit()]
    filtered = [s for s in filtered if s not in ("api", "app", "rest", "internal", "public")]
    for seg in filtered:
        if not (seg.startswith("{") or seg.startswith(":") or seg.isdigit()):
            return seg.lower()
    return "root"


class CrossReleaseAnalyzer:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def analyze_project(self, project_id: str) -> Dict[str, Any]:
        """Perform comprehensive longitudinal cross-release analysis for a project."""
        # 1. Fetch releases in chronological order
        releases = self.db.fetchall(
            "SELECT * FROM releases WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        )
        if len(releases) < 2:
            return {
                "project_id": project_id,
                "release_count": len(releases),
                "message": "At least 2 releases are required for cross-release analysis.",
                "timeline": [],
                "churn_routes": [],
                "guard_flips": [],
                "repeated_regressions": [],
                "recurring_uncertain": [],
                "repeated_relaxations": [],
                "resource_clusters": {},
                "reopened_findings": [],
            }

        release_ids = [r["id"] for r in releases]
        release_map = {r["id"]: dict(r) for r in releases}

        # 2. Fetch all routes for these releases
        placeholders = ",".join("?" for _ in release_ids)
        routes = self.db.fetchall(
            f"SELECT * FROM routes WHERE release_id IN ({placeholders}) ORDER BY created_at ASC",
            tuple(release_ids),
        )

        # 3. Fetch all findings across these releases
        findings = self.db.fetchall(
            f"""SELECT f.*, a.name as analysis_name 
               FROM findings f 
               LEFT JOIN analyses a ON f.analysis_id = a.id 
               WHERE f.project_id = ? 
               ORDER BY f.created_at ASC""",
            (project_id,),
        )

        # 4. Track route occurrences across releases: (method, path) -> list of route rows
        route_evolution: Dict[Tuple[str, str], List[Dict[str, Any]]] = collections.defaultdict(list)
        for r in routes:
            key = (r["method"].upper(), r["path_template"])
            route_evolution[key].append(dict(r))

        # Identify Churn Routes: routes that changed handlers or parameters across releases
        churn_routes = []
        for (method, path), history in route_evolution.items():
            if len(history) >= 2:
                handlers = {h.get("handler") for h in history if h.get("handler")}
                if len(handlers) >= 2 or len(history) >= 3:
                    churn_routes.append({
                        "method": method,
                        "path_template": path,
                        "releases_count": len(history),
                        "distinct_handlers": list(handlers),
                        "resource": _extract_resource_token(path),
                        "occurrences": [
                            {"release_id": h["release_id"], "version": release_map.get(h["release_id"], {}).get("version"), "handler": h.get("handler")}
                            for h in history
                        ],
                    })

        # 5. Track Findings across releases: map by route & category
        findings_by_route: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
        for f in findings:
            route_target = f.get("original_route") or f.get("regressed_route") or "unknown"
            findings_by_route[route_target].append(dict(f))

        # Repeated Regressions: routes with findings occurring in multiple analyses/releases
        repeated_regressions = []
        recurring_uncertain = []
        repeated_relaxations = []
        reopened_findings = []

        for route_str, f_list in findings_by_route.items():
            reg_findings = [f for f in f_list if f.get("triage_outcome") == "REGRESSION"]
            if len(reg_findings) >= 2:
                repeated_regressions.append({
                    "route": route_str,
                    "recurrence_count": len(reg_findings),
                    "finding_uids": [f["finding_uid"] for f in reg_findings],
                    "severities": list(set(f["severity"] for f in reg_findings)),
                    "first_seen": reg_findings[0]["created_at"],
                    "latest_seen": reg_findings[-1]["created_at"],
                    "releases_affected": list(set(f.get("release_id") for f in reg_findings if f.get("release_id"))),
                })

            uncertain_findings = [
                f for f in f_list if f.get("triage_outcome") in ("UNCERTAIN", "INSUFFICIENT_EVIDENCE", "ABSTAIN")
            ]
            if len(uncertain_findings) >= 2:
                recurring_uncertain.append({
                    "route": route_str,
                    "count": len(uncertain_findings),
                    "triage_outcomes": [f["triage_outcome"] for f in uncertain_findings],
                    "recommendation": "Manual evidence capture or legitimate test principal assertion needed.",
                })

            relax_findings = [
                f for f in f_list if f.get("triage_outcome") in ("INTENTIONAL_EVOLUTION", "SAFE_TIGHTENING")
            ]
            if len(relax_findings) >= 2:
                repeated_relaxations.append({
                    "route": route_str,
                    "count": len(relax_findings),
                    "outcomes": [f["triage_outcome"] for f in relax_findings],
                })

            # Check for reopened findings: finding that had workflow_status in ('FIXED', 'DISMISSED_INTENDED')
            # and later a finding with same route/category was generated
            has_resolved = any(f.get("workflow_status") in ("FIXED", "DISMISSED_INTENDED") for f in f_list)
            has_open_regression = any(f.get("workflow_status") == "OPEN" and f.get("triage_outcome") == "REGRESSION" for f in f_list)
            if has_resolved and has_open_regression:
                reopened_findings.append({
                    "route": route_str,
                    "prior_resolved_findings": [f["finding_uid"] for f in f_list if f.get("workflow_status") in ("FIXED", "DISMISSED_INTENDED")],
                    "reopened_findings": [f["finding_uid"] for f in f_list if f.get("workflow_status") == "OPEN" and f.get("triage_outcome") == "REGRESSION"],
                    "status": "REOPENED_ALERT",
                })

        # 6. Guard Flips: detect transitions in authorization outcomes on mapped routes
        # e.g., Release 1: Safe -> Release 2: Regression -> Release 3: Safe (or vice versa)
        guard_flips = []
        for route_str, f_list in findings_by_route.items():
            if len(f_list) >= 2:
                outcomes = [f.get("triage_outcome") for f in f_list]
                # Check for flip between REGRESSION and non-REGRESSION
                has_regression = "REGRESSION" in outcomes
                has_safe = any(o in ("SAFE_TIGHTENING", "SAFE_REFACTORING", "INTENTIONAL_EVOLUTION", "INTENDED", "SAFE") for o in outcomes)
                if has_regression and has_safe:
                    guard_flips.append({
                        "route": route_str,
                        "path_template": route_str,
                        "flips_count": len(outcomes) - 1,
                        "transition_sequence": outcomes,
                        "observation": f"Authorization policy toggled across releases ({' -> '.join(outcomes[:4])})",
                        "finding_uids": [f.get("finding_uid") or f.get("id") for f in f_list],
                    })

        # 7. Resource Clusters
        resource_clusters: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
        for (method, path), history in route_evolution.items():
            res_token = _extract_resource_token(path)
            resource_clusters[res_token].append({
                "method": method,
                "path": path,
                "versions": [release_map.get(h["release_id"], {}).get("version") for h in history],
                "finding_count": len(findings_by_route.get(path, [])),
            })

        # 8. Longitudinal Timeline Events
        timeline = []
        for r in releases:
            rel_findings = [f for f in findings if f.get("release_id") == r["id"]]
            reg_count = sum(1 for f in rel_findings if f.get("triage_outcome") == "REGRESSION")
            safe_count = sum(1 for f in rel_findings if f.get("triage_outcome") != "REGRESSION")

            timeline.append({
                "release_id": r["id"],
                "version": r["version"],
                "tag": r["tag"],
                "commit_hash": r.get("commit_hash"),
                "created_at": r["created_at"],
                "findings_count": len(rel_findings),
                "regressions_count": reg_count,
                "safe_evolutions_count": safe_count,
            })

        return {
            "project_id": project_id,
            "release_count": len(releases),
            "timeline": timeline,
            "churn_routes": churn_routes,
            "guard_flips": guard_flips,
            "repeated_regressions": repeated_regressions,
            "recurring_uncertain": recurring_uncertain,
            "repeated_relaxations": repeated_relaxations,
            "resource_clusters": dict(resource_clusters),
            "reopened_findings": reopened_findings,
            "total_findings_evaluated": len(findings),
        }


cross_release_analyzer = CrossReleaseAnalyzer()
