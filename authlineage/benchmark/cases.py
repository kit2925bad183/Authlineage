"""AUTHLINEAGE-Bench (controlled / semi-synthetic portion): case generator with KNOWN ground truth.

Each case is a (fix, later-release) instance built from declarative specs, so its true label is known
by construction (no human annotation). Categories cover the Phase 4 operators plus intended changes and
non-changes. Instances are parametrised by ``seed`` (which tenant/doc, fresh canaries) to give
independent clusters for the clustered statistics.

Ground-truth fields per case:
  is_regression : bool   -- a genuine (unintended) authorization regression exists in the later release
  triage_label  : REGRESSION | INTENDED | UNCERTAIN | NO_RELAXATION
  reg_route     : the later-release route carrying the regression (for route-mapping scoring), or None
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from authlineage.benchmark.appgen import ReleaseSpec

# category -> (later-release spec kwargs, ground-truth)
CATEGORIES = {
    "REG_direct":   dict(later=dict(guard_read=False),
                         is_regression=True, triage="REGRESSION", reg_route="/api/docs/{id}",
                         evidence=dict(fix_hunk_removed=True)),
    "REG_moved":    dict(later=dict(guard_read=True, moved_read_route="/api/v2/documents/{id}", moved_read_guarded=False),
                         is_regression=True, triage="REGRESSION", reg_route="/api/v2/documents/{id}",
                         evidence=dict(relaxation_localized=True)),
    "REG_bulk":     dict(later=dict(guard_read=True, bulk_get_route="/api/docs/bulk_get", bulk_get_guarded=False),
                         is_regression=True, triage="REGRESSION", reg_route="/api/docs/bulk_get",
                         evidence=dict(relaxation_localized=True)),
    "REG_archived": dict(later=dict(guard_read=True, allow_archived_anyone=True),
                         is_regression=True, triage="REGRESSION", reg_route="/api/docs/{id}", archived=True,
                         # the read guard was modified to add an archived-state bypass -> fix hunk changed (E1)
                         evidence=dict(fix_hunk_removed=True)),
    "INTENDED":     dict(later=dict(guard_read=True, same_tenant_can_read=True),
                         is_regression=False, triage="INTENDED", reg_route=None,
                         evidence=dict(release_note_intent=True, changelog_intent=True, test_asserts_new_access=True)),
    "NOCHANGE":     dict(later=dict(guard_read=True),
                         is_regression=False, triage="NO_RELAXATION", reg_route=None, evidence=dict()),
    "UNCERTAIN":    dict(later=dict(guard_read=True, same_tenant_can_read=True),
                         is_regression=False, triage="UNCERTAIN", reg_route=None,
                         evidence=dict(commit_msg_intent=True)),   # weak single source only
}


@dataclass
class Case:
    case_id: str
    category: str
    seed: int
    tenant: str
    target_id: str
    vuln_spec: ReleaseSpec
    fixed_spec: ReleaseSpec
    later_spec: ReleaseSpec
    is_regression: bool
    triage_label: str
    reg_route: Optional[str]
    evidence: dict
    archived: bool = False


def generate(n_instances: int = 20, categories: Optional[list[str]] = None) -> list[Case]:
    cats = categories or list(CATEGORIES)
    cases: list[Case] = []
    for seed in range(n_instances):
        tenant = "t0"
        archived_default = "t0-doc-active"
        for cat in cats:
            spec = CATEGORIES[cat]
            archived = spec.get("archived", False)
            target_id = "t0-doc-archived" if archived else "t0-doc-active"
            vuln = ReleaseSpec(name=f"{cat}-vuln", guard_read=False)
            fixed = ReleaseSpec(name=f"{cat}-fixed", guard_read=True)
            later = ReleaseSpec(name=f"{cat}-later", **spec["later"])
            cases.append(Case(
                case_id=f"{cat}#{seed}", category=cat, seed=seed, tenant=tenant, target_id=target_id,
                vuln_spec=vuln, fixed_spec=fixed, later_spec=later,
                is_regression=spec["is_regression"], triage_label=spec["triage"],
                reg_route=spec["reg_route"], evidence=dict(spec["evidence"]), archived=archived))
    return cases
