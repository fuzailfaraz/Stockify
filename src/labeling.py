"""Event labeling and basket construction helpers (leak-free)."""

import numpy as np
import pandas as pd
from src.config import EVENT_LABELS, INDEX_EVENT_BINS, INDEX_SYMBOL, TRAIN_END


def label_index_returns(ret_series: pd.Series) -> pd.Series:
    """Label KSE-100 daily returns using fixed PRD Section 8.7 thresholds."""
    return pd.cut(
        ret_series,
        bins=INDEX_EVENT_BINS,
        labels=EVENT_LABELS,
        include_lowest=True,
    ).astype("object")


def compute_stock_quantile_thresholds(
    df: pd.DataFrame,
    train_end: str = TRAIN_END,
    low_q: float = 0.05,
    high_q: float = 0.95,
) -> dict[str, tuple[float, float]]:
    """Compute per-symbol BigDrop / BigRise return quantiles on the training period only."""
    train = df[df["date"] <= pd.Timestamp(train_end)]
    thresholds: dict[str, tuple[float, float]] = {}
    for sym, grp in train.groupby("symbol"):
        if sym == INDEX_SYMBOL:
            thresholds[sym] = (-0.02, 0.02)
            continue
        r = grp["ret"].dropna()
        if len(r) < 20:
            thresholds[sym] = (-0.02, 0.02)
            continue
        lo = min(float(r.quantile(low_q)), -0.0051)
        hi = max(float(r.quantile(high_q)), 0.0051)
        thresholds[sym] = (lo, hi)
    return thresholds


def assign_event_labels(
    df: pd.DataFrame,
    thresholds: dict[str, tuple[float, float]] | None = None,
    use_fixed_for_all: bool = False,
) -> pd.Series:
    """Assign BigDrop/Drop/Flat/Rise/BigRise labels per row."""
    if use_fixed_for_all or thresholds is None:
        return label_index_returns(df["ret"])

    labels = pd.Series(index=df.index, dtype="object")
    for sym, idx in df.groupby("symbol").groups.items():
        r = df.loc[idx, "ret"]
        if sym == INDEX_SYMBOL:
            labels.loc[idx] = label_index_returns(r)
        else:
            lo, hi = thresholds.get(sym, (-0.02, 0.02))
            bins = [-1.0, lo, -0.005, 0.005, hi, 10.0]
            labels.loc[idx] = pd.cut(r, bins=bins, labels=EVENT_LABELS, include_lowest=True).astype("object")
    return labels


def build_daily_basket(df: pd.DataFrame, item_col: str = "event") -> pd.DataFrame:
    """Build boolean day x item matrix (`<SYMBOL>_<EVENT>`) as in Lab 3."""
    valid = df.dropna(subset=[item_col]).copy()
    valid["item"] = valid["symbol"].astype(str) + "_" + valid[item_col].astype(str)
    valid["present"] = True
    basket = valid.pivot_table(
        index="date",
        columns="item",
        values="present",
        aggfunc="max",
        fill_value=False,
    )
    return basket.astype(bool).sort_index()


def build_lagged_predictive_basket(basket: pd.DataFrame, target_prefix: str = "KSE100_") -> pd.DataFrame:
    """Create yesterday (`Y_*`) vs today (`T_*`) boolean basket for next-day rules (PRD M2)."""
    y_items = basket.shift(1).iloc[1:].copy()
    y_items.columns = [f"Y_{c}" for c in y_items.columns]

    t_cols = [c for c in basket.columns if c.startswith(target_prefix)]
    t_items = basket.iloc[1:][t_cols].copy()
    t_items.columns = [f"T_{c}" for c in t_items.columns]

    combined = pd.concat([y_items, t_items], axis=1).astype(bool)
    return combined
