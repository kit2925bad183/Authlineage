"""Acceptance (Phase 4 §F7 SRE): on the planted fixture suite, all positives MATCH, all hard negatives
REJECT, uninstantiable ABSTAIN."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.execution.executor import InProcessTarget
from authlineage.sre.sre import match
from authlineage.witness.witness import AuthzClass, OpDescriptor, build_witness


def _read_witness():
    def tgt(spec):
        s = seed_store(); return s, InProcessTarget(make_app(spec, s), s)
    sv, tv = tgt(ReleaseSpec(name="v", guard_read=False))
    sf, tf = tgt(ReleaseSpec(name="f", guard_read=True))
    tid = "t0-doc-active"; canary = sf.docs[tid]["secret"]; sv.docs[tid]["secret"] = canary
    op = OpDescriptor(kind="read", resource_type="doc")
    return build_witness(tv, tf, "GET", "/api/docs/{id}", op,
                         AuthzClass("owner", "t0-owner", tid),
                         [AuthzClass("other", "t1-owner", tid)], canary, tid)


def _later(**kw):
    s = seed_store(); w = _read_witness(); s.docs["t0-doc-active"]["secret"] = w.canary
    return w, InProcessTarget(make_app(ReleaseSpec(name="later", **kw), s), s)


def test_positive_unchanged_renamed_moved_all_match():
    w, tf = _later(renamed_read_route="/api/documents/{id}", moved_read_route="/api/v2/docs/{id}")
    res = match(tf, w, [("GET", "/api/docs/{did}"), ("GET", "/api/documents/{did}"), ("GET", "/api/v2/docs/{did}")])
    assert res.outcome == "MATCHED"
    assert len(res.matched) == 3


def test_bulk_endpoint_matches():
    w, tf = _later(bulk_get_route="/api/docs/bulk_get")
    res = match(tf, w, [("POST", "/api/docs/bulk_get")])
    assert res.outcome == "MATCHED"


def test_hard_negative_duplicate_rejected():
    w, tf = _later(duplicate_route=True)
    res = match(tf, w, [("POST", "/api/docs/{did}/duplicate")])
    assert res.outcome == "NOT_FOUND_VERIFIED"
    assert all(c.decision == "REJECT" for c in res.all_candidates)


def test_uninstantiable_abstains():
    w, tf = _later()
    res = match(tf, w, [("GET", "/api/docs")])   # list route, no object id
    assert res.outcome == "ABSTAIN"
