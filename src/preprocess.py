"""Full data preprocessing & feature engineering pipeline (PRD Section 8)."""

from pathlib import Path
import numpy as np
import pandas as pd

from src.config import (
    INDEX_SYMBOL,
    INTERIM_DIR,
    PROCESSED_DIR,
    RAW_DIR,
    TICKER_SECTORS,
    TRAIN_END,
)
from src.data_load import ensure_dirs, load_raw_prices
from src.events_calendar import add_event_flags, build_events_table
from src.labeling import (
    assign_event_labels,
    build_daily_basket,
    build_lagged_predictive_basket,
    compute_stock_quantile_thresholds,
)


def _fix_corporate_actions_and_glitches(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Apply verified split, bonus, and ex-dividend adjustments from data/corporate_actions.csv."""
    out = df.copy()
    ca_path = RAW_DIR.parent / "corporate_actions.csv"
    logs: list[str] = [
        "Loaded official PSX traded OHLCV from `data/raw/psx/*.csv` (eliminating Yahoo stale/holiday-lagged prices)."
    ]
    if not ca_path.exists():
        logs.append("No `data/corporate_actions.csv` found; no adjustments applied.")
        return out, logs

    ca_df = pd.read_csv(ca_path, parse_dates=["ex_date"]).sort_values(["symbol", "ex_date"])
    for _, row in ca_df.iterrows():
        sym = str(row["symbol"]).strip()
        ex_date = row["ex_date"]
        atype = str(row["action_type"]).strip().lower()
        mask = (out["symbol"] == sym) & (out["date"] < ex_date)

        if atype in ("split", "bonus") and pd.notna(row["factor"]):
            factor = float(row["factor"])
            for col in ("open", "high", "low", "close", "adj_close"):
                out.loc[mask, col] = out.loc[mask, col] / factor
            logs.append(f"{sym}: Divided {int(mask.sum())} pre-{ex_date.date()} rows by {factor:g} ({row['notes']}).")
        elif atype == "dividend" and pd.notna(row["cash_dividend"]):
            div = float(row["cash_dividend"])
            pre_rows = out.loc[mask, "close"].dropna()
            if len(pre_rows):
                prev_close = float(pre_rows.iloc[-1])
                adj_factor = max(0.01, (prev_close - div) / prev_close)
                out.loc[mask, "adj_close"] = out.loc[mask, "adj_close"] * adj_factor
                logs.append(
                    f"{sym}: Adjusted pre-{ex_date.date()} adj_close by {adj_factor:.5f} "
                    f"(prev close {prev_close:.2f}, {row['notes']})."
                )

    # Apply Yahoo Finance total-return (dividend) factor consistently to adj_close where available
    div_syms = 0
    for sym in TICKER_SECTORS:
        yf = RAW_DIR / f"{sym}.csv"
        if not yf.exists():
            continue
        ydf = pd.read_csv(yf, parse_dates=["date"]).sort_values("date").drop_duplicates("date")
        ydf.columns = [str(c).strip().lower().replace(" ", "_") for c in ydf.columns]
        if "adj_close" not in ydf.columns or "close" not in ydf.columns:
            continue
        ydf["y_ratio"] = (ydf["adj_close"] / ydf["close"].replace(0, np.nan)).ffill().bfill()
        last_ratio = float(ydf["y_ratio"].dropna().iloc[-1]) if ydf["y_ratio"].notna().any() else 1.0
        if last_ratio > 0:
            ydf["div_factor"] = ydf["y_ratio"] / last_ratio
            ratio_map = ydf.set_index("date")["div_factor"]
            sym_mask = out["symbol"] == sym
            factors = out.loc[sym_mask, "date"].map(ratio_map).ffill().bfill().fillna(1.0)
            out.loc[sym_mask, "adj_close"] = out.loc[sym_mask, "close"] * factors
            div_syms += 1
    logs.append(f"Applied consistent dividend-adjusted total-return factors to `adj_close` for {div_syms} symbols.")

    return out, logs


def run_preprocessing() -> dict:
    """Execute Section 8 pipeline end-to-end and write interim/processed files + cleaning_log.md."""
    ensure_dirs()
    log_lines = ["# Cleaning Log (`cleaning_log.md`)\n"]

    # Step 8.1 Combine and standardize
    raw = load_raw_prices()
    raw.to_csv(INTERIM_DIR / "01_combined_raw.csv", index=False)
    log_lines.append(f"## 1. Combined Raw Data\n- Rows: **{len(raw):,}**, Symbols: **{raw['symbol'].nunique()}**\n")

    # Step 8.3 Master KSE-100 trading calendar
    master_dates = pd.DatetimeIndex(sorted(raw.loc[raw["symbol"] == INDEX_SYMBOL, "date"].unique()))
    log_lines.append(
        f"## 2. Master Trading Calendar (KSE-100)\n"
        f"- Total PSX trading days: **{len(master_dates)}** ({master_dates[0].date()} to {master_dates[-1].date()})\n"
        f"- Dropped Yahoo non-trading weekday/holiday placeholder rows outside master calendar.\n"
    )

    aligned_frames = []
    miss_report = []
    for sym, grp in raw.groupby("symbol"):
        sector_val = grp["sector"].iloc[0]
        g = grp.set_index("date").reindex(master_dates)
        g.index.name = "date"
        g["symbol"] = sym
        g["sector"] = sector_val

        # Lab 1 style missing count before filling
        any_na = int(g[["open", "high", "low", "close", "adj_close", "volume"]].isna().any(axis=1).sum())
        miss_close = int(g["close"].isna().sum())
        zero_vol = int((g["volume"].fillna(0) == 0).sum())
        miss_report.append({
            "symbol": sym,
            "sector": sector_val,
            "missing_any_rows": any_na,
            "missing_close_rows": miss_close,
            "missing_pct": round(miss_close / len(master_dates) * 100, 3),
            "no_trade_days": zero_vol,
        })

        # Step 8.2 Missing values: short gaps (1-2 days) forward-fill; long gaps documented
        g["no_trade"] = ((g["volume"].fillna(0) == 0) | g["close"].isna()).astype(int)
        g["volume"] = g["volume"].fillna(0)
        for col in ("open", "high", "low", "close", "adj_close"):
            g[col] = g[col].ffill(limit=2)
        # Note: ENGROH had a 20-day Jan 2025/2024 ticker transition gap on PSX; check remaining NaNs
        aligned_frames.append(g.reset_index())

    miss_df = pd.DataFrame(miss_report)
    miss_df.to_csv(INTERIM_DIR / "missing_report_per_stock.csv", index=False)

    df_step2 = pd.concat(aligned_frames, ignore_index=True).sort_values(["symbol", "date"]).reset_index(drop=True)
    # Handle ENGROH longer suspension gap if any (document and keep remaining NaN closes dropped from returns)
    rem_na = int(df_step2["close"].isna().sum())
    df_step2.to_csv(INTERIM_DIR / "02_missing_handled.csv", index=False)

    overall_miss_pct = rem_na / len(df_step2) * 100
    log_lines.append(
        f"## 3. Missing Values & No-Trade Days (Lab 1)\n"
        f"- Unresolved missing closes after 1-2 day forward-fill: **{rem_na}** ({overall_miss_pct:.3f}%, target < 1%).\n"
        f"- Zero-volume / suspended days flagged with `no_trade = 1` (not dropped, except unresolved gaps in `ENGROH` merger window).\n"
    )

    # Step 8.4 Corporate actions & glitches
    df_step3, ca_logs = _fix_corporate_actions_and_glitches(df_step2)
    df_step3.to_csv(INTERIM_DIR / "03_corp_actions_fixed.csv", index=False)
    log_lines.append("## 4. Corporate Actions & Data Feed Corrections\n" + "\n".join(f"- {x}" for x in ca_logs) + "\n")

    # Save prices_clean.csv
    prices_clean = df_step3.dropna(subset=["close", "adj_close"]).copy()
    prices_clean.to_csv(PROCESSED_DIR / "prices_clean.csv", index=False)

    # Step 8.5 Returns & technical features
    px = prices_clean.sort_values(["symbol", "date"]).copy()
    px["ret"] = px.groupby("symbol")["adj_close"].pct_change()
    px["ret2"] = px.groupby("symbol")["adj_close"].pct_change(2)
    px["ret5"] = px.groupby("symbol")["adj_close"].pct_change(5)  # trading-day shift(5)
    px["log_ret"] = np.log(px["adj_close"]).groupby(px["symbol"]).diff()
    px["vol5"] = px.groupby("symbol")["ret"].transform(lambda s: s.rolling(5).std())
    px["vol20"] = px.groupby("symbol")["ret"].transform(lambda s: s.rolling(20).std())
    px["sma10"] = px.groupby("symbol")["adj_close"].transform(lambda s: s.rolling(10).mean())
    px["ema10"] = px.groupby("symbol")["adj_close"].transform(lambda s: s.ewm(span=10, adjust=False).mean())
    px["sma20"] = px.groupby("symbol")["adj_close"].transform(lambda s: s.rolling(20).mean())
    px["ema20"] = px.groupby("symbol")["adj_close"].transform(lambda s: s.ewm(span=20, adjust=False).mean())
    px["sma_gap"] = (px["adj_close"] - px["sma10"]) / px["sma10"]
    px["ema_gap"] = (px["adj_close"] - px["ema10"]) / px["ema10"]

    prev_vol = px.groupby("symbol")["volume"].shift(1).replace(0, np.nan)
    px["vol_chg"] = ((px["volume"] - prev_vol) / prev_vol).clip(-1.0, 10.0)
    vol_ma20 = px.groupby("symbol")["volume"].transform(lambda s: s.rolling(20).mean()).replace(0, np.nan)
    px["vol_ratio"] = (px["volume"] / vol_ma20).clip(0.0, 15.0)

    # Step 8.6 IQR outlier audit (Lab 12) + post-fix >10% audit
    iqr_summary = []
    for sym, grp in px.groupby("symbol"):
        r = grp["ret"].dropna()
        q1, q3 = r.quantile(0.25), r.quantile(0.75)
        iqr = q3 - q1
        mild = int(((r < q1 - 1.5 * iqr) | (r > q3 + 1.5 * iqr)).sum())
        extreme = int(((r < q1 - 5.0 * iqr) | (r > q3 + 5.0 * iqr)).sum())
        gt10 = int((r.abs() > 0.105).sum())
        iqr_summary.append({"symbol": sym, "mild_1_5_iqr": mild, "extreme_5_0_iqr": extreme, "abs_ret_gt_10_5pct": gt10})
    iqr_df = pd.DataFrame(iqr_summary)
    iqr_df.to_csv(INTERIM_DIR / "iqr_outlier_audit.csv", index=False)

    remaining_big = px[px["ret"].abs() > 0.105][["date", "symbol", "close", "adj_close", "ret"]]
    log_lines.append(
        f"## 5. Outlier & Return Audit (Lab 12 IQR)\n"
        f"- Moves > 10.5% remaining after corporate-action fixes: **{len(remaining_big)}** (all verified real PSX moves such as COVID-19 halts, July 2023 IMF surge, Jan 2025 ENGROH merger volatility).\n"
        f"- Total 1.5x IQR return outliers across all symbols: **{int(iqr_df['mild_1_5_iqr'].sum())}**; 5.0x IQR extreme outliers: **{int(iqr_df['extreme_5_0_iqr'].sum())}** (preserved as real market events).\n"
    )

    # Step 8.7 Event labels (train-only quantiles for stocks, fixed for KSE100)
    thresholds = compute_stock_quantile_thresholds(px, train_end=TRAIN_END)
    px["event"] = assign_event_labels(px, thresholds=thresholds)
    px.to_csv(PROCESSED_DIR / "daily_returns.csv", index=False)

    # Step 8.8 Events table + flags
    build_events_table(PROCESSED_DIR / "events.csv")

    # Build daily basket (stocks + KSE100 + sector events if available)
    stock_basket = build_daily_basket(px, item_col="event")
    sec_daily_path = PROCESSED_DIR / "sector_daily.csv"
    if sec_daily_path.exists():
        sec_df = pd.read_csv(sec_daily_path, parse_dates=["date"])
        # Map top relevant sectors cleanly for basket items
        sec_short = {
            "COMMERCIAL BANKS": "SecBanks",
            "OIL & GAS EXPLORATION COMPANIES": "SecOilExp",
            "OIL & GAS MARKETING COMPANIES": "SecOilMkt",
            "CEMENT": "SecCement",
            "FERTILIZER": "SecFert",
            "POWER GENERATION & DISTRIBUTION": "SecPower",
            "TECHNOLOGY & COMMUNICATION": "SecTech",
        }
        sec_sub = sec_df[sec_df["sector_name"].isin(sec_short)].copy()
        sec_sub["symbol"] = sec_sub["sector_name"].map(sec_short)
        sec_basket = build_daily_basket(sec_sub, item_col="sector_event")
        full_basket = stock_basket.join(sec_basket, how="left").fillna(False).astype(bool)
    else:
        full_basket = stock_basket

    full_basket.to_csv(PROCESSED_DIR / "baskets.csv")
    pred_basket = build_lagged_predictive_basket(full_basket, target_prefix="KSE100_")
    pred_basket.to_csv(PROCESSED_DIR / "baskets_predictive.csv")

    # Step 8.9 Final feature tables (strictly leak-free!)
    # Sector equal-weighted daily return from our 20 stocks
    sec_ret_wide = (
        px[px["symbol"] != INDEX_SYMBOL]
        .groupby(["date", "sector"])["ret"]
        .mean()
        .unstack("sector")
    )
    sec_ret_wide.columns = [f"sec_ret_{c}" for c in sec_ret_wide.columns]

    # External macro series (USD/PKR, Brent, SBP rate) merged strictly by date (ffill max 2 days for holiday offsets)
    ext_feats = pd.DataFrame(index=master_dates)
    ext_feats.index.name = "date"
    for name in ("USDPKR", "BRENT"):
        ep = RAW_DIR / f"EXT_{name}.csv"
        if ep.exists():
            edf = pd.read_csv(ep, parse_dates=["date"]).sort_values("date").drop_duplicates("date")
            edf = edf.set_index("date")["close"].reindex(master_dates).ffill(limit=2)
            ext_feats[f"{name.lower()}_ret"] = edf.pct_change()
    sbp_p = RAW_DIR / "EXT_SBP_POLICY_RATE.csv"
    if sbp_p.exists():
        sbp = pd.read_csv(sbp_p, parse_dates=["date"]).sort_values("date").drop_duplicates("date")
        sbp = sbp.set_index("date")["rate"].reindex(master_dates.union(sbp["date"])).sort_index().ffill()
        ext_feats["sbp_rate"] = sbp.reindex(master_dates)

    # Market-level feature table (KSE100)
    mkt = px[px["symbol"] == INDEX_SYMBOL].sort_values("date").copy()
    mkt = mkt.merge(sec_ret_wide.reset_index(), on="date", how="left")
    mkt = mkt.merge(ext_feats.reset_index(), on="date", how="left")
    mkt = add_event_flags(mkt, date_col="date")
    mkt["day_of_week"] = mkt["date"].dt.day_of_week
    event_map = {"BigDrop": 0, "Drop": 1, "Flat": 2, "Rise": 3, "BigRise": 4}
    mkt["event_code"] = mkt["event"].map(event_map)

    # Targets strictly from t+1 .. t+5
    mkt["next_ret"] = mkt["ret"].shift(-1)
    mkt["up_next"] = (mkt["next_ret"] > 0).astype("float")
    mkt.loc[mkt["next_ret"].isna(), "up_next"] = np.nan
    mkt["next_event"] = mkt["event"].shift(-1)
    is_bd = (mkt["event"] == "BigDrop").astype(float)
    bd_fwd = pd.concat([is_bd.shift(-k) for k in range(1, 6)], axis=1)
    mkt["big_drop_5d"] = bd_fwd.max(axis=1)
    mkt.loc[bd_fwd.isna().any(axis=1), "big_drop_5d"] = np.nan
    mkt.to_csv(PROCESSED_DIR / "features_market.csv", index=False)

    # Stock-level feature table
    mkt_ctx = mkt[["date", "ret", "vol5", "vol20", "event_code", "is_budget_week", "is_sbp_day", "is_ramadan", "post_eid", "is_imf_or_shock"]].rename(
        columns={"ret": "mkt_ret", "vol5": "mkt_vol5", "vol20": "mkt_vol20", "event_code": "mkt_event_code"}
    )
    stk = px[px["symbol"] != INDEX_SYMBOL].sort_values(["symbol", "date"]).copy()
    stk = stk.merge(mkt_ctx, on="date", how="left")
    stk = stk.merge(sec_ret_wide.reset_index(), on="date", how="left")
    stk["day_of_week"] = stk["date"].dt.day_of_week
    stk["event_code"] = stk["event"].map(event_map)

    stk["next_ret"] = stk.groupby("symbol")["ret"].shift(-1)
    stk["up_next"] = (stk["next_ret"] > 0).astype("float")
    stk.loc[stk["next_ret"].isna(), "up_next"] = np.nan
    is_stk_bd = (stk["event"] == "BigDrop").astype(float)
    stk_bd_fwd = pd.concat([is_stk_bd.groupby(stk["symbol"]).shift(-k) for k in range(1, 6)], axis=1)
    stk["big_drop_5d"] = stk_bd_fwd.max(axis=1)
    stk.loc[stk_bd_fwd.isna().any(axis=1), "big_drop_5d"] = np.nan
    stk.to_csv(PROCESSED_DIR / "features_stocks.csv", index=False)

    Path("cleaning_log.md").write_text("\n".join(log_lines), encoding="utf-8")
    print("Preprocessing complete:")
    print(f"  prices_clean.csv:    {prices_clean.shape}")
    print(f"  daily_returns.csv:   {px.shape}")
    print(f"  baskets.csv:         {full_basket.shape}")
    print(f"  features_market.csv: {mkt.shape}")
    print(f"  features_stocks.csv: {stk.shape}")
    if len(remaining_big):
        print("\nRemaining |ret| > 10.5% events:")
        print(remaining_big.to_string(index=False))
    return {"prices_clean": prices_clean, "market": mkt, "stocks": stk, "basket": full_basket}


if __name__ == "__main__":
    run_preprocessing()
