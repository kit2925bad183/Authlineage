"""Unit tests for witness construction (M2) and semantic route equivalence (M4) on the controlled app."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.execution.executor import InProcessTarget
from authlineage.sre.sre import match
from authlineage.witness.witness import AuthzClass, OpDescriptor, build_witness


def target(spec):
    store = seed_store()
    return store, InProcessTarget(make_app(spec, store), store)


def read_witness():
    """Witness for the read fix: other-tenant could read on vuln, denied on fixed."""
    sv, tv = target(ReleaseSpec(name="vuln", guard_read=False))
    sf, tf = target(ReleaseSpec(name="fixed", guard_read=True))
    tid = "t0-doc-active"
    canary = sf.docs[tid]["secret"]
    # NB: canary differs per store; build_witness uses the fixed store's canary for classification via
    # control on each target. For the controlled test we align canaries by seeding then overriding.
    sv.docs[tid]["secret"] = canary
    attack = [AuthzClass("other-tenant", "t1-owner", tid), AuthzClass("same-tenant-other", "t0-other", tid)]
    legit = AuthzClass("owner", "t0-owner", tid)
    op = OpDescriptor(kind="read", resource_type="doc", transition_class="none")
    w = build_witness(tv, tf, "GET", "/api/docs/{id}", op, legit, attack, canary, tid)
    return w


def test_flip_set_non_empty():
    w = read_witness()
    assert w.buildable and len(w.flip_set) >= 1
    assert any(c.label == "other-tenant" for c in w.flip_set)


def test_sre_matches_unchanged_route():
    w = read_witness()
    store, tf = target(ReleaseSpec(name="later", guard_read=True))
    tf.store.docs["t0-doc-active"]["secret"] = w.canary
    res = match(tf, w, [("GET", "/api/docs/{id}")])
    assert res.outcome == "MATCHED"


def test_sre_matches_moved_and_renamed_routes():
    w = read_witness()
    store, tf = target(ReleaseSpec(name="later", guard_read=True,
                                   moved_read_route="/api/v2/documents/{id}",
                                   renamed_read_route="/api/documents/{id}"))
    tf.store.docs["t0-doc-active"]["secret"] = w.canary
    res = match(tf, w, [("GET", "/api/v2/documents/{id}"), ("GET", "/api/documents/{id}")])
    assert res.outcome == "MATCHED"
    paths = {c.path for c in res.matched}
    assert "/api/v2/documents/{id}" in paths and "/api/documents/{id}" in paths


def test_sre_rejects_duplicate_hard_negative():
    """Duplicate route returns the doc (read-like) but CREATES a copy -> different operation -> REJECT."""
    w = read_witness()
    store, tf = target(ReleaseSpec(name="later", guard_read=True, duplicate_route=True))
    tf.store.docs["t0-doc-active"]["secret"] = w.canary
    res = match(tf, w, [("POST", "/api/docs/{id}/duplicate")])
    assert res.outcome == "NOT_FOUND_VERIFIED"
    c = res.all_candidates[0]
    assert c.decision == "REJECT" and "effect" in c.detail


def test_sre_abstains_on_uninstantiable_route():
    w = read_witness()
    store, tf = target(ReleaseSpec(name="later", guard_read=True))
    tf.store.docs["t0-doc-active"]["secret"] = w.canary
    # a list route with no object id and not a bulk endpoint cannot be instantiated -> ABSTAIN
    res = match(tf, w, [("GET", "/api/docs")])
    assert res.outcome == "ABSTAIN"
