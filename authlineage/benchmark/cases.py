"""AUTHLINEAGE-Bench (controlled / semi-synthetic portion): case definitions and generator.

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
from typing import List, Optional

from authlineage.benchmark.appgen import ReleaseSpec
from authlineage.benchmark.case_models import BenchmarkCase
from authlineage.benchmark.generators import generate_benchmark_cases
from authlineage.benchmark.ground_truth import get_ground_truth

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
                         evidence=dict(fix_hunk_removed=True)),
    "INTENDED":     dict(later=dict(guard_read=True, same_tenant_can_read=True),
                         is_regression=False, triage="INTENDED", reg_route=None,
                         evidence=dict(release_note_intent=True, changelog_intent=True, test_asserts_new_access=True)),
    "NOCHANGE":     dict(later=dict(guard_read=True),
                         is_regression=False, triage="NO_RELAXATION", reg_route=None, evidence=dict()),
    "UNCERTAIN":    dict(later=dict(guard_read=True, same_tenant_can_read=True),
                         is_regression=False, triage="UNCERTAIN", reg_route=None,
                         evidence=dict(commit_msg_intent=True)),
}


@dataclass
class Case:
    """Legacy Case dataclass preserving backwards compatibility with Phase 5/6 harnesses."""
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

    def to_benchmark_case(self) -> BenchmarkCase:
        """Converts legacy Case into strongly typed BenchmarkCase."""
        return BenchmarkCase(
            case_id=self.case_id,
            instance_seed=self.seed,
            category=self.category,
            tenant=self.tenant,
            target_id=self.target_id,
            vuln_spec=self.vuln_spec,
            fixed_spec=self.fixed_spec,
            later_spec=self.later_spec,
            release_history=[self.vuln_spec.name, self.fixed_spec.name, self.later_spec.name],
            route_inventory=["/api/docs/{id}", "/api/docs", "/api/docs/export"],
            principal_config={"owner": f"{self.tenant}-owner", "other": f"{self.tenant}-other"},
            resource_config={"doc_id": self.target_id, "archived": self.archived},
            witness_definition={"operation": "read", "route": "/api/docs/{id}", "target_id": self.target_id},
            expected_sre_mapping=self.reg_route,
            expected_triage_label=self.triage_label,
            expected_regression_status=self.is_regression,
            expected_first_affected_release="later" if self.is_regression else None,
            evidence_pack=dict(self.evidence),
            expected_localization_result="LOCALIZED" if self.is_regression else "NO_REGRESSION_OBSERVED",
            archived=self.archived,
        )


def generate(n_instances: int = 20, categories: Optional[list[str]] = None) -> list[Case]:
    """Generates legacy Case objects for benchmark evaluation."""
    cats = categories or list(CATEGORIES)
    cases: list[Case] = []
    for seed in range(n_instances):
        tenant = "t0"
        for cat in cats:
            spec = CATEGORIES[cat]
            archived = spec.get("archived", False)
            target_id = "t0-doc-archived" if archived else "t0-doc-active"
            vuln = ReleaseSpec(name=f"{cat}-vuln", guard_read=False)
            fixed = ReleaseSpec(name=f"{cat}-fixed", guard_read=True)
            later = ReleaseSpec(name=f"{cat}-later", **spec["later"])
            cases.append(Case(
                case_id=f"{cat}#{seed}",
                category=cat,
                seed=seed,
                tenant=tenant,
                target_id=target_id,
                vuln_spec=vuln,
                fixed_spec=fixed,
                later_spec=later,
                is_regression=spec["is_regression"],
                triage_label=spec["triage"],
                reg_route=spec["reg_route"],
                evidence=dict(spec["evidence"]),
                archived=archived,
            ))
    return cases
