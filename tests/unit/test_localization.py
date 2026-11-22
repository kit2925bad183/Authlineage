"""Unit tests for bisection localization (M7), including an unbuildable commit."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authlineage.localization.localize import localize


def test_finds_first_allowed_release():
    rels = [f"r{i}" for i in range(8)]       # allowed starting at r5
    res = localize(rels, lambda r: int(r[1:]) >= 5, "r0", "r7")
    assert res.first_bad == "r5" and res.builds <= 4


def test_skips_unbuildable_commit():
    rels = [f"r{i}" for i in range(8)]
    def verdict(r):
        if r == "r4":
            return None                       # unbuildable -> skip
        return int(r[1:]) >= 5
    res = localize(rels, verdict, "r0", "r7")
    # r4 (between last-denied r3 and first-allowed r5) is unbuildable -> honest ambiguous range, not a
    # false pinpoint. The suspect range must bracket the true transition and record the skip.
    assert "r4" in res.skipped
    lo, hi = res.search_range
    assert lo in ("r3",) and hi in ("r5",)
    assert res.first_bad is None   # cannot pinpoint across an unbuildable commit


def test_adjacent_good_bad_returns_bad():
    res = localize(["a", "b"], lambda r: r == "b", "a", "b")
    assert res.first_bad == "b" and res.builds == 0
