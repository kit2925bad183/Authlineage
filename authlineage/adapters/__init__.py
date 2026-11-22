"""AuthLineage Framework Adapters Package.

Exposes adapter protocols, route extractors, principal managers, and the framework registry.
"""
from authlineage.adapters.base import (
    Adapter,
    AuthenticationStrategy,
    BasicAuthStrategy,
    BearerTokenStrategy,
    CookieSessionStrategy,
    NoAuthStrategy,
    routes_from_werkzeug_map,
)
from authlineage.adapters.django_wagtail import DjangoWagtailAdapter
from authlineage.adapters.exceptions import (
    AdapterError,
    AuthenticationError,
    PrincipalCreationError,
    RouteExtractionError,
    UnsupportedFrameworkError,
    UnsupportedRoutePatternError,
)
from authlineage.adapters.flask_mlflow import FlaskMlflowAdapter
from authlineage.adapters.principal_manager import PrincipalManager
from authlineage.adapters.registry import (
    AdapterCapability,
    AdapterRegistry,
    AdapterStatus,
    registry,
)
from authlineage.adapters.route_extractor import (
    infer_param_roles,
    normalize_django_pattern,
    normalize_werkzeug_rule_path,
    walk_django_urlpatterns,
)

# Register default framework adapters in the global registry
registry.register(
    framework="flask",
    adapter_cls=FlaskMlflowAdapter,
    capability=AdapterCapability(
        framework="flask",
        adapter_name="flask-mlflow@0.1",
        status=AdapterStatus.TESTED,
        supports_introspection=True,
        supports_ast=True,
        supports_principal_creation=True,
        description="Flask adapter supporting local Werkzeug URL map introspection and MLflow tracking server.",
    ),
)

registry.register(
    framework="django",
    adapter_cls=DjangoWagtailAdapter,
    capability=AdapterCapability(
        framework="django",
        adapter_name="django-wagtail@0.1",
        status=AdapterStatus.TESTED,
        supports_introspection=True,
        supports_ast=True,
        supports_principal_creation=True,
        description="Django adapter supporting local urlpatterns traversal and Wagtail container integration.",
    ),
)

__all__ = [
    "Adapter",
    "AuthenticationStrategy",
    "BasicAuthStrategy",
    "BearerTokenStrategy",
    "CookieSessionStrategy",
    "NoAuthStrategy",
    "DjangoWagtailAdapter",
    "FlaskMlflowAdapter",
    "PrincipalManager",
    "AdapterCapability",
    "AdapterRegistry",
    "AdapterStatus",
    "registry",
    "AdapterError",
    "AuthenticationError",
    "PrincipalCreationError",
    "RouteExtractionError",
    "UnsupportedFrameworkError",
    "UnsupportedRoutePatternError",
    "infer_param_roles",
    "normalize_django_pattern",
    "normalize_werkzeug_rule_path",
    "routes_from_werkzeug_map",
    "walk_django_urlpatterns",
]

