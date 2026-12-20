"""M6: Forecasting (SMA/WMA/EMA/Lag Regression) & Anomaly Alerts (IQR & Isolation Forest, Lab 12)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

from src.config import FIGURES_DIR, INDEX_SYMBOL, PROCESSED_DIR, RANDOM_STATE, TEST_START, TRAIN_END, VAL_END, VAL_START
from src.metrics import forecast_metrics


def _wma_series(s: pd.Series, window: int) -> pd.Series:
    weights = np.arange(1, window + 1, dtype=float)
    weights /= weights.sum()
    return s.rolling(window).apply(lambda x: float(np.dot(x, weights)), raw=True)


def run_m6_forecast_anomaly() -> dict:
    """Forecast KSE-100 & stock closes/returns and evaluate IQR + Isolation Forest anomalies."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    px = pd.read_csv(PROCESSED_DIR / "daily_returns.csv", parse_dates=["date"])
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    events_df = pd.read_csv(PROCESSED_DIR / "events.csv", parse_dates=["date"])

    # --- 1. Index Close Forecasting (predict close_t using info up to t-1) ---
    y = mkt["adj_close"].copy()
    preds = pd.DataFrame({"date": mkt["date"], "actual": y})
    preds["Yesterday (shift 1)"] = y.shift(1)
    preds["Last week (shift 5)"] = y.shift(5)
    preds["SMA(5)"] = y.shift(1).rolling(5).mean()
    preds["SMA(10)"] = y.shift(1).rolling(10).mean()
    preds["WMA(5)"] = _wma_series(y.shift(1), 5)
    preds["EMA(alpha=0.3)"] = y.shift(1).ewm(alpha=0.3, adjust=False).mean()
    preds["EMA(alpha=0.5)"] = y.shift(1).ewm(alpha=0.5, adjust=False).mean()

    # Lag Regression with lag1 and lag5 fitted strictly on TRAIN
    reg_df = pd.DataFrame({"y": y, "lag1": y.shift(1), "lag5": y.shift(5), "date": mkt["date"]}).dropna()
    tr_reg = reg_df[reg_df["date"] <= pd.Timestamp(TRAIN_END)]
    lr = LinearRegression().fit(tr_reg[["lag1", "lag5"]], tr_reg["y"])
    preds["Lag Regression (1,5)"] = np.nan
    preds.loc[reg_df.index, "Lag Regression (1,5)"] = lr.predict(reg_df[["lag1", "lag5"]])

    val_mask = (preds["date"] >= pd.Timestamp(VAL_START)) & (preds["date"] <= pd.Timestamp(VAL_END))
    test_mask = preds["date"] >= pd.Timestamp(TEST_START)

    methods = [c for c in preds.columns if c not in ("date", "actual")]
    fc_rows = []
    for m in methods:
        vm = forecast_metrics(preds.loc[val_mask, "actual"], preds.loc[val_mask, m])
        tm = forecast_metrics(preds.loc[test_mask, "actual"], preds.loc[test_mask, m])
        fc_rows.append({
            "series": INDEX_SYMBOL,
            "method": m,
            "val_mae": round(vm["mae"], 2),
            "val_rmse": round(vm["rmse"], 2),
            "test_mae": round(tm["mae"], 2),
            "test_rmse": round(tm["rmse"], 2),
        })
    fc_df = pd.DataFrame(fc_rows).sort_values("val_mae").reset_index(drop=True)
    fc_df.to_csv(PROCESSED_DIR / "m6_forecast_kse100.csv", index=False)

    # Also evaluate per-stock Yesterday vs SMA(5) vs EMA(0.5) on TEST MAE
    stk_fc_rows = []
    for sym, grp in px[px["symbol"] != INDEX_SYMBOL].groupby("symbol"):
        g = grp.sort_values("date").copy()
        g["y_hat_yest"] = g["adj_close"].shift(1)
        g["y_hat_sma5"] = g["adj_close"].shift(1).rolling(5).mean()
        g["y_hat_ema05"] = g["adj_close"].shift(1).ewm(alpha=0.5, adjust=False).mean()
        tg = g[g["date"] >= pd.Timestamp(TEST_START)]
        m_y = forecast_metrics(tg["adj_close"], tg["y_hat_yest"])["mae"]
        m_s = forecast_metrics(tg["adj_close"], tg["y_hat_sma5"])["mae"]
        m_e = forecast_metrics(tg["adj_close"], tg["y_hat_ema05"])["mae"]
        stk_fc_rows.append({
            "symbol": sym,
            "test_mae_yesterday": round(m_y, 3),
            "test_mae_sma5": round(m_s, 3),
            "test_mae_ema05": round(m_e, 3),
        })
    pd.DataFrame(stk_fc_rows).to_csv(PROCESSED_DIR / "m6_forecast_stocks.csv", index=False)

    # --- 2. Anomaly Detection (Lab 12 IQR on 10-day MA residual + Isolation Forest) ---
    anom = mkt[["date", "adj_close", "ret", "vol5", "vol_ratio"]].copy()
    anom["expected_10d"] = anom["adj_close"].shift(1).rolling(10).mean()
    anom["residual"] = anom["adj_close"] - anom["expected_10d"]
    anom["residual_pct"] = anom["residual"] / anom["expected_10d"]

    cal_mask = (anom["date"] <= pd.Timestamp(TRAIN_END)) & anom["residual_pct"].notna()
    q1 = float(anom.loc[cal_mask, "residual_pct"].quantile(0.25))
    q3 = float(anom.loc[cal_mask, "residual_pct"].quantile(0.75))
    iqr = q3 - q1

    for mult_name, mult in (("1_5", 1.5), ("5_0", 5.0)):
        lo, hi = q1 - mult * iqr, q3 + mult * iqr
        anom[f"flag_iqr_{mult_name}"] = ((anom["residual_pct"] < lo) | (anom["residual_pct"] > hi)).astype(int)

    # Isolation Forest (fit on TRAIN only, contamination=0.02)
    iso_cols = ["ret", "vol5", "vol_ratio", "residual_pct"]
    iso_tr_mask = (anom["date"] <= pd.Timestamp(TRAIN_END)) & anom[iso_cols].notna().all(axis=1)
    iso_all_mask = anom[iso_cols].notna().all(axis=1)
    iso = IsolationForest(contamination=0.02, random_state=RANDOM_STATE)
    iso.fit(anom.loc[iso_tr_mask, iso_cols])
    anom["flag_isoforest"] = 0
    anom.loc[iso_all_mask, "flag_isoforest"] = (iso.predict(anom.loc[iso_all_mask, iso_cols]) == -1).astype(int)

    # Known macro/market shock window (+-2 calendar days around events.csv dates)
    shock_dates = events_df[events_df["event_type"].isin(["budget_day", "sbp_day", "imf_event", "election_political", "circuit_breaker"])]["date"].tolist()
    anom["near_known_event"] = anom["date"].apply(
        lambda d: int(any(abs((d - sd).days) <= 2 for sd in shock_dates))
    )

    anom_eval = []
    for col in ("flag_iqr_1_5", "flag_iqr_5_0", "flag_isoforest"):
        sub = anom.dropna(subset=["residual_pct"])
        tp = int(((sub[col] == 1) & (sub["near_known_event"] == 1)).sum())
        fp = int(((sub[col] == 1) & (sub["near_known_event"] == 0)).sum())
        fn = int(((sub[col] == 0) & (sub["near_known_event"] == 1)).sum())
        anom_eval.append({
            "detector": col,
            "total_flagged": int((sub[col] == 1).sum()),
            "tp_near_event": tp,
            "fp": fp,
            "fn": fn,
            "precision_vs_event": round(tp / max(tp + fp, 1), 4),
        })
    anom_eval_df = pd.DataFrame(anom_eval)
    anom_eval_df.to_csv(PROCESSED_DIR / "m6_anomaly_eval.csv", index=False)
    anom.to_csv(PROCESSED_DIR / "m6_anomalies_daily.csv", index=False)

    # Plot anomaly residuals + flags
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(anom["date"], anom["residual_pct"] * 100, color="#334155", linewidth=0.8, label="10d MA Residual (%)")
    ax.axhline((q3 + 1.5 * iqr) * 100, color="#f59e0b", linestyle="--", linewidth=1, label="1.5x IQR Fence")
    ax.axhline((q1 - 1.5 * iqr) * 100, color="#f59e0b", linestyle="--", linewidth=1)
    ext = anom[anom["flag_iqr_5_0"] == 1]
    ax.scatter(ext["date"], ext["residual_pct"] * 100, color="#dc2626", s=28, zorder=5, label="5.0x IQR Extreme")
    ax.set_title("M6 Anomaly Alerts: KSE-100 Residual vs. 10-Day Moving Average (%)")
    ax.set_ylabel("Residual (%)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m6_anomaly_residuals.png", dpi=150)
    plt.close(fig)

    print("M6 Forecast & Anomalies complete:")
    print(fc_df.to_string(index=False))
    print("\nAnomaly Eval vs Known Pakistan Events:")
    print(anom_eval_df.to_string(index=False))
    return {"forecast": fc_df, "anomaly_eval": anom_eval_df, "anomalies": anom}


if __name__ == "__main__":
    run_m6_forecast_anomaly()
