"""252-day return-correlation diversification checker (Phase 2)."""

import numpy as np
import pandas as pd

from src.config import INDEX_SYMBOL, PROCESSED_DIR


def compute_252d_correlation_and_vol(lookback: int = 252) -> tuple[pd.DataFrame, pd.Series]:
    """Compute pairwise daily-return correlation matrix over the last `lookback` trading days."""
    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"])
    stk = stk[stk["symbol"] != INDEX_SYMBOL].sort_values(["date", "symbol"])
    ret_wide = stk.pivot(index="date", columns="symbol", values="ret").dropna(how="all").tail(lookback)
    corr = ret_wide.corr()
    ann_vol = ret_wide.std() * np.sqrt(252)
    corr.to_csv(PROCESSED_DIR / "stock_corr_252d.csv")
    return corr, ann_vol


def evaluate_diversification(
    symbols: list[str],
    weights: list[float] | None = None,
    lookback: int = 252,
) -> dict:
    """Evaluate portfolio spread using average pairwise 252d return correlation and combined swing."""
    if len(symbols) < 2:
        return {
            "avg_correlation": None,
            "label": "Add at least 2 stocks to check spread",
            "group_swing_pct": None,
            "note": "Cut-offs (>=0.50, 0.30-0.50, <0.30) are starting rules of thumb.",
        }

    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"])
    sub = stk[stk["symbol"].isin(symbols)].pivot(index="date", columns="symbol", values="ret").dropna().tail(lookback)
    cols = [s for s in symbols if s in sub.columns]
    sub = sub[cols]
    corr = sub.corr().values
    n = len(cols)
    upper_vals = [corr[i, j] for i in range(n) for j in range(i + 1, n)]
    avg_corr = float(np.mean(upper_vals))

    w = np.ones(n) / n if weights is None else np.asarray(weights, dtype=float)
    w = w / w.sum()
    port_ret = sub.values @ w
    group_swing_pct = float(np.std(port_ret, ddof=1) * np.sqrt(252) * 100)

    if avg_corr >= 0.50:
        label = "These move together a lot"
    elif avg_corr >= 0.30:
        label = "Some spread"
    else:
        label = "Good spread"

    return {
        "symbols": cols,
        "n_days": len(sub),
        "avg_correlation": round(avg_corr, 4),
        "label": label,
        "group_swing_pct": round(group_swing_pct, 2),
        "note": "Starting cut-offs: >=0.50 move together a lot, 0.30-0.50 some spread, <0.30 good spread.",
    }
