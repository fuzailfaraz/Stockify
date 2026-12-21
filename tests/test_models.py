"""Tests for Phase 1 & 2 model reliability, calibration, walk-forward, and report card invariants."""

import pandas as pd
from src.config import PROCESSED_DIR


def test_walk_forward_and_calibration_outputs():
    wf = pd.read_csv(PROCESSED_DIR / "m5_walk_forward.csv")
    cal = pd.read_csv(PROCESSED_DIR / "m5_calibration.csv")
    assert len(wf) >= 6
    assert {"target", "test_year", "accuracy", "baseline", "n_days", "ci_low", "ci_high"}.issubset(wf.columns)
    assert len(cal) >= 2
    assert {"target", "prob_bin", "mean_pred_prob", "observed_rate", "brier_score"}.issubset(cal.columns)


def test_report_cards_gating_and_fields():
    rc = pd.read_csv(PROCESSED_DIR / "report_cards.csv")
    assert len(rc) == 21
    for _, r in rc.iterrows():
        assert "Price:" in str(r["abnormal_today"]) and "Volume:" in str(r["abnormal_today"])
        assert str(r["why"]).startswith("Tree ")
        if r["direction_call"] == "No clear signal":
            assert float(r["direction_prob_up"]) == 0.5
        if r["crash_watch_5d"] == "No reliable estimate":
            assert float(r["crash_prob_5d"]) == 0.0
