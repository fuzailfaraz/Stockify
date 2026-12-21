"""Evaluation metrics, asymmetric crash cost, and Trust Score helpers."""

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    recall_score,
    root_mean_squared_error,
)
from src.config import FN_COST_WEIGHT


def classification_report_dict(y_true, y_pred, pos_label: int = 1, include_crash_cost: bool = True) -> dict:
    """Compute accuracy, macro-F1, class-1 precision/recall, confusion counts, and optional crash cost."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    cost = int(fp + FN_COST_WEIGHT * fn) if include_crash_cost else int(fp + fn)
    n = len(y_true)
    correct = int(tp + tn)
    ci_low, ci_high = wilson_interval(correct, n)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision_1": float(precision_score(y_true, y_pred, pos_label=pos_label, zero_division=0)),
        "recall_1": float(recall_score(y_true, y_pred, pos_label=pos_label, zero_division=0)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "cost": cost,
        "n_days": int(n),
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def forecast_metrics(y_true, y_pred) -> dict:
    """Compute MAE and RMSE on valid non-null pairs."""
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    mask = ~np.isnan(y_t) & ~np.isnan(y_p)
    return {
        "mae": float(mean_absolute_error(y_t[mask], y_p[mask])),
        "rmse": float(root_mean_squared_error(y_t[mask], y_p[mask])),
        "n": int(mask.sum()),
    }


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval for k successes in n trials."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(float(max(0.0, center - half)), 4), round(float(min(1.0, center + half)), 4))


def beats_baseline_statistically(correct: int, n: int, baseline_rate: float, z_thresh: float = 1.645) -> bool:
    """Return True only if n >= 30 and accuracy beats baseline_rate with one-sided 95% confidence."""
    if n < 30 or baseline_rate <= 0.0 or baseline_rate >= 1.0:
        return False
    p_hat = correct / n
    if p_hat <= baseline_rate:
        return False
    se = float(np.sqrt(baseline_rate * (1.0 - baseline_rate) / n))
    return ((p_hat - baseline_rate) / se) >= z_thresh


def compute_trust_score(
    hit_rate: float,
    baseline_rate: float,
    n_cases: int,
    min_cases: int = 30,
) -> dict:
    """Assign High / Medium / Low trust score relative to baseline (PRD M9)."""
    edge = hit_rate - baseline_rate
    correct = int(round(hit_rate * n_cases))
    ci_low, ci_high = wilson_interval(correct, n_cases)
    if n_cases < min_cases or edge <= 0.01 or not beats_baseline_statistically(correct, n_cases, baseline_rate):
        tier = "Low"
    elif edge >= 0.06:
        tier = "High"
    else:
        tier = "Medium"
    return {
        "tier": tier,
        "hit_rate": round(float(hit_rate), 4),
        "baseline_rate": round(float(baseline_rate), 4),
        "edge": round(float(edge), 4),
        "n_cases": int(n_cases),
        "ci_low": ci_low,
        "ci_high": ci_high,
    }
