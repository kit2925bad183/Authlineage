"""Unit tests for route normalization, parameter binding, and bulk endpoints (Phase 5 §8, §9, §13).

Covers:
  - Path parameter extraction
  - Single parameter substitution
  - Nested route binding with parent context
  - Bulk endpoint recognition
  - Bulk payload construction
  - Uninstantiable route detection
"""
import pytest

from authlineage.sre.normalizer import (
    build_bulk_payload,
    extract_parameters,
    instantiate_path,
    is_bulk_route,
)


class TestRouteParameterExtraction:
    """Tests parameter extraction across syntax formats."""

    def test_extract_flask_brace_params(self):
        """Extracts {id}, {tenant_id}."""
        params = extract_parameters("/api/tenants/{tenant_id}/docs/{id}")
        assert params == ["tenant_id", "id"]

    def test_extract_flask_angle_params(self):
        """Extracts <tenant_id>, <doc_id>, <int:pk>."""
        params = extract_parameters("/api/v1/<tenant_id>/items/<int:pk>")
        assert params == ["tenant_id", "pk"]

    def test_no_params_returns_empty_list(self):
        """Route with no variables returns empty list."""
        assert extract_parameters("/api/docs") == []


class TestPathInstantiation:
    """Tests binding target resource and parent context parameters."""

    def test_single_parameter_binding(self):
        """Binds single parameter {did} to target_id."""
        path, param = instantiate_path("/api/docs/{did}", target_id="doc-99")
        assert path == "/api/docs/doc-99"
        assert param == "did"

    def test_nested_route_binding_with_inferred_tenant(self):
        """Infers tenant 't0' from target_id 't0-doc-active' and binds both parameters."""
        path, param = instantiate_path(
            "/api/tenants/{tenant_id}/documents/{document_id}",
            target_id="t0-doc-active",
        )
        assert path == "/api/tenants/t0/documents/t0-doc-active"
        assert param == "document_id"

    def test_nested_route_binding_with_explicit_context(self):
        """Binds parent parameters from explicit context dictionary."""
        ctx = {"tenant_id": "cust-abc", "project_id": "proj-xyz"}
        path, param = instantiate_path(
            "/api/tenants/{tenant_id}/projects/{project_id}/files/{file_id}",
            target_id="file-001",
            context=ctx,
        )
        assert path == "/api/tenants/cust-abc/projects/proj-xyz/files/file-001"
        assert param == "file_id"

    def test_uninstantiable_route_without_params(self):
        """Route without parameters returns None."""
        path, reason = instantiate_path("/api/docs", target_id="doc-1")
        assert path is None
        assert reason == "no_path_parameters"

    def test_uninstantiable_nested_route_missing_context(self):
        """Nested route missing required parent context parameter returns None."""
        path, reason = instantiate_path(
            "/api/organizations/{org_id}/documents/{doc_id}",
            target_id="simple-doc",
            context={},
        )
        assert path is None
        assert "missing_context" in reason


class TestBulkEndpointHandling:
    """Tests bulk endpoint detection and payload construction."""

    def test_is_bulk_route_recognition(self):
        """Recognizes bulk, batch, and export endpoints."""
        assert is_bulk_route("POST", "/api/docs/bulk") is True
        assert is_bulk_route("POST", "/api/docs/bulk_get") is True
        assert is_bulk_route("POST", "/api/docs/batch") is True
        assert is_bulk_route("POST", "/api/docs/export") is True
        assert is_bulk_route("GET", "/api/docs/{id}") is False

    def test_build_bulk_payload(self):
        """Constructs standard bulk query payload."""
        payload = build_bulk_payload("doc-alpha")
        assert payload == {"ids": ["doc-alpha"]}

    def test_build_bulk_payload_custom_format(self):
        """Constructs items and doc_ids payloads."""
        assert build_bulk_payload("doc-alpha", format_hint="items") == {"items": [{"id": "doc-alpha"}]}
        assert build_bulk_payload("doc-alpha", format_hint="doc_ids") == {"doc_ids": ["doc-alpha"]}

