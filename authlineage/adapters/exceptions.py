"""Exceptions for framework adapters and route extraction."""
from __future__ import annotations


class AdapterError(Exception):
    """Base exception for all framework adapter errors."""


class UnsupportedFrameworkError(AdapterError):
    """Raised when an adapter is requested for an unregistered or unsupported framework."""


class RouteExtractionError(AdapterError):
    """Raised when URL map or routing table introspection fails."""


class UnsupportedRoutePatternError(RouteExtractionError):
    """Raised when a route pattern cannot be parsed or normalized."""


class AuthenticationError(AdapterError):
    """Raised when authentication setup, login, or credential validation fails."""


class PrincipalCreationError(AdapterError):
    """Raised when a test principal cannot be synthesized in the application."""

