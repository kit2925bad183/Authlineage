"""Integration test for Django adapter on local fixture urlpatterns.

Verifies nested URL pattern traversal, path converter normalization, and coverage.
"""
from __future__ import annotations

import pytest

from authlineage.adapters.django_wagtail import DjangoWagtailAdapter
from authlineage.core.enums import AuthKind
from tests.fixtures.django_app.urls import EXPECTED_DJANGO_ROUTES, urlpatterns as fixture_patterns


class TestDjangoAdapterIntegration:
    @pytest.fixture
    def adapter(self) -> DjangoWagtailAdapter:
        return DjangoWagtailAdapter(urlpatterns=fixture_patterns)

    def test_django_urlpatterns_extraction_and_coverage(self, adapter: DjangoWagtailAdapter):
        """Calculates route coverage against the fixture's expected pattern list."""
        routes = adapter.extract_routes()
        assert len(routes) > 0, "No routes were extracted from Django fixture!"

        extracted_set = {(r.path_template, r.method) for r in routes}

        matched = extracted_set.intersection(EXPECTED_DJANGO_ROUTES)
        coverage = len(matched) / len(EXPECTED_DJANGO_ROUTES)

        missing = EXPECTED_DJANGO_ROUTES - extracted_set
        assert missing == set(), f"Missing expected Django routes: {missing}"
        assert coverage == 1.0, f"Expected 100% coverage on supported patterns, got {coverage:.4f}"

    def test_nested_urlresolver_traversal(self, adapter: DjangoWagtailAdapter):
        routes = adapter.extract_routes()
        paths = {r.path_template for r in routes}

        # Check nested include(): api/v1/ + users/<int:pk>/ -> /api/v1/users/{pk}
        assert "/api/v1/users/{pk}" in paths
        # Check nested include(): api/v1/ + articles/<slug:slug>/ -> /api/v1/articles/{slug}
        assert "/api/v1/articles/{slug}" in paths

    def test_django_adapter_health_check(self, adapter: DjangoWagtailAdapter):
        assert adapter.health_ok() is True

    def test_django_principal_creation_and_login(self, adapter: DjangoWagtailAdapter):
        p = adapter.create_principal(sandbox=None, label="django_user")
        assert p.label == "django_user"
        assert p.auth_kind == AuthKind.COOKIE
        assert p.username is not None

        logged_in = adapter.login(sandbox=None, principal=p)
        assert logged_in.username == p.username
