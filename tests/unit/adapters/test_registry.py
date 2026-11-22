"""Unit tests for the framework adapter registry."""
from __future__ import annotations

import pytest

from authlineage.adapters.base import Adapter
from authlineage.adapters.exceptions import UnsupportedFrameworkError
from authlineage.adapters.flask_mlflow import FlaskMlflowAdapter
from authlineage.adapters.registry import (
    AdapterCapability,
    AdapterRegistry,
    AdapterStatus,
    registry,
)


class TestAdapterRegistry:
    def test_default_registry_has_flask_and_django(self):
        supported = registry.list_supported_frameworks()
        assert "flask" in supported
        assert "django" in supported

    def test_get_capability_descriptors(self):
        cap_flask = registry.get_capability("flask")
        assert cap_flask.framework == "flask"
        assert cap_flask.status in (AdapterStatus.TESTED, AdapterStatus.IMPLEMENTED)
        assert cap_flask.supports_introspection is True

    def test_unsupported_framework_raises_error(self):
        with pytest.raises(UnsupportedFrameworkError, match="Unsupported framework: 'ruby_on_rails'"):
            registry.get_adapter_class("ruby_on_rails")

    def test_custom_adapter_registration(self):
        custom_reg = AdapterRegistry()

        class DummyAdapter:
            name = "dummy-fastapi@0.1"

        cap = AdapterCapability(
            framework="fastapi",
            adapter_name="dummy-fastapi@0.1",
            status=AdapterStatus.IMPLEMENTED,
            supports_introspection=True,
            supports_ast=False,
            supports_principal_creation=True,
            description="Custom test adapter",
        )
        custom_reg.register("fastapi", DummyAdapter, cap)

        assert "fastapi" in custom_reg.list_supported_frameworks()
        assert custom_reg.get_adapter_class("fastapi") is DummyAdapter
        assert custom_reg.get_capability("fastapi").status == AdapterStatus.IMPLEMENTED

