"""Authentication, Authorization, Workspace Isolation & Security Middleware for AuthLineage.

Provides enterprise multi-user authentication, PBKDF2-HMAC-SHA256 password hashing,
session lifecycle management, 5-tier RBAC, API key management, workspace tenancy,
CSRF defenses, sliding-window rate limiting, and defense-in-depth HTTP security headers.
"""
from __future__ import annotations

import functools
import hashlib
import hmac
import os
import re
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from flask import g, jsonify, request, Response

from authlineage.config import config
from authlineage.security.rbac import (
    Permission,
    ROLE_LEVELS,
    check_role_has_permission,
    check_role_meets_min,
)
from authlineage.storage.db import db, _utcnow

ROLE_HIERARCHY = ROLE_LEVELS

API_KEY_PREFIX = "al_live_"
SESSION_TOKEN_PREFIX = "al_sess_"


@dataclass(frozen=True)
class UserContext:
    """Authenticated or Development context for the active request."""
    user_id: str
    email: str
    role: str
    workspace_id: str
    is_authenticated: bool = True
    session_id: Optional[str] = None
    csrf_token: Optional[str] = None

    def has_role(self, required_role: str) -> bool:
        return check_role_meets_min(self.role, required_role)

    def has_permission(self, permission: Permission) -> bool:
        return check_role_has_permission(self.role, permission)


# ==============================================================================
# 1. Cryptographic Password Hashing & Validation
# ==============================================================================

def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256 with random salt (350,000 iterations)."""
    salt = secrets.token_hex(16)
    iterations = 350_000
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    return f"pbkdf2:sha256:{iterations}${salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password against PBKDF2 formatted hash using constant-time comparison."""
    if not stored_hash or not password:
        return False
    try:
        scheme, salt, hash_hex = stored_hash.split("$")
        parts = scheme.split(":")
        iterations = int(parts[2]) if len(parts) >= 3 else 350_000
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        return hmac.compare_digest(candidate.hex(), hash_hex)
    except Exception:
        return False


def validate_password_strength(password: str) -> Tuple[bool, Optional[str]]:
    """Validate enterprise password complexity policy.
    Requirements:
    - Minimum 10 characters
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 digit
    - At least 1 special character
    """
    if len(password) < 10:
        return False, "Password must be at least 10 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\",.<>?/\\|]", password):
        return False, "Password must contain at least one special character."
    return True, None


# ==============================================================================
# 2. Account Lockout & Brute Force Prevention
# ==============================================================================

class LoginTracker:
    """In-memory sliding window failure tracker for account lockout."""

    def __init__(self, max_attempts: int = 5, lockout_seconds: int = 900):
        self.max_attempts = max_attempts
        self.lockout_seconds = lockout_seconds
        self._failures: Dict[str, List[float]] = {}

    def record_failure(self, identifier: str) -> int:
        now = time.time()
        key = identifier.lower().strip()
        attempts = [t for t in self._failures.get(key, []) if t > (now - self.lockout_seconds)]
        attempts.append(now)
        self._failures[key] = attempts
        return len(attempts)

    def is_locked(self, identifier: str) -> Tuple[bool, int]:
        now = time.time()
        key = identifier.lower().strip()
        attempts = [t for t in self._failures.get(key, []) if t > (now - self.lockout_seconds)]
        self._failures[key] = attempts
        if len(attempts) >= self.max_attempts:
            remaining = int(attempts[0] + self.lockout_seconds - now)
            return True, max(1, remaining)
        return False, 0

    def reset(self, identifier: str) -> None:
        key = identifier.lower().strip()
        self._failures.pop(key, None)


login_tracker = LoginTracker(
    max_attempts=config.max_login_attempts,
    lockout_seconds=config.lockout_duration_seconds,
)


# ==============================================================================
# 3. User Management & Authentication Workflows
# ==============================================================================

def register_user(
    email: str,
    password: str,
    full_name: str,
    workspace_id: Optional[str] = None,
    role: str = "DEVELOPER",
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Register a new user, create their default workspace or associate with existing."""
    email_clean = email.lower().strip()
    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email_clean):
        return None, "Invalid email address format."

    valid_pw, pw_err = validate_password_strength(password)
    if not valid_pw:
        return None, pw_err

    # Check if user already exists
    existing = db.fetchone("SELECT id FROM users WHERE email = ?;", (email_clean,))
    if existing:
        return None, f"User with email '{email_clean}' is already registered."

    now = _utcnow()
    user_id = f"usr-{secrets.token_hex(6)}"
    pw_hash = hash_password(password)

    target_ws = workspace_id or f"ws-{secrets.token_hex(6)}"
    ws_name = f"{full_name}'s Workspace" if not workspace_id else target_ws
    ws_slug = target_ws.lower().replace(" ", "-")

    # Ensure workspace exists
    db.execute(
        """INSERT OR IGNORE INTO workspaces (id, name, slug, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?);""",
        (target_ws, ws_name, ws_slug, now, now),
    )

    # Insert user
    db.execute(
        """INSERT INTO users (id, email, password_hash, full_name, is_active, is_superuser, created_at, updated_at)
           VALUES (?, ?, ?, ?, 1, 0, ?, ?);""",
        (user_id, email_clean, pw_hash, full_name.strip(), now, now),
    )

    # Assign membership in workspace
    member_id = f"mem-{secrets.token_hex(6)}"
    assigned_role = role.upper()
    db.execute(
        """INSERT INTO workspace_members (id, workspace_id, user_id, email, role, created_at)
           VALUES (?, ?, ?, ?, ?, ?);""",
        (member_id, target_ws, user_id, email_clean, assigned_role, now),
    )
    db.commit()

    return {
        "id": user_id,
        "email": email_clean,
        "full_name": full_name.strip(),
        "workspace_id": target_ws,
        "role": assigned_role,
        "created_at": now,
    }, None


def login_user(
    email: str,
    password: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """Authenticate credentials and generate active session token."""
    email_clean = email.lower().strip()

    # Check lockout
    locked, remaining_secs = login_tracker.is_locked(email_clean)
    if locked:
        return None, None, f"Account is temporarily locked due to excessive failed attempts. Try again in {remaining_secs} seconds."

    user_row = db.fetchone("SELECT * FROM users WHERE email = ? AND is_active = 1;", (email_clean,))
    if not user_row or not verify_password(password, user_row["password_hash"]):
        fail_count = login_tracker.record_failure(email_clean)
        rem = config.max_login_attempts - fail_count
        msg = "Invalid email or password."
        if rem > 0:
            msg += f" {rem} attempt(s) remaining before lockout."
        else:
            msg += f" Account locked for {config.lockout_duration_seconds // 60} minutes."
        return None, None, msg

    # Reset failure tracking on success
    login_tracker.reset(email_clean)

    # Determine default workspace and role
    member_row = db.fetchone(
        "SELECT * FROM workspace_members WHERE user_id = ? ORDER BY created_at ASC LIMIT 1;",
        (user_row["id"],),
    )
    ws_id = member_row["workspace_id"] if member_row else "default-workspace"
    role = member_row["role"] if member_row else "DEVELOPER"

    # Generate session tokens
    raw_token = f"{SESSION_TOKEN_PREFIX}{secrets.token_urlsafe(32)}"
    token_hash = hash_api_key(raw_token)
    csrf_token = secrets.token_hex(16)
    now = _utcnow()
    expires_timestamp = time.time() + config.session_lifetime_seconds
    expires_at = datetime.fromtimestamp(expires_timestamp, tz=timezone.utc).isoformat(timespec="seconds")
    session_id = f"sess-{secrets.token_hex(6)}"

    db.execute(
        """INSERT INTO user_sessions (id, user_id, token_hash, csrf_token, workspace_id, ip_address, user_agent, expires_at, created_at, last_active_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""",
        (session_id, user_row["id"], token_hash, csrf_token, ws_id, ip_address or "127.0.0.1", user_agent or "unknown", expires_at, now, now),
    )
    db.commit()

    user_payload = {
        "id": user_row["id"],
        "email": user_row["email"],
        "full_name": user_row["full_name"],
        "workspace_id": ws_id,
        "role": role,
        "csrf_token": csrf_token,
        "session_expires_at": expires_at,
    }
    return user_payload, raw_token, None


def logout_session(session_token: str) -> bool:
    """Revoke an active session token."""
    if not session_token:
        return False
    token_hash = hash_api_key(session_token)
    now = _utcnow()
    db.execute(
        "UPDATE user_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL;",
        (now, token_hash),
    )
    db.commit()
    return True


def revoke_user_sessions(user_id: str) -> int:
    """Revoke all sessions belonging to a specific user."""
    now = _utcnow()
    cur = db.execute(
        "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL;",
        (now, user_id),
    )
    db.commit()
    return cur.rowcount


# ==============================================================================
# 4. API Key & Token Resolution
# ==============================================================================

def hash_api_key(raw_key: str) -> str:
    """Hash raw API key or session token using SHA-256 with consistent salt."""
    salt = config.secret_salt
    return hashlib.sha256(f"{salt}:{raw_key}".encode("utf-8")).hexdigest()


def generate_api_key(
    workspace_id: str,
    name: str,
    role: str = "DEVELOPER",
    expires_in_days: Optional[int] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Generate a cryptographically secure API key and persist record in database."""
    random_part = secrets.token_urlsafe(32)
    raw_key = f"{API_KEY_PREFIX}{random_part}"
    key_hash = hash_api_key(raw_key)
    prefix = raw_key[:12]
    now = _utcnow()
    key_id = f"key-{secrets.token_hex(6)}"

    # Ensure workspace exists
    db.execute(
        "INSERT OR IGNORE INTO workspaces (id, name, slug, created_at, updated_at) VALUES (?, ?, ?, ?, ?);",
        (workspace_id, workspace_id, workspace_id.lower().replace(" ", "-"), now, now),
    )

    expires_at = None
    if expires_in_days:
        expires_timestamp = time.time() + (expires_in_days * 86400)
        expires_at = datetime.fromtimestamp(expires_timestamp, tz=timezone.utc).isoformat(timespec="seconds")

    assigned_role = role.upper()
    db.execute(
        """INSERT INTO api_keys (id, workspace_id, key_hash, prefix, name, role, created_at, expires_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (key_id, workspace_id, key_hash, prefix, name, assigned_role, now, expires_at),
    )
    db.commit()

    record = {
        "id": key_id,
        "workspace_id": workspace_id,
        "prefix": prefix,
        "name": name,
        "role": assigned_role,
        "created_at": now,
        "expires_at": expires_at,
    }
    return raw_key, record


def authenticate_token(token_str: str) -> Optional[UserContext]:
    """Validate raw token against both user sessions and service API keys."""
    if not token_str or not isinstance(token_str, str):
        return None

    hashed = hash_api_key(token_str)
    now = datetime.now(timezone.utc)

    # 1. Check user sessions
    session_row = db.fetchone(
        "SELECT * FROM user_sessions WHERE token_hash = ? AND revoked_at IS NULL;",
        (hashed,),
    )
    if session_row:
        # Check session expiry
        try:
            expires = datetime.fromisoformat(session_row["expires_at"])
            if now > expires:
                return None
        except Exception:
            return None

        # Fetch user
        u = db.fetchone("SELECT * FROM users WHERE id = ? AND is_active = 1;", (session_row["user_id"],))
        if not u:
            return None

        # Fetch membership role in active workspace
        member_row = db.fetchone(
            "SELECT role FROM workspace_members WHERE user_id = ? AND workspace_id = ?;",
            (u["id"], session_row["workspace_id"]),
        )
        role = member_row["role"] if member_row else "DEVELOPER"

        # Update last_active_at
        try:
            db.execute("UPDATE user_sessions SET last_active_at = ? WHERE id = ?;", (_utcnow(), session_row["id"]))
            db.commit()
        except Exception:
            pass

        return UserContext(
            user_id=u["id"],
            email=u["email"],
            role=role,
            workspace_id=session_row["workspace_id"],
            is_authenticated=True,
            session_id=session_row["id"],
            csrf_token=session_row["csrf_token"],
        )

    # 2. Check API keys
    api_key_row = db.fetchone("SELECT * FROM api_keys WHERE key_hash = ?;", (hashed,))
    if api_key_row:
        if api_key_row.get("expires_at"):
            try:
                expires = datetime.fromisoformat(api_key_row["expires_at"])
                if now > expires:
                    return None
            except Exception:
                pass

        try:
            db.execute("UPDATE api_keys SET last_used_at = ? WHERE id = ?;", (_utcnow(), api_key_row["id"]))
            db.commit()
        except Exception:
            pass

        return UserContext(
            user_id=api_key_row["id"],
            email=f"service-account-{api_key_row['prefix']}@auth.local",
            role=api_key_row["role"],
            workspace_id=api_key_row["workspace_id"],
            is_authenticated=True,
        )

    return None


def get_current_user() -> UserContext:
    """Retrieve user context for active Flask request.
    Evaluates Bearer tokens, X-API-Key, and session cookies.
    Falls back to developer Admin context if authentication enforcement is disabled.
    """
    if hasattr(g, "user_context") and g.user_context:
        return g.user_context

    auth_header = request.headers.get("Authorization", "")
    api_key_header = request.headers.get("X-API-Key", "")
    cookie_token = request.cookies.get("authlineage_session", "")
    workspace_header = request.headers.get("X-Workspace-ID", "")

    raw_token = ""
    if api_key_header:
        raw_token = api_key_header.strip()
    elif auth_header.lower().startswith("bearer "):
        raw_token = auth_header[7:].strip()
    elif cookie_token:
        raw_token = cookie_token.strip()

    if raw_token:
        user = authenticate_token(raw_token)
        if user:
            # If user specified a workspace header, verify membership
            effective_ws = user.workspace_id
            if workspace_header and workspace_header != user.workspace_id:
                member_check = db.fetchone(
                    "SELECT role FROM workspace_members WHERE user_id = ? AND workspace_id = ?;",
                    (user.user_id, workspace_header),
                )
                if member_check or user.has_role("ADMIN"):
                    effective_ws = workspace_header
                    effective_role = member_check["role"] if member_check else user.role
                    user = UserContext(
                        user_id=user.user_id,
                        email=user.email,
                        role=effective_role,
                        workspace_id=effective_ws,
                        is_authenticated=True,
                        session_id=user.session_id,
                        csrf_token=user.csrf_token,
                    )

            g.user_context = user
            g.workspace_id = effective_ws
            return user

    # Development fallback mode
    dev_ws = workspace_header or "default-workspace"
    dev_user = UserContext(
        user_id="usr-dev-admin",
        email="developer@authlineage.local",
        role="ADMIN",
        workspace_id=dev_ws,
        is_authenticated=False,
    )
    g.user_context = dev_user
    g.workspace_id = dev_ws
    return dev_user


# ==============================================================================
# 5. Authorization Decorators
# ==============================================================================

def require_role(min_role: str = "VIEWER"):
    """Decorator enforcing role-based authorization check."""
    def decorator(fn: Callable):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            enforce_auth = config.enforce_auth or os.getenv("AUTHLINEAGE_ENFORCE_AUTH", "false").lower() in ("true", "1", "yes")

            if enforce_auth and not user.is_authenticated:
                return jsonify({"error": "Unauthorized", "message": "Valid API key or active session token required"}), 401

            if not user.has_role(min_role):
                return jsonify({
                    "error": "Forbidden",
                    "message": f"Operation requires role '{min_role}', current role is '{user.role}'",
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_permission(permission: Permission):
    """Decorator enforcing discrete granular permission."""
    def decorator(fn: Callable):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            enforce_auth = config.enforce_auth or os.getenv("AUTHLINEAGE_ENFORCE_AUTH", "false").lower() in ("true", "1", "yes")

            if enforce_auth and not user.is_authenticated:
                return jsonify({"error": "Unauthorized", "message": "Valid authentication required"}), 401

            if not user.has_permission(permission):
                return jsonify({
                    "error": "Forbidden",
                    "message": f"User lacks required permission: '{permission.value}'",
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_csrf(fn: Callable):
    """Enforce CSRF token verification on state-modifying requests when cookie auth is used."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if config.enforce_csrf and request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if request.cookies.get("authlineage_session"):
                user = get_current_user()
                sent_csrf = request.headers.get("X-CSRF-Token", "")
                if not user.csrf_token or not hmac.compare_digest(user.csrf_token, sent_csrf):
                    return jsonify({"error": "Forbidden", "message": "Invalid or missing CSRF token"}), 403
        return fn(*args, **kwargs)
    return wrapper


# ==============================================================================
# 6. Sliding Window Rate Limiter
# ==============================================================================

class RateLimiter:
    """In-memory sliding window rate limiter per client IP or user identity."""

    def __init__(self, max_requests: int = 500, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clients: Dict[str, List[float]] = {}

    def is_allowed(self, client_key: str) -> Tuple[bool, int, int]:
        """Check if request is permitted under rate limit window.
        Returns: (is_allowed, remaining_quota, reset_seconds)
        """
        now = time.time()
        window_start = now - self.window_seconds

        timestamps = self._clients.get(client_key, [])
        timestamps = [t for t in timestamps if t > window_start]
        self._clients[client_key] = timestamps

        if len(timestamps) >= self.max_requests:
            oldest = timestamps[0] if timestamps else now
            reset_secs = max(1, int(oldest + self.window_seconds - now))
            return False, 0, reset_secs

        timestamps.append(now)
        remaining = self.max_requests - len(timestamps)
        return True, remaining, self.window_seconds


rate_limiter = RateLimiter(
    max_requests=config.rate_limit_max_requests,
    window_seconds=config.rate_limit_window_seconds,
)


# ==============================================================================
# 7. Defense-in-Depth Security Headers
# ==============================================================================

def apply_security_headers(response: Response) -> Response:
    """Inject industry-standard defense-in-depth security headers."""
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"

    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https: blob:; "
        "font-src 'self' data:; "
        "connect-src 'self' http://localhost:* http://127.0.0.1:* ws://localhost:* ws://127.0.0.1:*; "
        "frame-ancestors 'none';"
    )
    response.headers["Content-Security-Policy"] = csp
    return response


# ==============================================================================
# 8. Demo Account Provisioning & Multi-User Seeding
# ==============================================================================

def ensure_demo_accounts() -> Dict[str, Any]:
    """Ensures deterministic demo Admin and User accounts exist when DEMO_MODE is active."""
    if not config.demo_mode:
        return {"demo_mode": False, "seeded": False}

    admin_email = config.demo_admin_email.strip().lower()
    admin_pw = config.demo_admin_password
    user_email = config.demo_user_email.strip().lower()
    user_pw = config.demo_user_password

    # Check/Create Admin
    admin_row = db.fetchone("SELECT id FROM users WHERE email = ?;", (admin_email,))
    now_u = _utcnow()
    default_ws = "default-workspace"
    if not admin_row:
        admin_id = f"usr-demo-admin-{secrets.token_hex(4)}"
        admin_hash = hash_password(admin_pw)
        db.execute(
            "INSERT INTO users (id, email, password_hash, full_name, is_active, created_at, updated_at) VALUES (?, ?, ?, ?, 1, ?, ?);",
            (admin_id, admin_email, admin_hash, "Demo Administrator", now_u, now_u),
        )
        db.execute(
            "INSERT OR IGNORE INTO workspace_members (id, workspace_id, user_id, email, role, created_at) VALUES (?, ?, ?, ?, 'ADMIN', ?);",
            (f"mem-admin-{secrets.token_hex(4)}", default_ws, admin_id, admin_email, now_u),
        )
        db.commit()
    else:
        admin_hash = hash_password(admin_pw)
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?;", (admin_hash, admin_row["id"]))
        db.commit()

    # Check/Create User
    user_row = db.fetchone("SELECT id FROM users WHERE email = ?;", (user_email,))
    if not user_row:
        user_id = f"usr-demo-analyst-{secrets.token_hex(4)}"
        user_hash = hash_password(user_pw)
        db.execute(
            "INSERT INTO users (id, email, password_hash, full_name, is_active, created_at, updated_at) VALUES (?, ?, ?, ?, 1, ?, ?);",
            (user_id, user_email, user_hash, "Demo Security Analyst", now_u, now_u),
        )
        db.execute(
            "INSERT OR IGNORE INTO workspace_members (id, workspace_id, user_id, email, role, created_at) VALUES (?, ?, ?, ?, 'DEVELOPER', ?);",
            (f"mem-user-{secrets.token_hex(4)}", default_ws, user_id, user_email, now_u),
        )
        db.commit()
    else:
        user_hash = hash_password(user_pw)
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?;", (user_hash, user_row["id"]))
        db.commit()

    return {
        "demo_mode": True,
        "seeded": True,
        "admin": admin_email,
        "user": user_email,
    }

