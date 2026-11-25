"""Principal and Permission Management Service for AuthLineage.

Manages test principals across various access control personas:
- anonymous: Unauthenticated requests
- authenticated_user: Standard registered identity
- resource_owner: Identity that owns the target object
- other_tenant_user: Valid identity belonging to a different tenant
- admin: Elevated privileged identity
- custom_role: Bespoke user-defined role and permissions

Enforces strict secret masking, credential redaction (HMAC-based hash references),
and tenant context isolation.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from typing import Any, Dict, List, Optional
from authlineage.security.guard import mask_sensitive_data, sanitize_evidence_dict
from authlineage.storage.db import Database, _utcnow, db

ALLOWED_ROLES = {
    "anonymous",
    "authenticated_user",
    "resource_owner",
    "other_tenant_user",
    "admin",
    "custom_role",
}

HMAC_SALT = b"authlineage-secret-masking-salt-v1"


def _mask_credentials(creds: Dict[str, Any]) -> Dict[str, Any]:
    """Mask credential secrets, returning non-reversible HMAC reference fingerprints."""
    if not isinstance(creds, dict):
        return {}
    masked = {}
    for k, v in creds.items():
        if isinstance(v, str) and v:
            h = hmac.new(HMAC_SALT, v.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
            masked[k] = f"[MASKED_HMAC_{h}]"
        elif isinstance(v, dict):
            masked[k] = _mask_credentials(v)
        else:
            masked[k] = "[MASKED]"
    return masked


class PrincipalService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def create_principal(self, project_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new test principal for a project."""
        name = data.get("name", "").strip()
        role = data.get("role", "authenticated_user").strip().lower()
        principal_type = data.get("principal_type", role).strip()
        tenant_id = data.get("tenant_id")
        permissions = data.get("permissions", [])
        identity = data.get("identity", {})
        credentials = data.get("credentials", {})

        if not name:
            raise ValueError("Principal name is required.")
        if role not in ALLOWED_ROLES:
            raise ValueError(f"Invalid principal role '{role}'. Allowed roles: {sorted(list(ALLOWED_ROLES))}")

        principal_id = f"princ-{uuid.uuid4().hex[:12]}"
        now = _utcnow()

        self.db.execute(
            """INSERT INTO principals (
                id, project_id, name, role, principal_type,
                identity_json, credentials_secret_json, permissions_json,
                tenant_id, is_active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                principal_id,
                project_id,
                name,
                role,
                principal_type,
                json.dumps(identity),
                json.dumps(credentials),
                json.dumps(permissions),
                tenant_id,
                1 if data.get("is_active", True) else 0,
                now,
                now,
            ),
        )
        self.db.commit()

        # Record timeline event
        try:
            from authlineage.services.timeline_service import timeline_service
            timeline_service.record_event(
                project_id=project_id,
                event_type="principal_created",
                title=f"Principal '{name}' Registered",
                description=f"Created {role} principal with tenant ID '{tenant_id or 'default'}'",
                severity="INFO",
                actor=data.get("actor", "system"),
                metadata={"principal_id": principal_id, "role": role},
            )
        except Exception:
            pass

        return self.get_principal(principal_id, include_secrets=False)

    def get_principal(self, principal_id: str, include_secrets: bool = False) -> Optional[Dict[str, Any]]:
        """Retrieve a principal by ID, with optional credential unmasking."""
        row = self.db.fetchone("SELECT * FROM principals WHERE id = ?", (principal_id,))
        if not row:
            return None
        return self._format_principal(row, include_secrets=include_secrets)

    def list_principals(self, project_id: str, include_secrets: bool = False) -> List[Dict[str, Any]]:
        """List all test principals configured for a project."""
        rows = self.db.fetchall(
            "SELECT * FROM principals WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        )
        return [self._format_principal(r, include_secrets=include_secrets) for r in rows]

    def update_principal(self, principal_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing principal."""
        existing = self.db.fetchone("SELECT * FROM principals WHERE id = ?", (principal_id,))
        if not existing:
            raise ValueError(f"Principal {principal_id} not found.")

        name = data.get("name", existing["name"]).strip()
        role = data.get("role", existing["role"]).strip().lower()
        if role not in ALLOWED_ROLES:
            raise ValueError(f"Invalid principal role '{role}'. Allowed roles: {sorted(list(ALLOWED_ROLES))}")

        principal_type = data.get("principal_type", existing["principal_type"]).strip()
        tenant_id = data.get("tenant_id", existing["tenant_id"])
        is_active = 1 if data.get("is_active", existing["is_active"]) else 0

        identity_json = json.dumps(data["identity"]) if "identity" in data else existing["identity_json"]
        permissions_json = json.dumps(data["permissions"]) if "permissions" in data else existing["permissions_json"]
        
        # If new credentials provided, update credentials_secret_json; otherwise keep existing
        if "credentials" in data:
            credentials_secret_json = json.dumps(data["credentials"])
        else:
            credentials_secret_json = existing["credentials_secret_json"]

        now = _utcnow()
        self.db.execute(
            """UPDATE principals SET
                name = ?, role = ?, principal_type = ?,
                identity_json = ?, credentials_secret_json = ?, permissions_json = ?,
                tenant_id = ?, is_active = ?, updated_at = ?
            WHERE id = ?""",
            (
                name,
                role,
                principal_type,
                identity_json,
                credentials_secret_json,
                permissions_json,
                tenant_id,
                is_active,
                now,
                principal_id,
            ),
        )
        self.db.commit()
        return self.get_principal(principal_id, include_secrets=False)

    def delete_principal(self, principal_id: str) -> bool:
        """Delete a principal."""
        row = self.db.fetchone("SELECT * FROM principals WHERE id = ?", (principal_id,))
        if not row:
            return False
        self.db.execute("DELETE FROM principals WHERE id = ?", (principal_id,))
        self.db.commit()
        return True

    def validate_principal(self, principal_id: str) -> Dict[str, Any]:
        """Validate principal configuration and verify that auth headers can be synthesized."""
        princ = self.get_principal(principal_id, include_secrets=True)
        if not princ:
            raise ValueError(f"Principal {principal_id} not found.")

        role = princ["role"]
        creds = princ.get("credentials", {})
        validation_status = "VALID"
        messages = []

        if role == "anonymous":
            messages.append("Anonymous identity verified: no credentials or auth headers required.")
            headers = {}
        elif "token" in creds:
            token = creds["token"]
            headers = {"Authorization": f"Bearer {token}"}
            messages.append("Bearer token present and configured.")
        elif "api_key" in creds:
            headers = {"X-API-Key": creds["api_key"]}
            messages.append("API key configured.")
        elif "username" in creds and "password" in creds:
            headers = {"Authorization": "Basic [CONFIGURED]"}
            messages.append("Basic authentication credentials configured.")
        elif "session_cookie" in creds:
            headers = {"Cookie": f"session={creds['session_cookie']}"}
            messages.append("Session cookie configured.")
        else:
            if role != "anonymous":
                validation_status = "WARNING"
                messages.append(f"No explicit credentials provided for role '{role}'. Synthetic fallback headers will be applied.")
            headers = {"X-Principal-Role": role}

        return {
            "principal_id": principal_id,
            "name": princ["name"],
            "role": princ["role"],
            "status": validation_status,
            "has_tenant_isolation": bool(princ.get("tenant_id")),
            "tenant_id": princ.get("tenant_id"),
            "permission_count": len(princ.get("permissions", [])),
            "headers_preview": {k: mask_sensitive_data(str(v)) for k, v in headers.items()},
            "messages": messages,
            "validated_at": _utcnow(),
        }

    def _format_principal(self, row: Any, include_secrets: bool = False) -> Dict[str, Any]:
        """Format database row into dictionary with credential masking."""
        d = dict(row)
        try:
            identity = json.loads(d.get("identity_json") or "{}")
        except Exception:
            identity = {}
        try:
            permissions = json.loads(d.get("permissions_json") or "[]")
        except Exception:
            permissions = []
        try:
            creds = json.loads(d.get("credentials_secret_json") or "{}")
        except Exception:
            creds = {}

        output = {
            "id": d["id"],
            "project_id": d["project_id"],
            "name": d["name"],
            "role": d["role"],
            "principal_type": d["principal_type"],
            "identity": identity,
            "permissions": permissions,
            "tenant_id": d["tenant_id"],
            "is_active": bool(d["is_active"]),
            "created_at": d["created_at"],
            "updated_at": d["updated_at"],
        }

        if include_secrets:
            output["credentials"] = creds
        else:
            output["credentials"] = _mask_credentials(creds)
            output["has_credentials"] = bool(creds)

        return output


principal_service = PrincipalService()

