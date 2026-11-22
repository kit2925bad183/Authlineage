"""Unit tests for the pure route extractors used by the M9 adapters."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fixtures" / "flask_min"))

from authlineage.adapters.base import routes_from_werkzeug_map  # noqa: E402


def test_flask_fixture_100pct_recall():
    """Phase 4 M3/M9 acceptance: 100% recall on a controlled fixture application."""
    import app as fixture
    routes = routes_from_werkzeug_map(fixture.app.url_map.iter_rules())
    got = {(r.method, r.path_template) for r in routes}
    # Every expected route must be present (100% recall). The static-file rule is extra and ignored.
    missing = fixture.EXPECTED - got
    assert missing == set(), f"missing routes: {missing}"


def test_flask_fixture_normalises_converters():
    import app as fixture
    routes = routes_from_werkzeug_map(fixture.app.url_map.iter_rules())
    paths = {r.path_template for r in routes}
    assert "/items/{item_id}" in paths           # <int:item_id> -> {item_id}
    assert not any("<" in p for p in paths)       # no raw converter syntax leaks


def test_werkzeug_map_drops_auto_methods():
    class FakeRule:
        def __init__(self, rule, methods, endpoint):
            self.rule, self.methods, self.endpoint = rule, set(methods), endpoint
    rules = [FakeRule("/x", {"GET", "HEAD", "OPTIONS"}, "x")]
    routes = routes_from_werkzeug_map(rules)
    assert {r.method for r in routes} == {"GET"}


def _django_normalise(raw: str) -> str:
    # Mirror of the regex in django_wagtail._INTROSPECT, tested in isolation.
    path = "/" + re.sub(r"\(\?P<([^>]+)>[^)]*\)", r"{\1}", raw).lstrip("^").rstrip("$")
    return re.sub(r"\\\.", ".", path)


@pytest.mark.parametrize("raw,expected", [
    (r"^admin/pages/(?P<page_id>\d+)/edit/$", "/admin/pages/{page_id}/edit/"),
    (r"^api/v2/documents/$", "/api/v2/documents/"),
    (r"^sitemap\.xml$", "/sitemap.xml"),
])
def test_django_pattern_normalisation(raw, expected):
    assert _django_normalise(raw) == expected
