"""Tests for 252-day correlation-based diversification checker."""

from src.diversification import evaluate_diversification


def test_diversification_checker_labels_and_swing():
    res = evaluate_diversification(["OGDC", "PPL", "NESTLE"])
    assert res["n_days"] > 100
    assert res["label"] in ("These move together a lot", "Some spread", "Good spread")
    assert res["group_swing_pct"] > 0
