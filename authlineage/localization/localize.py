"""M7 — evidence-based regression localization (Phase 4 §D3).

Bisection over an ordered list of releases to find the first one where the flip-set class is ALLOWED,
skipping unbuildable releases. This is standard bisection (git-bisect-style); it is NOT claimed as a
novel algorithm. Returns the first-bad release, the search range, skipped releases and the build count.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class LocalizationResult:
    first_bad: Optional[str]
    search_range: tuple[str, str]
    skipped: list[str] = field(default_factory=list)
    builds: int = 0
    notes: str = ""


def localize(release_ids: list[str], is_allowed: Callable[[str], Optional[bool]],
             good_id: str, bad_id: str, budget: int = 64) -> LocalizationResult:
    """``is_allowed(release_id)`` -> True (regressed), False (denied), or None (unbuildable -> skip).

    Assumes a monotone transition from denied (at good) to allowed (at bad) along ``release_ids``.
    """
    order = {r: i for i, r in enumerate(release_ids)}
    lo, hi = order[good_id], order[bad_id]
    skipped, builds = [], 0
    while hi - lo > 1 and builds < budget:
        mid = (lo + hi) // 2
        # find a buildable release near mid (scan outward)
        cand = None
        for off in range(0, hi - lo):
            for m in (mid - off, mid + off):
                if lo < m < hi and release_ids[m] not in skipped:
                    cand = m
                    break
            if cand is not None:
                break
        if cand is None:
            break
        rid = release_ids[cand]
        builds += 1
        verdict = is_allowed(rid)
        if verdict is None:
            skipped.append(rid)
            continue
        if verdict:
            hi = cand
        else:
            lo = cand
    first_bad = release_ids[hi] if hi - lo == 1 else None
    note = "exact" if first_bad else "range not narrowed to a single commit"
    return LocalizationResult(first_bad=first_bad, search_range=(release_ids[lo], release_ids[hi]),
                              skipped=skipped, builds=builds, notes=note)
