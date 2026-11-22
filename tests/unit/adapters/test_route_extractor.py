"""Unit tests for the route normalization and parameter inference engine."""
from __future__ import annotations

import pytest

from authlineage.adapters.route_extractor import (
    infer_param_roles,
    normalize_django_pattern,
    normalize_werkzeug_rule_path,
    routes_from_werkzeug_map,
)
from authlineage.core.enums import ParamRole


class TestRouteNormalization:
    def test_werkzeug_parameter_normalization(self):
        assert normalize_werkzeug_rule_path("/users/<int:id>") == "/users/{id}"
        assert normalize_werkzeug_rule_path("/products/<string:slug>") == "/products/{slug}"
        assert normalize_werkzeug_rule_path("/files/<path:filepath>") == "/files/{filepath}"
        assert normalize_werkzeug_rule_path("/simple/<user_id>") == "/simple/{user_id}"

    def test_werkzeug_drops_head_and_options(self):
        class MockRule:
            def __init__(self, rule: str, methods: set, endpoint: str):
                self.rule = rule
                self.methods = methods
                self.endpoint = endpoint

        rule = MockRule("/api/test", {"GET", "HEAD", "OPTIONS", "POST"}, "test_endpoint")
        routes = routes_from_werkzeug_map([rule])
        extracted_methods = {r.method for r in routes}
        assert extracted_methods == {"GET", "POST"}
        assert "HEAD" not in extracted_methods
        assert "OPTIONS" not in extracted_methods

    def test_multiple_methods_on_same_path(self):
        class MockRule:
            def __init__(self, rule: str, methods: set, endpoint: str):
                self.rule = rule
                self.methods = methods
                self.endpoint = endpoint

        rule = MockRule("/api/items/{id}", {"GET", "PUT", "DELETE"}, "item_handler")
        routes = routes_from_werkzeug_map([rule])
        assert len(routes) == 3
        assert {r.method for r in routes} == {"GET", "PUT", "DELETE"}
        assert all(r.path_template == "/api/items/{id}" for r in routes)

    def test_django_regex_and_converter_normalization(self):
        assert normalize_django_pattern(r"^admin/pages/(?P<page_id>\d+)/edit/$") == "/admin/pages/{page_id}/edit/"
        assert normalize_django_pattern("users/<int:pk>/") == "/users/{pk}/"
        assert normalize_django_pattern("articles/<slug:slug>/") == "/articles/{slug}/"
        assert normalize_django_pattern(r"sitemap\.xml$") == "/sitemap.xml"
        assert normalize_django_pattern("api/v1/nested/<uuid:org_uuid>/") == "/api/v1/nested/{org_uuid}/"

    def test_parameter_role_heuristics(self):
        roles = infer_param_roles("/tenants/{tenant_id}/users/{user_id}/items/{item_id}")
        assert roles["tenant_id"] == ParamRole.TENANT_ID
        assert roles["user_id"] == ParamRole.OBJ_ID
        assert roles["item_id"] == ParamRole.OBJ_ID

        page_roles = infer_param_roles("/items?page={page}&limit={limit}")
        assert page_roles["page"] == ParamRole.PAGE
        assert page_roles["limit"] == ParamRole.PAGE
