"""Role-Based Access Control (RBAC) & Enterprise Permission Scoping for AuthLineage.

Defines the 5-tier enterprise workspace role hierarchy (VIEWER, DEVELOPER,
SECURITY_ANALYST, ADMIN, OWNER), permission taxonomies, and cross-workspace
boundary verification.
"""
from __future__ import annotations

from enum import Enum
from typing import Dict, List, Set


class WorkspaceRole(str, Enum):
    """5-Tier Enterprise Workspace Role Hierarchy."""
    VIEWER = "VIEWER"
    DEVELOPER = "DEVELOPER"
    SECURITY_ANALYST = "SECURITY_ANALYST"
    ADMIN = "ADMIN"
    OWNER = "OWNER"

    @classmethod
    def from_str(cls, role_name: str) -> WorkspaceRole:
        norm = (role_name or "").upper().strip()
        if norm == "ENGINEER":
            return cls.DEVELOPER
        for member in cls:
            if member.value == norm:
                return member
        return cls.VIEWER


ROLE_LEVELS: Dict[str, int] = {
    "VIEWER": 1,
    "DEVELOPER": 2,
    "ENGINEER": 2,          # Legacy compatibility
    "SECURITY_ANALYST": 3,
    "ADMIN": 4,
    "OWNER": 5,
}


class Permission(str, Enum):
    """Discrete granular permissions within AuthLineage workspaces."""
    # Viewer
    VIEW_FINDINGS = "view_findings"
    VIEW_REPORTS = "view_reports"
    VIEW_GRAPH = "view_graph"
    VIEW_TIMELINE = "view_timeline"

    # Developer
    VIEW_ROUTES = "view_routes"
    TRIGGER_PROBE = "trigger_probe"
    VIEW_CODE_LOCATIONS = "view_code_locations"

    # Security Analyst
    RUN_ANALYSIS = "run_analysis"
    TRIAGE_FINDING = "triage_finding"
    WRITE_NOTES = "write_notes"
    MANAGE_SCENARIOS = "manage_scenarios"
    MANAGE_MONITORS = "manage_monitors"
    LINK_FINDINGS = "link_findings"

    # Admin
    MANAGE_PROJECTS = "manage_projects"
    MANAGE_RELEASES = "manage_releases"
    MANAGE_MEMBERS = "manage_members"
    MANAGE_INTEGRATIONS = "manage_integrations"
    MANAGE_API_KEYS = "manage_api_keys"
    TRIGGER_BACKUP = "trigger_backup"
    MANAGE_JOBS = "manage_jobs"

    # Owner
    DELETE_WORKSPACE = "delete_workspace"
    TRANSFER_OWNERSHIP = "transfer_ownership"
    MANAGE_WORKSPACE_SETTINGS = "manage_workspace_settings"


# Map permission to the minimum role required
PERMISSION_ROLE_MAP: Dict[Permission, str] = {
    Permission.VIEW_FINDINGS: "VIEWER",
    Permission.VIEW_REPORTS: "VIEWER",
    Permission.VIEW_GRAPH: "VIEWER",
    Permission.VIEW_TIMELINE: "VIEWER",

    Permission.VIEW_ROUTES: "DEVELOPER",
    Permission.TRIGGER_PROBE: "DEVELOPER",
    Permission.VIEW_CODE_LOCATIONS: "DEVELOPER",

    Permission.RUN_ANALYSIS: "SECURITY_ANALYST",
    Permission.TRIAGE_FINDING: "SECURITY_ANALYST",
    Permission.WRITE_NOTES: "SECURITY_ANALYST",
    Permission.MANAGE_SCENARIOS: "SECURITY_ANALYST",
    Permission.MANAGE_MONITORS: "SECURITY_ANALYST",
    Permission.LINK_FINDINGS: "SECURITY_ANALYST",

    Permission.MANAGE_PROJECTS: "ADMIN",
    Permission.MANAGE_RELEASES: "ADMIN",
    Permission.MANAGE_MEMBERS: "ADMIN",
    Permission.MANAGE_INTEGRATIONS: "ADMIN",
    Permission.MANAGE_API_KEYS: "ADMIN",
    Permission.TRIGGER_BACKUP: "ADMIN",
    Permission.MANAGE_JOBS: "ADMIN",

    Permission.DELETE_WORKSPACE: "OWNER",
    Permission.TRANSFER_OWNERSHIP: "OWNER",
    Permission.MANAGE_WORKSPACE_SETTINGS: "OWNER",
}


def check_role_has_permission(role: str, permission: Permission) -> bool:
    """Evaluate whether role meets or exceeds the required level for a permission."""
    user_level = ROLE_LEVELS.get(role.upper(), 0)
    required_role = PERMISSION_ROLE_MAP.get(permission, "ADMIN")
    required_level = ROLE_LEVELS.get(required_role, 99)
    return user_level >= required_level


def check_role_meets_min(user_role: str, min_role: str) -> bool:
    """Evaluate whether user role level >= min_role level."""
    user_level = ROLE_LEVELS.get(user_role.upper(), 0)
    required_level = ROLE_LEVELS.get(min_role.upper(), 99)
    return user_level >= required_level


def get_permissions_for_role(role: str) -> List[str]:
    """Return all permissions granted to a given role."""
    user_level = ROLE_LEVELS.get(role.upper(), 0)
    granted: List[str] = []
    for perm, req_role in PERMISSION_ROLE_MAP.items():
        req_level = ROLE_LEVELS.get(req_role, 99)
        if user_level >= req_level:
            granted.append(perm.value)
    return sorted(granted)
