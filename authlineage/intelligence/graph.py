"""Authorization Relationship Graph for AuthLineage.

Models, traverses, and queries the complex web of relationships across:
- Projects (Applications)
- Releases
- Routes
- Resources
- Principals
- Tenants
- Policies / Guards
- Findings
- Evidence items
- Commits / Revisions

Distinguishes verified edges (backed by direct DB relationships/foreign keys/evidence)
from inferred edges (backed by semantic equivalence, heuristic resource extraction,
or policy similarity).
"""
from __future__ import annotations

import collections
import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from authlineage.storage.db import Database, db


class NodeType(str, Enum):
    PROJECT = "project"
    RELEASE = "release"
    ROUTE = "route"
    RESOURCE = "resource"
    PRINCIPAL = "principal"
    TENANT = "tenant"
    POLICY = "policy"
    FINDING = "finding"
    EVIDENCE = "evidence"
    COMMIT = "commit"


class EdgeType(str, Enum):
    VERIFIED = "verified"
    INFERRED = "inferred"


@dataclass
class GraphNode:
    id: str
    type: str  # NodeType
    label: str
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphEdge:
    id: str
    source: str
    target: str
    type: str  # EdgeType (verified / inferred)
    relation: str  # e.g., 'contains', 'protects', 'targets', 'violates', 'evidenced_by'
    properties: Dict[str, Any] = field(default_factory=dict)


def _extract_resource_name(path_template: str) -> str:
    clean = path_template.strip("/").split("?")[0]
    segments = clean.split("/")
    filtered = [s for s in segments if not s.startswith("v") or not s[1:].isdigit()]
    filtered = [s for s in filtered if s not in ("api", "app", "rest", "internal", "public")]
    for seg in filtered:
        if not (seg.startswith("{") or seg.startswith(":") or seg.isdigit()):
            return seg.lower()
    return "root"


class AuthorizationGraph:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: Dict[str, GraphEdge] = {}
        self.adjacency: Dict[str, List[str]] = collections.defaultdict(list)

    def add_node(self, node: GraphNode) -> None:
        self.nodes[node.id] = node

    def add_edge(self, edge: GraphEdge) -> None:
        self.edges[edge.id] = edge
        if edge.target not in self.adjacency[edge.source]:
            self.adjacency[edge.source].append(edge.target)
        if edge.source not in self.adjacency[edge.target]:
            self.adjacency[edge.target].append(edge.source)

    def build_project_graph(
        self,
        project_id: str,
        release_ids: Optional[List[str]] = None,
        max_depth: Optional[int] = None,
        node_types: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        """Construct the full authorization relationship graph for a project."""
        project = self.db.fetchone("SELECT * FROM projects WHERE id = ?", (project_id,))
        if not project:
            return {"nodes": [], "edges": [], "metrics": {}}

        # 1. Project node
        proj_node_id = f"proj:{project['id']}"
        self.add_node(GraphNode(
            id=proj_node_id,
            type=NodeType.PROJECT.value,
            label=project.get("name") or project.get("slug") or "Project",
            properties={"id": project["id"], "slug": project.get("slug")},
        ))

        # 2. Releases
        if release_ids:
            placeholders = ",".join("?" for _ in release_ids)
            releases = self.db.fetchall(
                f"SELECT * FROM releases WHERE id IN ({placeholders}) AND project_id = ? ORDER BY created_at ASC",
                tuple(release_ids) + (project_id,),
            )
        else:
            releases = self.db.fetchall(
                "SELECT * FROM releases WHERE project_id = ? ORDER BY created_at ASC",
                (project_id,),
            )

        active_release_ids = [r["id"] for r in releases]
        for r in releases:
            rel_node_id = f"rel:{r['id']}"
            self.add_node(GraphNode(
                id=rel_node_id,
                type=NodeType.RELEASE.value,
                label=f"Release {r.get('version') or r['id'][:8]}",
                properties={"id": r["id"], "version": r.get("version"), "commit": r.get("commit_hash")},
            ))
            # Edge: Project -> Release (Verified)
            self.add_edge(GraphEdge(
                id=f"edge:{proj_node_id}->{rel_node_id}",
                source=proj_node_id,
                target=rel_node_id,
                type=EdgeType.VERIFIED.value,
                relation="has_release",
            ))

            # Commit node if commit hash present
            if r.get("commit_hash"):
                commit_node_id = f"commit:{r['commit_hash'][:10]}"
                self.add_node(GraphNode(
                    id=commit_node_id,
                    type=NodeType.COMMIT.value,
                    label=f"Commit {r['commit_hash'][:7]}",
                    properties={"commit_hash": r["commit_hash"], "release_id": r["id"]},
                ))
                self.add_edge(GraphEdge(
                    id=f"edge:{rel_node_id}->{commit_node_id}",
                    source=rel_node_id,
                    target=commit_node_id,
                    type=EdgeType.VERIFIED.value,
                    relation="built_from_commit",
                ))

        if not active_release_ids:
            return self.to_dict(node_types=node_types)

        # 3. Routes
        rel_placeholders = ",".join("?" for _ in active_release_ids)
        routes = self.db.fetchall(
            f"SELECT * FROM routes WHERE release_id IN ({rel_placeholders})",
            tuple(active_release_ids),
        )

        resources_seen: Set[str] = set()

        for rt in routes:
            rt_node_id = f"route:{rt['id']}"
            method = rt.get("method", "GET").upper()
            path = rt.get("path_template", "/")
            self.add_node(GraphNode(
                id=rt_node_id,
                type=NodeType.ROUTE.value,
                label=f"{method} {path}",
                properties={
                    "id": rt["id"],
                    "method": method,
                    "path_template": path,
                    "handler": rt.get("handler"),
                    "release_id": rt.get("release_id"),
                },
            ))

            # Edge: Release -> Route (Verified)
            rel_node_id = f"rel:{rt['release_id']}"
            if rel_node_id in self.nodes:
                self.add_edge(GraphEdge(
                    id=f"edge:{rel_node_id}->{rt_node_id}",
                    source=rel_node_id,
                    target=rt_node_id,
                    type=EdgeType.VERIFIED.value,
                    relation="declares_route",
                ))

            # Resource extraction & node
            res_token = _extract_resource_name(path)
            res_node_id = f"resource:{res_token}"
            if res_token not in resources_seen:
                resources_seen.add(res_token)
                self.add_node(GraphNode(
                    id=res_node_id,
                    type=NodeType.RESOURCE.value,
                    label=f"Resource: {res_token}",
                    properties={"name": res_token},
                ))
                # Project -> Resource (Inferred)
                self.add_edge(GraphEdge(
                    id=f"edge:{proj_node_id}->{res_node_id}",
                    source=proj_node_id,
                    target=res_node_id,
                    type=EdgeType.INFERRED.value,
                    relation="manages_resource",
                ))

            # Route -> Resource (Inferred)
            self.add_edge(GraphEdge(
                id=f"edge:{rt_node_id}->{res_node_id}",
                source=rt_node_id,
                target=res_node_id,
                type=EdgeType.INFERRED.value,
                relation="operates_on_resource",
            ))

            # Policies / Guards (if present on route)
            route_guards = rt.get("guards") or rt.get("auth_policy")
            if route_guards:
                policy_node_id = f"policy:{rt['id']}"
                self.add_node(GraphNode(
                    id=policy_node_id,
                    type=NodeType.POLICY.value,
                    label=f"Policy ({str(route_guards)[:20]})",
                    properties={"rule": str(route_guards), "route_id": rt["id"]},
                ))
                self.add_edge(GraphEdge(
                    id=f"edge:{rt_node_id}->{policy_node_id}",
                    source=rt_node_id,
                    target=policy_node_id,
                    type=EdgeType.VERIFIED.value,
                    relation="enforces_policy",
                ))

        # 4. Findings
        findings = self.db.fetchall(
            f"SELECT * FROM findings WHERE project_id = ? ORDER BY created_at DESC",
            (project_id,),
        )

        for f in findings:
            find_node_id = f"finding:{f['id']}"
            triage = f.get("triage_outcome") or f.get("triage_status") or f.get("severity") or "FINDING"
            route_target = f.get("original_route") or f.get("regressed_route") or f.get("path_template") or ""
            method = f.get("method") or (route_target.split(" ")[0] if " " in route_target else "GET")
            path_tmpl = f.get("path_template") or (route_target.split(" ")[1] if " " in route_target else route_target)

            self.add_node(GraphNode(
                id=find_node_id,
                type=NodeType.FINDING.value,
                label=f"[{triage}] {method} {path_tmpl}".strip(),
                properties={
                    "id": f["id"],
                    "severity": f.get("severity"),
                    "triage_outcome": triage,
                    "triage_status": triage,
                    "category": f.get("category"),
                    "method": method,
                    "path_template": path_tmpl,
                    "analysis_id": f.get("analysis_id"),
                },
            ))

            # Edge: Finding -> Route (Verified if route_id exists or path matches)
            if f.get("route_id"):
                rt_node_id = f"route:{f['route_id']}"
                if rt_node_id in self.nodes:
                    self.add_edge(GraphEdge(
                        id=f"edge:{find_node_id}->{rt_node_id}",
                        source=find_node_id,
                        target=rt_node_id,
                        type=EdgeType.VERIFIED.value,
                        relation="affects_route",
                    ))
            elif path_tmpl:
                # Inferred matching to route
                for r_id, node in self.nodes.items():
                    if node.type == NodeType.ROUTE.value and node.properties.get("path_template") == path_tmpl:
                        self.add_edge(GraphEdge(
                            id=f"edge:{find_node_id}->{r_id}",
                            source=find_node_id,
                            target=r_id,
                            type=EdgeType.INFERRED.value,
                            relation="affects_route",
                        ))
                        break

            # Edge: Release -> Finding
            rel_fk = f.get("release_id") or f.get("candidate_release_id")
            if rel_fk:
                rel_node_id = f"rel:{rel_fk}"
                if rel_node_id in self.nodes:
                    self.add_edge(GraphEdge(
                        id=f"edge:{rel_node_id}->{find_node_id}",
                        source=rel_node_id,
                        target=find_node_id,
                        type=EdgeType.VERIFIED.value,
                        relation="introduced_in",
                    ))

        # 5. Evidence
        finding_ids = [f["id"] for f in findings]
        if finding_ids:
            # Check separate evidence table if it exists
            evidence_rows = []
            try:
                find_placeholders = ",".join("?" for _ in finding_ids)
                evidence_rows = self.db.fetchall(
                    f"SELECT * FROM evidence WHERE finding_id IN ({find_placeholders})",
                    tuple(finding_ids),
                )
            except Exception:
                evidence_rows = []

            for ev in evidence_rows:
                ev_node_id = f"evidence:{ev['id']}"
                self.add_node(GraphNode(
                    id=ev_node_id,
                    type=NodeType.EVIDENCE.value,
                    label=f"Evidence: {ev.get('type') or 'probe'}",
                    properties={
                        "id": ev["id"],
                        "finding_id": ev.get("finding_id"),
                        "type": ev.get("type"),
                        "principal_id": ev.get("principal_id"),
                    },
                ))
                # Finding -> Evidence (Verified)
                find_node_id = f"finding:{ev['finding_id']}"
                if find_node_id in self.nodes:
                    self.add_edge(GraphEdge(
                        id=f"edge:{find_node_id}->{ev_node_id}",
                        source=find_node_id,
                        target=ev_node_id,
                        type=EdgeType.VERIFIED.value,
                        relation="supported_by_evidence",
                    ))

                # Principal node from evidence if present
                if ev.get("principal_id"):
                    princ_node_id = f"principal:{ev['principal_id']}"
                    if princ_node_id not in self.nodes:
                        self.add_node(GraphNode(
                            id=princ_node_id,
                            type=NodeType.PRINCIPAL.value,
                            label=f"Principal: {ev['principal_id']}",
                            properties={"id": ev["principal_id"]},
                        ))
                    self.add_edge(GraphEdge(
                        id=f"edge:{ev_node_id}->{princ_node_id}",
                        source=ev_node_id,
                        target=princ_node_id,
                        type=EdgeType.VERIFIED.value,
                        relation="executed_by_principal",
                    ))

            # Also inspect evidence_json from findings if evidence table had no items
            if not evidence_rows:
                for f in findings:
                    raw_ev = f.get("evidence_json")
                    if raw_ev:
                        if isinstance(raw_ev, str):
                            try:
                                raw_ev = json.loads(raw_ev)
                            except Exception:
                                raw_ev = {}
                        if isinstance(raw_ev, dict) and raw_ev:
                            ev_node_id = f"evidence:{f['id']}-json"
                            self.add_node(GraphNode(
                                id=ev_node_id,
                                type=NodeType.EVIDENCE.value,
                                label=f"Evidence: {raw_ev.get('type') or 'triage_evidence'}",
                                properties={"finding_id": f["id"], "details": raw_ev},
                            ))
                            self.add_edge(GraphEdge(
                                id=f"edge:finding:{f['id']}->{ev_node_id}",
                                source=f"finding:{f['id']}",
                                target=ev_node_id,
                                type=EdgeType.VERIFIED.value,
                                relation="supported_by_evidence",
                            ))
                            princ = raw_ev.get("principal_id") or raw_ev.get("principal")
                            if princ:
                                princ_node_id = f"principal:{princ}"
                                if princ_node_id not in self.nodes:
                                    self.add_node(GraphNode(
                                        id=princ_node_id,
                                        type=NodeType.PRINCIPAL.value,
                                        label=f"Principal: {princ}",
                                        properties={"id": princ},
                                    ))
                                self.add_edge(GraphEdge(
                                    id=f"edge:{ev_node_id}->{princ_node_id}",
                                    source=ev_node_id,
                                    target=princ_node_id,
                                    type=EdgeType.VERIFIED.value,
                                    relation="executed_by_principal",
                                ))

        # 6. Finding Links (from finding_links table if any)
        try:
            links = self.db.fetchall("SELECT * FROM finding_links")
            for lk in links:
                src_id = f"finding:{lk['source_finding_id']}"
                tgt_id = f"finding:{lk['target_finding_id']}"
                rel_type = lk.get("relationship_type") or lk.get("link_type") or "RELATED"
                if src_id in self.nodes and tgt_id in self.nodes:
                    self.add_edge(GraphEdge(
                        id=f"edge:{src_id}->{tgt_id}:{rel_type}",
                        source=src_id,
                        target=tgt_id,
                        type=EdgeType.VERIFIED.value,
                        relation=rel_type.lower(),
                        properties={"created_by": lk.get("created_by")},
                    ))
        except Exception:
            pass

        return self.to_dict(node_types=node_types)

    def get_subgraph(
        self,
        center_node_id: str,
        max_depth: int = 2,
        node_types: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        """Extract a breadth-first subgraph neighborhood around a central node."""
        if center_node_id not in self.nodes:
            return {"nodes": [], "edges": [], "metrics": {}}

        visited: Set[str] = {center_node_id}
        queue = collections.deque([(center_node_id, 0)])

        while queue:
            curr_id, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for neighbor in self.adjacency.get(curr_id, []):
                if neighbor not in visited:
                    # Filter by node type if requested
                    n = self.nodes.get(neighbor)
                    if not node_types or (n and n.type in node_types):
                        visited.add(neighbor)
                        queue.append((neighbor, depth + 1))

        # Extract nodes and connecting edges
        sub_nodes = [
            asdict(self.nodes[nid]) for nid in visited if nid in self.nodes
        ]
        sub_edges = [
            asdict(edge) for edge in self.edges.values()
            if edge.source in visited and edge.target in visited
        ]

        return {
            "center": center_node_id,
            "max_depth": max_depth,
            "nodes": sub_nodes,
            "edges": sub_edges,
            "metrics": {
                "node_count": len(sub_nodes),
                "edge_count": len(sub_edges),
            },
        }

    def to_dict(self, node_types: Optional[Set[str]] = None) -> Dict[str, Any]:
        """Convert graph to JSON-serializable dictionary."""
        filtered_node_ids = set()
        nodes_list = []
        for nid, node in self.nodes.items():
            if not node_types or node.type in node_types:
                filtered_node_ids.add(nid)
                nodes_list.append(asdict(node))

        edges_list = []
        for edge in self.edges.values():
            if edge.source in filtered_node_ids and edge.target in filtered_node_ids:
                edges_list.append(asdict(edge))

        # Calculate metrics
        node_count = len(nodes_list)
        edge_count = len(edges_list)
        density = (2 * edge_count / (node_count * (node_count - 1))) if node_count > 1 else 0.0

        return {
            "nodes": nodes_list,
            "edges": edges_list,
            "metrics": {
                "node_count": node_count,
                "edge_count": edge_count,
                "density": round(density, 4),
                "verified_edges": sum(1 for e in edges_list if e["type"] == EdgeType.VERIFIED.value),
                "inferred_edges": sum(1 for e in edges_list if e["type"] == EdgeType.INFERRED.value),
            },
        }
