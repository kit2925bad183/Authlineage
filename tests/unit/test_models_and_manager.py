"""Unit tests for core models and the parts of the release manager that need no Docker."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from authlineage.core.models import Principal, Provenance, Route, sha256_json  # noqa: E402
from authlineage.releases.manager import ReleaseManager  # noqa: E402


def test_route_key():
    r = Route(method="get", path_template="/a/{id}")
    assert r.key() == "GET /a/{id}"


def test_provenance_has_timestamp():
    assert Provenance().created_at.endswith("+00:00")


def test_sha256_json_stable_and_order_independent():
    assert sha256_json({"a": 1, "b": 2}) == sha256_json({"b": 2, "a": 1})
    assert sha256_json({"a": 1}) != sha256_json({"a": 2})


def test_principal_defaults():
    p = Principal(label="anonymous")
    assert p.auth_kind == "none" and p.username is None


def test_tag_contains_commit_uses_git(monkeypatch):
    calls = {}

    class FakeProc:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(cmd, timeout=None, check=True):
        calls["cmd"] = cmd
        return FakeProc()

    monkeypatch.setattr("authlineage.releases.manager._run", fake_run)
    rm = ReleaseManager("/repo")
    assert rm.tag_contains_commit("v1.0", "abc123") is True
    assert "merge-base" in calls["cmd"] and "--is-ancestor" in calls["cmd"]


def test_classify_release(monkeypatch):
    rm = ReleaseManager("/repo")
    monkeypatch.setattr(rm, "tag_contains_commit", lambda tag, c: tag == "v2")
    assert rm.classify_release("v2", "fix") == "fixed"
    assert rm.classify_release("v1", "fix") == "vulnerable_or_earlier"
