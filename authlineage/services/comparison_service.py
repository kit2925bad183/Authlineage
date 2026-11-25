"""Release Comparison Service for AuthLineage.

Provides two-panel differential comparison between any two application releases:
- Structural endpoint mutations:
  - Added, Removed, Modified, Renamed, Moved, Versioned, Nested, Bulk, Duplicate
- Behavioral authorization divergences:
  - Regressions, Safe Tightenings, Safe Refactorings, Intentional Evolutions
- SRE Route Mapping Confidence Matrix
"""
from __future__ import annotations

import difflib
import json
import re
from typing import Any, Dict, List, Optional, Set, Tuple
from authlineage.services.project_service import project_service
from authlineage.storage.db import Database, db

VERSION_REGEX = re.compile(r"/v(\d+)/", re.IGNORECASE)


def _is_nested_route(path: str) -> bool:
    """Check if route represents a nested parent/child resource hierarchy."""
    segments = [s for s in path.strip("/").split("/") if s]
    param_count = sum(1 for s in segments if s.startswith(("{", ":")) or s.endswith("}"))
    return param_count >= 2 or (len(segments) >= 4 and param_count >= 1)


def _is_bulk_route(path: str) -> bool:
    """Check if route represents a bulk, batch, or mass-operation endpoint."""
    lower = path.lower()
    return any(k in lower for k in ["bulk", "batch", "mass", "export", "import", "all"])


class ComparisonService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def compare_releases(self, base_release_id: str, target_release_id: str) -> Dict[str, Any]:
        """Perform comprehensive structural and behavioral comparison between two releases."""
        base_rel = self.db.fetchone("SELECT * FROM releases WHERE id = ?", (base_release_id,))
        target_rel = self.db.fetchone("SELECT * FROM releases WHERE id = ?", (target_release_id,))

        if not base_rel:
            raise ValueError(f"Base release {base_release_id} not found.")
        if not target_rel:
            raise ValueError(f"Target release {target_release_id} not found.")

        base_routes = self.db.fetchall("SELECT * FROM routes WHERE release_id = ?", (base_release_id,))
        target_routes = self.db.fetchall("SELECT * FROM routes WHERE release_id = ?", (target_release_id,))

        # Map by (method, path_template)
        base_map: Dict[Tuple[str, str], Dict[str, Any]] = {
            (r["method"].upper(), r["path_template"]): dict(r) for r in base_routes
        }
        target_map: Dict[Tuple[str, str], Dict[str, Any]] = {
            (r["method"].upper(), r["path_template"]): dict(r) for r in target_routes
        }

        base_keys = set(base_map.keys())
        target_keys = set(target_map.keys())

        common_keys = base_keys & target_keys
        only_base = base_keys - target_keys
        only_target = target_keys - base_keys

        added_routes: List[Dict[str, Any]] = []
        removed_routes: List[Dict[str, Any]] = []
        modified_routes: List[Dict[str, Any]] = []
        renamed_routes: List[Dict[str, Any]] = []
        moved_routes: List[Dict[str, Any]] = []
        versioned_routes: List[Dict[str, Any]] = []
        nested_routes: List[Dict[str, Any]] = []
        bulk_routes: List[Dict[str, Any]] = []

        # Analyze common routes for modifications
        for k in common_keys:
            b_route = base_map[k]
            t_route = target_map[k]
            handler_changed = (b_route.get("handler") or "") != (t_route.get("handler") or "")
            params_changed = (b_route.get("param_roles_json") or "{}") != (t_route.get("param_roles_json") or "{}")
            
            if _is_nested_route(k[1]):
                nested_routes.append(t_route)
            if _is_bulk_route(k[1]):
                bulk_routes.append(t_route)

            if handler_changed or params_changed:
                modified_routes.append({
                    "method": k[0],
                    "path_template": k[1],
                    "base_handler": b_route.get("handler"),
                    "target_handler": t_route.get("handler"),
                    "handler_changed": handler_changed,
                    "params_changed": params_changed,
                    "base_id": b_route["id"],
                    "target_id": t_route["id"],
                })

        # Match only_base vs only_target to identify renames, moves, and versioning
        matched_target_keys: Set[Tuple[str, str]] = set()
        matched_base_keys: Set[Tuple[str, str]] = set()

        for b_k in only_base:
            b_method, b_path = b_k
            b_route = base_map[b_k]
            b_handler = b_route.get("handler") or ""

            best_match: Optional[Tuple[str, str]] = None
            best_sim = 0.0
            match_category = "renamed"

            for t_k in only_target:
                if t_k in matched_target_keys:
                    continue
                t_method, t_path = t_k
                t_route = target_map[t_k]
                t_handler = t_route.get("handler") or ""

                if b_method != t_method:
                    continue

                # Check version migration (e.g. /v1/foo -> /v2/foo)
                b_v = VERSION_REGEX.search(b_path)
                t_v = VERSION_REGEX.search(t_path)
                if b_v and t_v and b_v.group(1) != t_v.group(1):
                    b_stripped = VERSION_REGEX.sub("/vX/", b_path)
                    t_stripped = VERSION_REGEX.sub("/vX/", t_path)
                    if b_stripped == t_stripped:
                        best_match = t_k
                        best_sim = 0.98
                        match_category = "versioned"
                        break

                # Check common handler or high string similarity
                sim = difflib.SequenceMatcher(None, b_path, t_path).ratio()
                if b_handler and t_handler and b_handler == t_handler:
                    sim = max(sim, 0.92)

                if sim > 0.70 and sim > best_sim:
                    best_sim = sim
                    best_match = t_k
                    # Distinguish moved vs renamed
                    b_prefix = "/".join(b_path.strip("/").split("/")[:-1])
                    t_prefix = "/".join(t_path.strip("/").split("/")[:-1])
                    if b_prefix != t_prefix:
                        match_category = "moved"
                    else:
                        match_category = "renamed"

            if best_match and best_sim >= 0.70:
                matched_base_keys.add(b_k)
                matched_target_keys.add(best_match)
                record = {
                    "method": b_method,
                    "base_path": b_path,
                    "target_path": best_match[1],
                    "similarity": round(best_sim, 3),
                    "base_id": base_map[b_k]["id"],
                    "target_id": target_map[best_match]["id"],
                    "category": match_category,
                }
                if match_category == "versioned":
                    versioned_routes.append(record)
                elif match_category == "moved":
                    moved_routes.append(record)
                else:
                    renamed_routes.append(record)

        # Remaining unmapped target keys are genuinely added
        for t_k in only_target:
            if t_k not in matched_target_keys:
                t_route = target_map[t_k]
                added_routes.append(t_route)
                if _is_nested_route(t_k[1]):
                    nested_routes.append(t_route)
                if _is_bulk_route(t_k[1]):
                    bulk_routes.append(t_route)

        # Remaining unmapped base keys are genuinely removed
        for b_k in only_base:
            if b_k not in matched_base_keys:
                removed_routes.append(base_map[b_k])

        # Behavioral comparison: Fetch findings linking base and target releases
        findings = self.db.fetchall(
            """SELECT * FROM findings 
               WHERE project_id = ? AND (release_id = ? OR release_id = ?)""",
            (base_rel["project_id"], target_release_id, base_release_id),
        )

        behavioral_diffs = []
        regressions_count = 0
        tightenings_count = 0
        refactorings_count = 0
        intentional_count = 0

        for f in findings:
            triage = f.get("triage_outcome", "REGRESSION")
            if triage == "REGRESSION":
                regressions_count += 1
                diff_type = "REGRESSION"
            elif triage == "SAFE_TIGHTENING":
                tightenings_count += 1
                diff_type = "SAFE_TIGHTENING"
            elif triage == "SAFE_REFACTORING":
                refactorings_count += 1
                diff_type = "SAFE_REFACTORING"
            else:
                intentional_count += 1
                diff_type = "INTENTIONAL_EVOLUTION"

            behavioral_diffs.append({
                "finding_id": f["id"],
                "finding_uid": f["finding_uid"],
                "title": f["title"],
                "severity": f["severity"],
                "original_route": f["original_route"],
                "regressed_route": f.get("regressed_route"),
                "effect_category": f["effect_category"],
                "diff_type": diff_type,
                "triage_outcome": f["triage_outcome"],
            })

        return {
            "base_release": {
                "id": base_rel["id"],
                "version": base_rel["version"],
                "tag": base_rel["tag"],
                "commit_hash": base_rel["commit_hash"],
                "role": base_rel["role"],
                "route_count": len(base_routes),
            },
            "target_release": {
                "id": target_rel["id"],
                "version": target_rel["version"],
                "tag": target_rel["tag"],
                "commit_hash": target_rel["commit_hash"],
                "role": target_rel["role"],
                "route_count": len(target_routes),
            },
            "structural_summary": {
                "total_base_routes": len(base_routes),
                "total_target_routes": len(target_routes),
                "net_change": len(target_routes) - len(base_routes),
                "added_count": len(added_routes),
                "removed_count": len(removed_routes),
                "modified_count": len(modified_routes),
                "renamed_count": len(renamed_routes),
                "moved_count": len(moved_routes),
                "versioned_count": len(versioned_routes),
                "nested_count": len(nested_routes),
                "bulk_count": len(bulk_routes),
            },
            "structural_details": {
                "added": added_routes,
                "removed": removed_routes,
                "modified": modified_routes,
                "renamed": renamed_routes,
                "moved": moved_routes,
                "versioned": versioned_routes,
                "nested": nested_routes,
                "bulk": bulk_routes,
            },
            "behavioral_summary": {
                "regressions": regressions_count,
                "safe_tightenings": tightenings_count,
                "safe_refactorings": refactorings_count,
                "intentional_evolutions": intentional_count,
                "total_divergences": len(behavioral_diffs),
            },
            "behavioral_details": behavioral_diffs,
        }


comparison_service = ComparisonService()

