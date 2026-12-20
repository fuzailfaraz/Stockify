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


def classification_report_dict(y_true, y_pred, pos_label: int = 1) -> dict:
    """Compute accuracy, macro-F1, class-1 precision/recall, confusion counts, and cost = FP + 3*FN."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    cost = int(fp + FN_COST_WEIGHT * fn)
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


def compute_trust_score(
    hit_rate: float,
    baseline_rate: float,
    n_cases: int,
    min_cases: int = 30,
) -> dict:
    """Assign High / Medium / Low trust score relative to baseline (PRD M9)."""
    edge = hit_rate - baseline_rate
    if n_cases < min_cases or edge <= 0.01:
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
    }
