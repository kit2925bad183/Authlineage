"""Evidence aggregation, source deduplication, and classification helpers (Phase 6 §3.1).

Enforces critical research constraints:
  - Release note and changelog describing the same change count as ONE documentation source.
  - Duplicate evidence records (identical content hash) do not inflate evidence counts.
  - A commit message alone is strictly classified as weak intent evidence.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from authlineage.triage.models import (
    ANTI_INTENT_TYPES,
    INTENT_TYPES,
    EvidenceItem,
)


def deduplicate_evidence(items: List[EvidenceItem]) -> List[EvidenceItem]:
    """Deduplicates evidence items based on content hash to prevent artificial evidence inflation."""
    seen_hashes: Set[str] = set()
    deduped: List[EvidenceItem] = []

    for item in items:
        h = item.content_hash or item.compute_content_hash()
        item.content_hash = h
        if h not in seen_hashes:
            seen_hashes.add(h)
            deduped.append(item)

    return deduped


def count_independent_doc_sources(items: List[EvidenceItem]) -> int:
    """Counts independent documentation sources.
    
    CRITICAL RULE:
      Release notes and changelogs describing the same release or change count as
      ONE documentation source, as changelogs are frequently copied from release notes.
    """
    has_release_note = any(e.evidence_type == "release_note" and e.verified for e in items)
    has_changelog = any(e.evidence_type == "changelog" and e.verified for e in items)

    # Release note + changelog count as 1 documentation source
    if has_release_note or has_changelog:
        return 1

    return 0


def group_evidence(items: List[EvidenceItem]) -> Dict[str, List[EvidenceItem]]:
    """Groups verified evidence items into structural categories for triage evaluation."""
    deduped = deduplicate_evidence(items)
    grouped: Dict[str, List[EvidenceItem]] = {
        "anti_intent": [],
        "executable_test": [],
        "documentation": [],
        "commit": [],
        "other": [],
    }

    for item in deduped:
        if not item.verified:
            continue

        if item.evidence_type in ANTI_INTENT_TYPES:
            grouped["anti_intent"].append(item)
        elif item.evidence_type == "test_asserts_new_access":
            grouped["executable_test"].append(item)
        elif item.evidence_type in ("release_note", "changelog"):
            grouped["documentation"].append(item)
        elif item.evidence_type == "commit_msg":
            grouped["commit"].append(item)
        else:
            grouped["other"].append(item)

    return grouped


def legacy_evidence_to_items(legacy_evidence: Any) -> List[EvidenceItem]:
    """Converts legacy Evidence object or dictionary into strongly typed EvidenceItem list."""
    items: List[EvidenceItem] = []

    # If it's a dict
    data: Dict[str, Any] = {}
    if isinstance(legacy_evidence, dict):
        data = legacy_evidence
    elif hasattr(legacy_evidence, "__dict__"):
        data = legacy_evidence.__dict__

    mapping = {
        "fix_hunk_removed": ("fix_hunk_removed", "Authorization fix hunk was modified or deleted"),
        "relaxation_localized": ("relaxation_localized", "Authorization relaxation is localized to this specific endpoint"),
        "later_fix_restored": ("later_fix_restored", "A subsequent release restored the original access restriction"),
        "test_asserts_new_access": ("test_asserts_new_access", "Automated test suite explicitly asserts the newly relaxed access"),
        "release_note_intent": ("release_note", "Official release note documents the policy relaxation"),
        "changelog_intent": ("changelog", "Project changelog documents the policy change"),
        "commit_msg_intent": ("commit_msg", "Commit message mentions policy modification"),
    }

    for key, (ev_type, desc) in mapping.items():
        if data.get(key):
            item = EvidenceItem(
                evidence_id=f"ev_{ev_type}",
                evidence_type=ev_type,
                description=desc,
                verified=True,
                provenance={"source": "benchmark_spec", "key": key},
            )
            item.content_hash = item.compute_content_hash()
            items.append(item)

    return items
