import math
import pytest
from kappa import cohen_kappa


def test_perfect_agreement():
    assert cohen_kappa(["A", "B", "A"], ["A", "B", "A"]) == pytest.approx(1.0)


def test_textbook_example():
    # 50 cases: both yes 20, A yes/B no 5, A no/B yes 10, both no 15 -> po=0.7, pe=0.5 -> kappa=0.4
    a = ["Y"] * 20 + ["Y"] * 5 + ["N"] * 10 + ["N"] * 15
    b = ["Y"] * 20 + ["N"] * 5 + ["Y"] * 10 + ["N"] * 15
    assert cohen_kappa(a, b) == pytest.approx(0.4)


def test_degenerate_cases():
    assert cohen_kappa(["A", "A"], ["A", "B"]) == pytest.approx(0.0)   # po = pe = 0.5
    assert cohen_kappa(["A", "A"], ["B", "B"]) == pytest.approx(0.0)   # po = pe = 0
    assert math.isnan(cohen_kappa(["A", "A"], ["A", "A"])) is False    # identical constant -> 1.0


def test_length_mismatch():
    with pytest.raises(ValueError):
        cohen_kappa(["A"], ["A", "B"])
