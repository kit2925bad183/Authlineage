"""Integration test for Flask adapter on local test fixture.

Verifies 100% route recall, parameter normalization, and principal authentication.
"""
from __future__ import annotations

import pytest

from authlineage.adapters.flask_mlflow import FlaskMlflowAdapter
from authlineage.core.enums import AuthKind
from tests.fixtures.flask_app.app import EXPECTED_ROUTES, app as fixture_app


class TestFlaskAdapterIntegration:
    @pytest.fixture
    def adapter(self) -> FlaskMlflowAdapter:
        return FlaskMlflowAdapter(app=fixture_app)

    def test_flask_100pct_route_recall(self, adapter: FlaskMlflowAdapter):
        """Mandatory Acceptance Test: Calculates exact recall on fixture application."""
        extracted_routes = adapter.extract_routes()
        assert len(extracted_routes) > 0, "No routes were extracted from Flask fixture!"

        extracted_set = {(r.method, r.path_template) for r in extracted_routes}

        # Calculate recall against ground-truth EXPECTED_ROUTES
        matched_routes = extracted_set.intersection(EXPECTED_ROUTES)
        recall = len(matched_routes) / len(EXPECTED_ROUTES)

        missing_routes = EXPECTED_ROUTES - extracted_set
        assert missing_routes == set(), f"Missing expected routes: {missing_routes}"
        assert recall == 1.0, f"Expected 100% route recall (1.000), but calculated: {recall:.4f}"

    def test_parameter_converters_normalized(self, adapter: FlaskMlflowAdapter):
        routes = adapter.extract_routes()
        paths = {r.path_template for r in routes}

        # Check int converter: <int:doc_id> -> {doc_id}
        assert "/api/docs/{doc_id}" in paths
        # Check string converter: <string:category> -> {category}
        assert "/api/docs/{category}/list" in paths
        # Check path converter: <path:filepath> -> {filepath}
        assert "/api/files/{filepath}" in paths
        # Check blueprint nested converter: <int:user_id> -> {user_id}
        assert "/api/v1/users/{user_id}/profile" in paths

        # Ensure no raw '<' or '>' angle bracket syntax remains in any path template
        assert not any("<" in p or ">" in p for p in paths)

    def test_flask_adapter_health_check(self, adapter: FlaskMlflowAdapter):
        assert adapter.health_ok() is True

    def test_flask_principal_creation_and_login(self, adapter: FlaskMlflowAdapter):
        p = adapter.create_principal(sandbox=None, label="fixture_user")
        assert p.label == "fixture_user"
        assert p.auth_kind == AuthKind.BASIC
        assert p.username is not None

        # Verify login strategy
        logged_in = adapter.login(sandbox=None, principal=p)
        assert logged_in.username == p.username

