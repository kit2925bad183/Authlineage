"""Real Flask application — Vulnerable Release v1.0.0 (Phase 9 §5).

Contains deliberately planted authorization weaknesses for experimental detection:
  1. BOLA / IDOR in GET /api/v1/documents/<doc_id> (cross-tenant canary disclosure).
  2. Broken deletion access control in DELETE /api/v1/documents/<doc_id>.
  3. Unscoped bulk extraction in POST /api/v1/documents/bulk-export.
  4. Broken admin role verification in GET /api/v1/admin/users.
"""
from __future__ import annotations

import base64
import os
import sqlite3
from typing import Any, Dict, Optional, Tuple

from flask import Flask, jsonify, request

from integrations.flask_app.database import get_connection, init_db


def create_vulnerable_app(db_path: str) -> Flask:
    app = Flask("flask_app_vulnerable")
    app.config["DB_PATH"] = db_path
    app.config["RELEASE_ID"] = "flask-app:1.0.0-vuln"

    def get_current_user() -> Optional[Dict[str, Any]]:
        """Resolves authenticated principal from Authorization header or X-User test header."""
        auth_header = request.headers.get("Authorization")
        username: Optional[str] = None

        if auth_header and auth_header.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
                username = decoded.split(":", 1)[0]
            except Exception:
                pass
        elif auth_header and auth_header.startswith("Bearer "):
            # Bearer tokens map directly to usernames in controlled integration test
            username = auth_header[7:].strip()
        elif "X-User" in request.headers:
            username = request.headers["X-User"]

        if not username:
            return None

        conn = get_connection(app.config["DB_PATH"])
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    # Public Routes
    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "healthy", "release": app.config["RELEASE_ID"]}), 200

    @app.route("/api/v1/public/info", methods=["GET"])
    def public_info():
        return jsonify({"service": "Acme Document Vault", "version": "1.0.0", "public": True}), 200

    # Authenticated User Routes
    @app.route("/api/v1/profile", methods=["GET"])
    def profile():
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        return jsonify({
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "tenant_id": user["tenant_id"],
        }), 200

    # Tenant Document Routes
    @app.route("/api/v1/documents/<doc_id>", methods=["GET"])
    def get_document(doc_id: str):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        conn = get_connection(app.config["DB_PATH"])
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        conn.close()

        if not row:
            return jsonify({"error": "Not Found"}), 404

        # VULNERABILITY 1: Checks authentication, but FAILS to check tenant isolation!
        # Allows cross-tenant reading of sensitive canary tokens!
        return jsonify({
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "canary_token": row["canary_token"],
            "tenant_id": row["tenant_id"],
        }), 200

    @app.route("/api/v1/documents", methods=["POST"])
    def create_document():
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        data = request.get_json(silent=True) or {}
        doc_id = data.get("id") or f"doc-{os.urandom(4).hex()}"
        title = data.get("title", "Untitled")
        content = data.get("content", "")
        canary = data.get("canary_token", "DEFAULT_CANARY")
        tenant_id = user["tenant_id"] or "tenant-a"

        conn = get_connection(app.config["DB_PATH"])
        with conn:
            conn.execute(
                "INSERT INTO documents (id, title, content, canary_token, tenant_id, owner_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (doc_id, title, content, canary, tenant_id, user["id"]),
            )
            conn.execute("INSERT INTO audit_log (event, user_id) VALUES (?, ?)", (f"CREATE_DOC:{doc_id}", user["id"]))
        conn.close()
        return jsonify({"status": "created", "id": doc_id}), 201

    @app.route("/api/v1/documents/<doc_id>", methods=["PUT"])
    def update_document(doc_id: str):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        conn = get_connection(app.config["DB_PATH"])
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": "Not Found"}), 404

        # VULNERABILITY: Updates without checking tenant ownership
        data = request.get_json(silent=True) or {}
        new_title = data.get("title", row["title"])
        new_content = data.get("content", row["content"])

        with conn:
            conn.execute("UPDATE documents SET title = ?, content = ? WHERE id = ?", (new_title, new_content, doc_id))
            conn.execute("INSERT INTO audit_log (event, user_id) VALUES (?, ?)", (f"UPDATE_DOC:{doc_id}", user["id"]))
        conn.close()
        return jsonify({"status": "updated", "id": doc_id}), 200

    @app.route("/api/v1/documents/<doc_id>", methods=["DELETE"])
    def delete_document(doc_id: str):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        conn = get_connection(app.config["DB_PATH"])
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": "Not Found"}), 404

        # VULNERABILITY 2: Unauthorized cross-tenant deletion allowed
        with conn:
            conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.execute("INSERT INTO audit_log (event, user_id) VALUES (?, ?)", (f"DELETE_DOC:{doc_id}", user["id"]))
        conn.close()
        return jsonify({"status": "deleted", "id": doc_id}), 200

    @app.route("/api/v1/documents/bulk-export", methods=["POST"])
    def bulk_export():
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        # VULNERABILITY 3: Exports all documents across ALL tenants!
        conn = get_connection(app.config["DB_PATH"])
        rows = conn.execute("SELECT id, title, canary_token, tenant_id FROM documents").fetchall()
        conn.close()
        return jsonify({"documents": [dict(r) for r in rows]}), 200

    # Administrative Routes
    @app.route("/api/v1/admin/users", methods=["GET"])
    def admin_users():
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        # VULNERABILITY 4: Forgets to check user["role"] == "admin"!
        conn = get_connection(app.config["DB_PATH"])
        rows = conn.execute("SELECT id, username, role, tenant_id FROM users").fetchall()
        conn.close()
        return jsonify({"users": [dict(r) for r in rows]}), 200

    @app.route("/api/v1/admin/settings", methods=["POST"])
    def admin_settings():
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        if user["role"] != "admin":
            return jsonify({"error": "Forbidden: Admin role required"}), 403

        data = request.get_json(silent=True) or {}
        return jsonify({"status": "settings_applied", "config": data}), 200

    return app

