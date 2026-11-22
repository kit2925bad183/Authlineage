"""Integration tests validating that SRE matching probes with LEGITIMATE principals only (Phase 5 §5, §13).

CRITICAL RESEARCH INTEGRITY VERIFICATION:
  Proves via a recording execution spy that no attack principal from the witness
  or flip set is EVER dispatched during candidate route matching.
"""
import pytest

from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.execution.executor import InProcessTarget
from authlineage.sre.probing import RecordingExecutionTarget
from authlineage.sre.sre import match
from tests.fixtures.sre.app_fixtures import make_standard_witness


def test_sre_dispatches_only_legitimate_principals():
    """Verifies that all probes sent by SRE use ONLY legitimate principals."""
    witness, store, _, _ = make_standard_witness()
    store.docs[witness.target_id]["secret"] = witness.canary

    spec = ReleaseSpec(name="later_test", renamed_read_route="/api/documents/{id}")
    raw_target = InProcessTarget(make_app(spec, store), store)
    spy_target = RecordingExecutionTarget(raw_target)

    candidates = [
        ("GET", "/api/docs/{did}"),
        ("GET", "/api/documents/{did}"),
        ("POST", "/api/docs/{did}/duplicate"),
    ]

    res = match(spy_target, witness, candidates)

    # 1. Probes were actually dispatched through the spy target
    assert len(spy_target.history) > 0

    # 2. Extract legitimate and attack identifiers
    legit_uid = witness.legit.principal_uid
    attack_uids = {a.principal_uid for a in witness.attack_classes}
    flip_uids = {f.principal_uid for f in witness.flip_set}

    # 3. Assert through spy helper that ONLY legitimate principals were used
    spy_target.assert_only_legitimate({legit_uid})

    # 4. Explicitly verify no attack principal was ever in the history
    for entry in spy_target.history:
        caller = entry["principal_username"] or entry["principal_label"]
        assert caller == legit_uid, f"Probed with unexpected principal '{caller}'!"
        assert caller not in attack_uids, f"Research Integrity Violation: Probed with attack principal '{caller}'!"
        assert caller not in flip_uids, f"Research Integrity Violation: Probed with flip set principal '{caller}'!"

