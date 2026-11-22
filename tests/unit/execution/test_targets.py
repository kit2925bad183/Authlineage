"""Unit tests for InProcessTarget and SandboxHttpTarget execution engines."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from flask import Flask, jsonify, request

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.exceptions import UnsafeTargetError
from authlineage.execution.targets import InProcessTarget, SandboxHttpTarget


@pytest.fixture
def test_app():
    app = Flask("test_exec_app")

    @app.route("/items", methods=["GET", "POST"])
    def items():
        user = request.headers.get("X-User")
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        if request.method == "POST":
            return jsonify({"created": request.get_json()}), 201
        return jsonify({"items": [1, 2, 3], "user": user})

    @app.route("/items/<int:item_id>", methods=["PUT", "DELETE"])
    def item_detail(item_id: int):
        user = request.headers.get("X-User")
        if user == "unauthorized_user":
            return jsonify({"error": "Forbidden"}), 403
        if request.method == "DELETE":
            return jsonify({"deleted": item_id}), 200
        return jsonify({"updated": item_id, "data": request.get_json()}), 200

    @app.route("/crash", methods=["GET"])
    def crash():
        return jsonify({"error": "Crash"}), 500

    return app


class TestInProcessTarget:
    def test_in_process_get(self, test_app):
        target = InProcessTarget(test_app)
        principal = Principal(label="owner", username="alice", auth_kind=AuthKind.NONE)

        obs = target.send("GET", "/items", principal)
        assert obs.status == 200
        assert obs.json["user"] == "alice"
        assert obs.error is None
        assert obs.duration_ms >= 0.0

    def test_in_process_post_json(self, test_app):
        target = InProcessTarget(test_app)
        principal = Principal(label="owner", username="alice")

        obs = target.send("POST", "/items", principal, body={"title": "SecReport"})
        assert obs.status == 201
        assert obs.json["created"]["title"] == "SecReport"

    def test_in_process_put(self, test_app):
        target = InProcessTarget(test_app)
        principal = Principal(label="owner", username="alice")

        obs = target.send("PUT", "/items/42", principal, body={"status": "resolved"})
        assert obs.status == 200
        assert obs.json["updated"] == 42

    def test_in_process_delete(self, test_app):
        target = InProcessTarget(test_app)
        principal = Principal(label="owner", username="alice")

        obs = target.send("DELETE", "/items/42", principal)
        assert obs.status == 200
        assert obs.json["deleted"] == 42

    def test_in_process_authn_failure(self, test_app):
        target = InProcessTarget(test_app)
        # Principal without username produces no X-User header
        anon = Principal(label="anonymous", username=None, auth_kind=AuthKind.NONE)

        obs = target.send("GET", "/items", anon)
        assert obs.status == 401
        assert obs.error == "AUTHN"

    def test_in_process_5xx_capture(self, test_app):
        target = InProcessTarget(test_app)
        principal = Principal(label="owner", username="alice")

        obs = target.send("GET", "/crash", principal)
        assert obs.status == 500
        assert obs.error == "5xx"


class TestSandboxHttpTarget:
    def test_unsafe_target_rejected_on_init(self):
        with pytest.raises(UnsafeTargetError):
            SandboxHttpTarget("http://8.8.8.8:8000")

    def test_unsafe_target_rejected_on_send(self):
        target = SandboxHttpTarget("http://127.0.0.1:5000")
        principal = Principal(label="test", username="alice")

        # Path traversing or redirecting to public target rejected
        with patch("authlineage.execution.targets.assert_sandbox_host") as mock_assert:
            mock_assert.side_effect = UnsafeTargetError("Prohibited external host")
            with pytest.raises(UnsafeTargetError):
                target.send("GET", "/steal", principal)

