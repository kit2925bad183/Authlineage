"""Framework adapter registry and capability management.

Maintains registered adapters, capability descriptors, and implementation statuses.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Type

from authlineage.adapters.base import Adapter
from authlineage.adapters.exceptions import UnsupportedFrameworkError


class AdapterStatus(str, Enum):
    """Maturity and validation level of an adapter implementation."""
    IMPLEMENTED = "IMPLEMENTED"                  # Code written
    TESTED = "TESTED"                            # Verified on local test fixture app
    PARTIALLY_IMPLEMENTED = "PARTIALLY_IMPLEMENTED" # Partial support (e.g. read-only or pending docker)
    PENDING = "PENDING"                          # Stubbed or planned for future development


@dataclass
class AdapterCapability:
    """Capability and status descriptor for a registered framework adapter."""
    framework: str
    adapter_name: str
    status: AdapterStatus
    supports_introspection: bool
    supports_ast: bool
    supports_principal_creation: bool
    description: str


class AdapterRegistry:
    """Central registry for discovering and instantiating framework adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[str, Type[Adapter]] = {}
        self._capabilities: Dict[str, AdapterCapability] = {}

    def register(
        self,
        framework: str,
        adapter_cls: Type[Adapter],
        capability: AdapterCapability,
    ) -> None:
        """Registers a framework adapter class and its capability descriptor."""
        key = framework.strip().lower()
        self._adapters[key] = adapter_cls
        self._capabilities[key] = capability

    def get_adapter_class(self, framework: str) -> Type[Adapter]:
        """Retrieves adapter class for a framework, raising UnsupportedFrameworkError if unregistered."""
        key = framework.strip().lower()
        if key not in self._adapters:
            supported = list(self._adapters.keys())
            raise UnsupportedFrameworkError(
                f"Unsupported framework: '{framework}'. Registered frameworks: {supported}"
            )
        return self._adapters[key]

    def create_adapter(self, framework: str, **kwargs) -> Adapter:
        """Instantiates an adapter instance for a framework."""
        adapter_cls = self.get_adapter_class(framework)
        return adapter_cls(**kwargs)

    def get_capability(self, framework: str) -> AdapterCapability:
        """Retrieves capability descriptor for a framework."""
        key = framework.strip().lower()
        if key not in self._capabilities:
            raise UnsupportedFrameworkError(f"No capability record for framework: '{framework}'")
        return self._capabilities[key]

    def list_supported_frameworks(self) -> List[str]:
        """Lists all registered framework identifiers."""
        return list(self._adapters.keys())

    def list_capabilities(self) -> List[AdapterCapability]:
        """Lists all capability descriptors across registered adapters."""
        return list(self._capabilities.values())


# Global default registry singleton
registry = AdapterRegistry()

