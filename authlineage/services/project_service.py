"""Project, release, and route management services."""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional
from authlineage.security.audit import record_audit
from authlineage.storage.db import Database, _utcnow, db


class ProjectService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def list_projects(self) -> List[dict]:
        projects = self.db.fetchall("SELECT * FROM projects ORDER BY created_at DESC;")
        for p in projects:
            p["settings"] = json.loads(p.get("settings_json") or "{}")
            # compute counts
            rel_cnt = self.db.fetchone("SELECT COUNT(*) as c FROM releases WHERE project_id = ?;", (p["id"],))
            p["release_count"] = rel_cnt["c"] if rel_cnt else 0
            route_cnt = self.db.fetchone(
                "SELECT COUNT(r.id) as c FROM routes r JOIN releases rel ON r.release_id = rel.id WHERE rel.project_id = ?;",
                (p["id"],),
            )
            p["route_count"] = route_cnt["c"] if route_cnt else 0
            findings_cnt = self.db.fetchone("SELECT COUNT(*) as c FROM findings WHERE project_id = ?;", (p["id"],))
            p["findings_count"] = findings_cnt["c"] if findings_cnt else 0
        return projects

    def get_project(self, project_id: str) -> Optional[dict]:
        p = self.db.fetchone("SELECT * FROM projects WHERE id = ?;", (project_id,))
        if not p:
            return None
        p["settings"] = json.loads(p.get("settings_json") or "{}")
        p["releases"] = self.list_releases(project_id)
        return p

    def create_project(self, data: Dict[str, Any], operator: str = "user") -> dict:
        proj_id = f"proj-{uuid.uuid4().hex[:8]}"
        now = _utcnow()
        name = data.get("name", "").strip()
        base_slug = (data.get("slug") or name.lower().replace(" ", "-"))[:28]
        slug = base_slug
        existing = self.db.fetchone("SELECT id FROM projects WHERE slug = ?", (slug,))
        if existing:
            slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
        framework = data.get("framework", "flask").lower()
        desc = data.get("description", "")
        repo_url = data.get("repo_url", "")
        settings = data.get("settings", {})
        env_type = data.get("environment_type", "local_dev")
        target_url = data.get("target_url", "")
        auth_config = data.get("auth_config", {})

        conn = self.db.get_connection()
        with conn:
            conn.execute(
                """INSERT INTO projects (id, name, slug, description, framework, repo_url, settings_json, environment_type, target_url, auth_config_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (proj_id, name, slug, desc, framework, repo_url, json.dumps(settings), env_type, target_url, json.dumps(auth_config), now, now),
            )
        record_audit(operator, "create_project", "project", proj_id, {"name": name, "framework": framework}, self.db)
        return self.get_project(proj_id)

    def update_project(self, project_id: str, data: Dict[str, Any], operator: str = "user") -> Optional[dict]:
        p = self.get_project(project_id)
        if not p:
            return None
        now = _utcnow()
        name = data.get("name", p["name"])
        desc = data.get("description", p.get("description", ""))
        repo_url = data.get("repo_url", p.get("repo_url", ""))
        settings = data.get("settings", p.get("settings", {}))
        env_type = data.get("environment_type", p.get("environment_type", "local_dev"))
        target_url = data.get("target_url", p.get("target_url", ""))
        auth_config_json = json.dumps(data["auth_config"]) if "auth_config" in data else p.get("auth_config_json", "{}")

        conn = self.db.get_connection()
        with conn:
            conn.execute(
                """UPDATE projects SET name = ?, description = ?, repo_url = ?, settings_json = ?, environment_type = ?, target_url = ?, auth_config_json = ?, updated_at = ?
                   WHERE id = ?""",
                (name, desc, repo_url, json.dumps(settings), env_type, target_url, auth_config_json, now, project_id),
            )
        record_audit(operator, "update_project", "project", project_id, data, self.db)
        return self.get_project(project_id)

    def delete_project(self, project_id: str, operator: str = "user") -> bool:
        p = self.get_project(project_id)
        if not p:
            return False
        conn = self.db.get_connection()
        with conn:
            conn.execute("DELETE FROM projects WHERE id = ?;", (project_id,))
        record_audit(operator, "delete_project", "project", project_id, {"deleted_name": p["name"]}, self.db)
        return True

    def list_releases(self, project_id: str) -> List[dict]:
        releases = self.db.fetchall("SELECT * FROM releases WHERE project_id = ? ORDER BY created_at ASC;", (project_id,))
        for r in releases:
            r["config"] = json.loads(r.get("config_json") or "{}")
            route_cnt = self.db.fetchone("SELECT COUNT(*) as c FROM routes WHERE release_id = ?;", (r["id"],))
            r["route_count"] = route_cnt["c"] if route_cnt else 0
        return releases

    def get_release(self, release_id: str) -> Optional[dict]:
        r = self.db.fetchone("SELECT * FROM releases WHERE id = ?;", (release_id,))
        if not r:
            return None
        r["config"] = json.loads(r.get("config_json") or "{}")
        r["routes"] = self.list_routes(release_id=release_id)
        return r

    def create_release(self, project_id: str, data: Dict[str, Any], operator: str = "user") -> dict:
        rel_id = f"rel-{uuid.uuid4().hex[:8]}"
        now = _utcnow()
        version = data.get("version", "").strip()
        tag = data.get("tag") or f"v{version}"
        commit_hash = data.get("commit_hash", "")
        role = data.get("role", "later")
        config = data.get("config", {})

        conn = self.db.get_connection()
        with conn:
            conn.execute(
                """INSERT INTO releases (id, project_id, version, tag, commit_hash, role, status, config_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rel_id, project_id, version, tag, commit_hash, role, "ready", json.dumps(config), now),
            )
        record_audit(operator, "create_release", "release", rel_id, {"version": version, "role": role}, self.db)
        return self.get_release(rel_id)

    def list_routes(
        self,
        project_id: Optional[str] = None,
        release_id: Optional[str] = None,
        method: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[dict]:
        query = """SELECT r.*, rel.version as release_version, rel.role as release_role, p.name as project_name, p.framework
                   FROM routes r
                   JOIN releases rel ON r.release_id = rel.id
                   JOIN projects p ON rel.project_id = p.id
                   WHERE 1=1"""
        params = []
        if project_id:
            query += " AND p.id = ?"
            params.append(project_id)
        if release_id:
            query += " AND rel.id = ?"
            params.append(release_id)
        if method:
            query += " AND r.method = ?"
            params.append(method.upper())
        if search:
            query += " AND (r.path_template LIKE ? OR r.handler LIKE ?)"
            params.append(f"%{search}%")
            params.append(f"%{search}%")

        query += " ORDER BY r.path_template ASC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = self.db.fetchall(query, tuple(params))
        for row in rows:
            row["param_roles"] = json.loads(row.get("param_roles_json") or "{}")
            row["raw"] = json.loads(row.get("raw_json") or "{}")
        return rows


project_service = ProjectService()

