"""Deterministic controlled benchmark case generator (Phase 7 §4.4).

Ensures:
  - Isolated PRNG state per benchmark case (no global mutable random state)
  - Deterministic derivation from a single master seed
  - Equal representation across all seven categories
  - Reproducible manifest creation
"""
from __future__ import annotations

import hashlib
import random
from typing import List, Optional

from authlineage.benchmark.appgen import ReleaseSpec
from authlineage.benchmark.case_models import (
    BENCHMARK_CATEGORIES,
    BenchmarkCase,
)
from authlineage.benchmark.ground_truth import get_ground_truth


def derive_instance_seed(master_seed: int, category: str, index: int) -> int:
    """Deterministically derives an integer instance seed from master seed and coordinates."""
    token = f"{master_seed}:{category}:{index}".encode("utf-8")
    digest = hashlib.sha256(token).hexdigest()
    return int(digest[:8], 16)


def generate_benchmark_cases(
    n_instances: int = 3,
    master_seed: int = 42,
    categories: Optional[List[str]] = None,
) -> List[BenchmarkCase]:
    """Generates N instances across requested categories using isolated pseudo-random state.
    
    Args:
        n_instances: Number of instances per category (default 3 -> 21 total cases).
        master_seed: Master integer seed ensuring deterministic reproduction.
        categories: Optional category subset (defaults to all 7 categories).
    """
    cats = categories or list(BENCHMARK_CATEGORIES)
    cases: List[BenchmarkCase] = []

    for index in range(n_instances):
        for cat in cats:
            instance_seed = derive_instance_seed(master_seed, cat, index)
            rng = random.Random(instance_seed)

            gt = get_ground_truth(cat)
            archived = gt["archived"]
            target_id = "t0-doc-archived" if archived else "t0-doc-active"
            tenant = "t0"

            vuln_spec = ReleaseSpec(name=f"{cat}-vuln", guard_read=False)
            fixed_spec = ReleaseSpec(name=f"{cat}-fixed", guard_read=True)
            later_spec = ReleaseSpec(name=f"{cat}-later", **gt["later_spec_kwargs"])

            routes = [
                "/api/docs/{id}",
                "/api/docs",
                "/api/docs/export",
            ]
            if gt["later_spec_kwargs"].get("moved_read_route"):
                routes.append(gt["later_spec_kwargs"]["moved_read_route"])
            if gt["later_spec_kwargs"].get("bulk_get_route"):
                routes.append(gt["later_spec_kwargs"]["bulk_get_route"])

            case = BenchmarkCase(
                case_id=f"{cat}#{index:03d}_{instance_seed:08x}",
                instance_seed=instance_seed,
                category=cat,
                tenant=tenant,
                target_id=target_id,
                vuln_spec=vuln_spec,
                fixed_spec=fixed_spec,
                later_spec=later_spec,
                release_history=[f"{cat}-vuln", f"{cat}-fixed", f"{cat}-later"],
                route_inventory=routes,
                principal_config={
                    "owner": f"{tenant}-owner",
                    "other": f"{tenant}-other",
                    "admin": f"{tenant}-admin",
                },
                resource_config={
                    "doc_id": target_id,
                    "archived": archived,
                },
                witness_definition={
                    "operation": "read",
                    "route": "/api/docs/{id}",
                    "method": "GET",
                    "target_id": target_id,
                },
                expected_sre_mapping=gt["expected_sre_mapping"],
                expected_triage_label=gt["triage_label"],
                expected_regression_status=gt["is_regression"],
                expected_first_affected_release=gt["expected_first_affected_release"],
                evidence_pack=dict(gt["evidence"]),
                expected_localization_result=gt["expected_localization_result"],
                reproduction_metadata={
                    "master_seed": master_seed,
                    "instance_index": index,
                    "instance_seed": instance_seed,
                },
                archived=archived,
            )
            cases.append(case)

    return cases

