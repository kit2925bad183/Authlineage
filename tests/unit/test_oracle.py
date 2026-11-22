"""Unit tests for the executor safety guard and the effect oracle (Stage 3)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.core.models import Principal
from authlineage.execution.executor import (InProcessTarget, SandboxHttpTarget, UnsafeTargetError,
                                             assert_sandbox_host)
from authlineage.oracle.oracle import classify
from authlineage.oracle.sqlcheck import agrees, independent_mutation_check


def principal(store, uid):
    return Principal(label=uid, username=uid, auth_kind="none")


# ---- safety guard ---------------------------------------------------------
def test_sandbox_guard_allows_private_and_loopback():
    assert_sandbox_host("http://127.0.0.1:5000/x")
    assert_sandbox_host("http://172.18.0.2:5000/x")
    assert_sandbox_host("http://10.0.0.5/x")


def test_sandbox_guard_refuses_public_host():
    with pytest.raises(UnsafeTargetError):
        assert_sandbox_host("https://example.com/x")
    with pytest.raises(UnsafeTargetError):
        SandboxHttpTarget("https://8.8.8.8/")


# ---- oracle on the controlled app ----------------------------------------
def _setup(**spec_kw):
    store = seed_store()
    spec = ReleaseSpec(name="t", **spec_kw)
    return store, InProcessTarget(make_app(spec, store), store)


def test_unauthorized_read_leak_is_allowed_effect():
    store, tgt = _setup(guard_read=False)        # vulnerable: no guard
    doc = store.docs["t0-doc-active"]; canary = doc["secret"]
    control = tgt.send("GET", f"/api/docs/{doc['id']}", principal(store, "t0-owner"))
    attack = tgt.send("GET", f"/api/docs/{doc['id']}", principal(store, "t1-owner"))  # other tenant
    r = classify(attack, control, canary, None, doc["id"])
    assert r.category == "ALLOWED_EFFECT"
    assert any(e["type"] == "canary_disclosure" for e in r.effects)


def test_guarded_read_is_authz_deny():
    store, tgt = _setup(guard_read=True)          # fixed
    doc = store.docs["t0-doc-active"]; canary = doc["secret"]
    control = tgt.send("GET", f"/api/docs/{doc['id']}", principal(store, "t0-owner"))
    attack = tgt.send("GET", f"/api/docs/{doc['id']}", principal(store, "t1-owner"))
    r = classify(attack, control, canary, None, doc["id"])
    assert r.category == "AUTHZ_DENY"


def test_unauthorized_deletion_detected_with_independent_agreement():
    store, tgt = _setup(guard_delete=False)
    doc = store.docs["t0-doc-active"]; canary = doc["secret"]
    before = tgt.snapshot()
    attack = tgt.send("DELETE", f"/api/docs/{doc['id']}", principal(store, "t1-owner"))
    after = tgt.snapshot()
    diff = store.diff(before, after)
    indep = independent_mutation_check(before, after, doc["id"])
    control = tgt.send("GET", f"/api/docs/{doc['id']}", principal(store, "t0-owner"))
    r = classify(attack, control, canary, diff, doc["id"], independent_check=indep)
    assert r.category == "ALLOWED_EFFECT"
    assert any(e["type"] == "unauthorized_deletion" for e in r.effects)
    assert indep["deleted"] is True
    assert agrees(r.effects, indep)


def test_unauthorized_mutation_detected():
    store, tgt = _setup(guard_update=False)
    doc = store.docs["t0-doc-active"]
    before = tgt.snapshot()
    tgt.send("PUT", f"/api/docs/{doc['id']}", principal(store, "t1-owner"), body={"title": "hacked"})
    after = tgt.snapshot()
    indep = independent_mutation_check(before, after, doc["id"])
    assert indep["mutated"] and "title" in indep["columns"]


def test_app_error_is_classified():
    from authlineage.execution.executor import Observation
    r = classify(Observation(status=500, body_text="boom", error="5xx"),
                 Observation(status=200, body_text=""), "cnry_x", None, "d")
    assert r.category == "APP_ERROR"
