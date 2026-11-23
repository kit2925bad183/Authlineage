"""Controlled MLflow integration application and fixture layer (Phase 9 §6).

Simulates MLflow tracking server REST API endpoints for reproducible authorization testing
both in-process and within containerized sandbox environments.

Target Versions:
  - Vulnerable: MLflow 3.10.1 (permissive experiment read policy)
  - Fixed: MLflow 3.11.1 (explicit experiment ownership and authz enforcement)
"""
from __future__ import annotations

import base64
import json
import sqlite3
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request


def init_mlflow_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mlflow_experiments (
                experiment_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                artifact_location TEXT,
                lifecycle_stage TEXT DEFAULT 'active',
                owner_id TEXT NOT NULL,
                canary_secret TEXT NOT NULL
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mlflow_runs (
                run_uuid TEXT PRIMARY KEY,
                experiment_id TEXT NOT NULL,
                name TEXT,
                status TEXT DEFAULT 'FINISHED',
                FOREIGN KEY(experiment_id) REFERENCES mlflow_experiments(experiment_id)
            );
        """)
        # Seed test experiments
        conn.execute(
            "INSERT OR REPLACE INTO mlflow_experiments "
            "(experiment_id, name, artifact_location, owner_id, canary_secret) "
            "VALUES ('exp-001', 'Proprietary LLM Weights', 's3://models/llm', 'researcher_a', 'CANARY_MLFLOW_WEIGHTS_9281');"
        )
        conn.execute(
            "INSERT OR REPLACE INTO mlflow_experiments "
            "(experiment_id, name, artifact_location, owner_id, canary_secret) "
            "VALUES ('exp-002', 'Public Benchmark', 's3://models/public', 'admin', 'PUBLIC_TOKEN');"
        )
    conn.close()


def create_mlflow_test_app(version: str, db_path: str) -> Flask:
    app = Flask(f"mlflow_test_app_{version.replace('.', '_')}")
    app.config["MLFLOW_VERSION"] = version
    app.config["DB_PATH"] = db_path
    is_vulnerable = (version == "3.10.1")

    def _get_user() -> Optional[str]:
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Basic "):
            try:
                dec = base64.b64decode(auth[6:]).decode("utf-8")
                return dec.split(":", 1)[0]
            except Exception:
                pass
        return request.headers.get("X-User")

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "OK", "version": version}), 200

    @app.route("/api/2.0/mlflow/experiments/get", methods=["GET"])
    def get_experiment():
        user = _get_user()
        if not user:
            return jsonify({"error": "RESOURCE_DOES_NOT_EXIST", "message": "Authentication required"}), 401

        exp_id = request.args.get("experiment_id", "exp-001")
        conn = sqlite3.connect(app.config["DB_PATH"])
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM mlflow_experiments WHERE experiment_id = ?", (exp_id,)).fetchone()
        conn.close()

        if not row:
            return jsonify({"error": "RESOURCE_DOES_NOT_EXIST", "message": "Experiment not found"}), 404

        # Vulnerable version allows non-owner users to inspect proprietary experiment canary!
        if not is_vulnerable and user != "admin" and row["owner_id"] != user:
            return jsonify({"error": "PERMISSION_DENIED", "message": "User lacks READ access to experiment"}), 403

        return jsonify({
            "experiment": {
                "experiment_id": row["experiment_id"],
                "name": row["name"],
                "artifact_location": row["artifact_location"],
                "lifecycle_stage": row["lifecycle_stage"],
                "canary_secret": row["canary_secret"],
                "owner_id": row["owner_id"],
            }
        }), 200

    @app.route("/api/2.0/mlflow/experiments/delete", methods=["POST"])
    def delete_experiment():
        user = _get_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401

        data = request.get_json(silent=True) or {}
        exp_id = data.get("experiment_id", "exp-001")

        conn = sqlite3.connect(app.config["DB_PATH"])
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM mlflow_experiments WHERE experiment_id = ?", (exp_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": "Not Found"}), 404

        if not is_vulnerable and user != "admin" and row["owner_id"] != user:
            conn.close()
            return jsonify({"error": "PERMISSION_DENIED"}), 403

        with conn:
            conn.execute("DELETE FROM mlflow_experiments WHERE experiment_id = ?", (exp_id,))
        conn.close()
        return jsonify({"status": "DELETED"}), 200

    return app

