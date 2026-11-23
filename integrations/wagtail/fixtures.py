"""Controlled Wagtail integration application and fixture layer (Phase 9 §8).

Simulates Wagtail page and collection REST endpoints for reproducible authorization testing
both in-process and within containerized sandbox environments.

Target Versions:
  - Vulnerable: Wagtail 6.3.5 (view restriction bypass on protected collections)
  - Fixed: Wagtail 6.3.6 (strict collection privacy restriction enforcement)
"""
from __future__ import annotations

import base64
import json
import sqlite3
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request


def init_wagtail_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wagtail_collections (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                is_private INTEGER DEFAULT 0,
                owner_group TEXT NOT NULL,
                canary_secret TEXT NOT NULL
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wagtail_pages (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                collection_id INTEGER,
                FOREIGN KEY(collection_id) REFERENCES wagtail_collections(id)
            );
        """)
        conn.execute(
            "INSERT OR REPLACE INTO wagtail_collections "
            "(id, name, is_private, owner_group, canary_secret) "
            "VALUES (1, 'Confidential Editorial Drafts', 1, 'editors', 'CANARY_WAGTAIL_DRAFT_5541');"
        )
        conn.execute(
            "INSERT OR REPLACE INTO wagtail_collections "
            "(id, name, is_private, owner_group, canary_secret) "
            "VALUES (2, 'Public Marketing Assets', 0, 'public', 'PUBLIC_TOKEN');"
        )
        conn.execute("INSERT OR REPLACE INTO wagtail_pages (id, title, collection_id) VALUES (101, 'Annual Strategy', 1);")
    conn.close()


def create_wagtail_test_app(version: str, db_path: str) -> Flask:
    app = Flask(f"wagtail_test_app_{version.replace('.', '_')}")
    app.config["WAGTAIL_VERSION"] = version
    app.config["DB_PATH"] = db_path
    is_vulnerable = (version == "6.3.5")

    def _get_principal() -> Optional[Dict[str, Any]]:
        # In test environments, user can pass X-User header or Authorization
        x_user = request.headers.get("X-User")
        if not x_user:
            auth = request.headers.get("Authorization")
            if auth and auth.startswith("Basic "):
                try:
                    dec = base64.b64decode(auth[6:]).decode("utf-8")
                    x_user = dec.split(":", 1)[0]
                except Exception:
                    pass

        if not x_user:
            return None

        # Role mapping
        if x_user == "admin":
            return {"username": "admin", "is_superuser": True, "groups": ["editors", "admin"]}
        if x_user == "editor_user":
            return {"username": "editor_user", "is_superuser": False, "groups": ["editors"]}
        return {"username": x_user, "is_superuser": False, "groups": ["viewers"]}

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "healthy", "version": version}), 200

    @app.route("/admin/login/", methods=["GET"])
    def admin_login():
        return "<html><body>Wagtail Admin Login</body></html>", 200

    @app.route("/api/v2/collections/<int:col_id>", methods=["GET"])
    def get_collection(col_id: int):
        user = _get_principal()
        if not user:
            return jsonify({"error": "Authentication required"}), 401

        conn = sqlite3.connect(app.config["DB_PATH"])
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM wagtail_collections WHERE id = ?", (col_id,)).fetchone()
        conn.close()

        if not row:
            return jsonify({"error": "Collection not found"}), 404

        # Vulnerable version allows non-editors to inspect confidential collections!
        if not is_vulnerable and not user["is_superuser"] and row["owner_group"] not in user["groups"]:
            return jsonify({"error": "Forbidden: Access restriction active"}), 403

        return jsonify({
            "id": row["id"],
            "name": row["name"],
            "is_private": bool(row["is_private"]),
            "canary_secret": row["canary_secret"],
        }), 200

    @app.route("/api/v2/pages/<int:page_id>", methods=["DELETE"])
    def delete_page(page_id: int):
        user = _get_principal()
        if not user:
            return jsonify({"error": "Authentication required"}), 401

        if not user["is_superuser"] and not is_vulnerable:
            return jsonify({"error": "Forbidden: Deletion requires superuser or editor permissions"}), 403

        conn = sqlite3.connect(app.config["DB_PATH"])
        with conn:
            conn.execute("DELETE FROM wagtail_pages WHERE id = ?", (page_id,))
        conn.close()
        return jsonify({"status": "deleted"}), 200

    return app

