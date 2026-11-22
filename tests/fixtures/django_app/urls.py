"""Django URL configuration fixture for route extraction testing.

Defines static patterns, integer converters, slug converters, nested includes,
and named URL patterns.
"""
from __future__ import annotations


class MockURLPattern:
    """Mock representing a Django URLPattern object."""
    def __init__(self, pattern: str, callback=None, name: str = None):
        self.pattern = pattern
        self.callback = callback
        self.name = name


class MockURLResolver:
    """Mock representing a Django URLResolver (nested include())."""
    def __init__(self, pattern: str, url_patterns: list):
        self.pattern = pattern
        self.url_patterns = url_patterns


def dummy_view():
    pass


def user_detail_view():
    pass


def article_view():
    pass


def admin_login_view():
    pass


# Nested included API patterns (e.g. include('api.urls'))
api_subpatterns = [
    MockURLPattern("users/<int:pk>/", callback=user_detail_view, name="user-detail"),
    MockURLPattern("articles/<slug:slug>/", callback=article_view, name="article-detail"),
]

# Root urlpatterns
urlpatterns = [
    MockURLPattern("health/", callback=dummy_view, name="health"),
    MockURLPattern("admin/login/", callback=admin_login_view, name="admin-login"),
    MockURLResolver("api/v1/", url_patterns=api_subpatterns),
    MockURLPattern(r"^legacy/(?P<item_id>\d+)/export/$", callback=dummy_view, name="legacy-export"),
]

EXPECTED_DJANGO_ROUTES = {
    ("/health", "ANY"),
    ("/admin/login", "ANY"),
    ("/api/v1/users/{pk}", "ANY"),
    ("/api/v1/articles/{slug}", "ANY"),
    ("/legacy/{item_id}/export", "ANY"),
}
