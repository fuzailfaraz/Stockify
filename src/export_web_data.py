"""Export all Stockify processed datasets into clean JSON bundles for the Next.js frontend."""

import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd

from src.config import INDEX_SYMBOL, PROCESSED_DIR, RAW_DIR, ROOT_DIR

WEB_DIR = ROOT_DIR / "web"
WEB_DATA_DIR = WEB_DIR / "src" / "data"
WEB_PUBLIC_DIR = WEB_DIR / "public"


def _clean_records(df: pd.DataFrame) -> list[dict]:
    """Convert DataFrame to JSON-safe list of dicts (NaN -> None, Timestamps -> ISO date)."""
    d = df.copy()
    for col in d.columns:
        if pd.api.types.is_datetime64_any_dtype(d[col]):
            d[col] = d[col].dt.strftime("%Y-%m-%d")
    d = d.replace({np.nan: None})
    records = []
    for row in d.to_dict(orient="records"):
        clean = {}
        for k, v in row.items():
            if isinstance(v, (np.integer,)):
                clean[k] = int(v)
            elif isinstance(v, (np.floating,)):
                clean[k] = None if np.isnan(v) else round(float(v), 6)
            elif isinstance(v, (np.bool_,)):
                clean[k] = bool(v)
            else:
                clean[k] = v
        records.append(clean)
    return records


def export_all() -> None:
    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    WEB_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

    # Copy logo
    logo_src = ROOT_DIR / "Stockify_Logo.png"
    if logo_src.exists():
        shutil.copy2(logo_src, WEB_PUBLIC_DIR / "stockify-logo.png")

    # 1. Core Report Cards, Trust Scores, Personalities, Sector Stats
    cards = pd.read_csv(PROCESSED_DIR / "report_cards.csv")
    trust = pd.read_csv(PROCESSED_DIR / "trust_scores.csv")
    pers = pd.read_csv(PROCESSED_DIR / "m8_stock_personalities.csv")
    k_pers = pd.read_csv(PROCESSED_DIR / "m8_personality_k_selection.csv")
    sec_stats = pd.read_csv(PROCESSED_DIR / "m1_sector_stats.csv")

    # 2. Rules, MIS, Sequences
    m2_co = pd.read_csv(PROCESSED_DIR / "m2_comovement_rules.csv").head(40)
    m2_pr = pd.read_csv(PROCESSED_DIR / "m2_predictive_rules.csv").head(30)
    m2_triv = pd.read_csv(PROCESSED_DIR / "m2_trivial_high_conf_low_lift.csv").head(10)
    m3_mis = pd.read_csv(PROCESSED_DIR / "m3_mis_rules.csv").head(35)
    m3_sens = pd.read_csv(PROCESSED_DIR / "m3_sensitivity.csv")
    m4_trans = pd.read_csv(PROCESSED_DIR / "m4_transition_matrix.csv", index_col=0)
    m4_funnel = pd.read_csv(PROCESSED_DIR / "m4_funnel_3drops.csv")
    m4_3g = pd.read_csv(PROCESSED_DIR / "m4_3grams_ending_bigdrop.csv").head(12)
    m4_sec_seq = pd.read_csv(PROCESSED_DIR / "m4_sector_crash_sequences.csv").head(10)

    # 3. Classification, Forecast, Anomaly, KNN, Phase 2 Walk-Forward / Calibration / Corr / Track Record
    m5_cmp = pd.read_csv(PROCESSED_DIR / "m5_model_comparison.csv")
    m5_ig = pd.read_csv(PROCESSED_DIR / "m5_information_gain.csv")
    m5_rob = pd.read_csv(PROCESSED_DIR / "m5_robustness_windows.csv")
    m5_wf_p = PROCESSED_DIR / "m5_walk_forward.csv"
    m5_wf = pd.read_csv(m5_wf_p) if m5_wf_p.exists() else pd.DataFrame()
    m5_cal_p = PROCESSED_DIR / "m5_calibration.csv"
    m5_cal = pd.read_csv(m5_cal_p) if m5_cal_p.exists() else pd.DataFrame()
    live_tr_p = PROCESSED_DIR / "live_track_record.csv"
    live_tr = pd.read_csv(live_tr_p) if live_tr_p.exists() else pd.DataFrame()
    corr_p = PROCESSED_DIR / "stock_corr_252d.csv"
    corr_matrix = {}
    if corr_p.exists():
        cdf = pd.read_csv(corr_p, index_col=0)
        corr_matrix = {
            "symbols": list(cdf.columns),
            "matrix": [[round(float(v), 3) if pd.notna(v) else 0.0 for v in row] for row in cdf.values],
        }
    m6_fc = pd.read_csv(PROCESSED_DIR / "m6_forecast_kse100.csv")
    m6_fc_stk = pd.read_csv(PROCESSED_DIR / "m6_forecast_stocks.csv")
    m6_anom_eval = pd.read_csv(PROCESSED_DIR / "m6_anomaly_eval.csv")
    m7_k = pd.read_csv(PROCESSED_DIR / "m7_knn_k_selection.csv")
    m7_twins = pd.read_csv(PROCESSED_DIR / "m7_latest_twin_days.csv", parse_dates=["date"])
    m7_all_twins_p = PROCESSED_DIR / "m7_all_symbols_twin_days.csv"
    twins_by_symbol = {}
    if m7_all_twins_p.exists():
        m7_all = pd.read_csv(m7_all_twins_p, parse_dates=["date"])
        for sym, grp in m7_all.groupby("symbol"):
            twins_by_symbol[sym] = _clean_records(grp.drop(columns=["symbol"]))
    else:
        twins_by_symbol["KSE100"] = _clean_records(m7_twins)

    stock_forecasts = {
        r["symbol"]: {
            "test_mae_yesterday": round(float(r["test_mae_yesterday"]), 2),
            "test_mae_sma5": round(float(r["test_mae_sma5"]), 2),
            "test_mae_ema05": round(float(r["test_mae_ema05"]), 2),
        }
        for _, r in m6_fc_stk.iterrows()
    }

    # 4. Events & Latest Sector Snapshot / Breadth
    events = pd.read_csv(PROCESSED_DIR / "events.csv", parse_dates=["date"])
    sec_daily = pd.read_csv(PROCESSED_DIR / "sector_daily.csv", parse_dates=["date"])
    latest_sec_date = sec_daily["date"].max()
    latest_sectors = sec_daily[sec_daily["date"] == latest_sec_date].sort_values("turnover_proxy", ascending=False)

    # 5. Market full timeline (weekly-sampled or full daily compact array for KSE100 chart)
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date")
    anom_daily = pd.read_csv(PROCESSED_DIR / "m6_anomalies_daily.csv", parse_dates=["date"])[
        ["date", "flag_iqr_1_5", "flag_iqr_5_0", "flag_isoforest", "near_known_event"]
    ]
    mkt_chart = mkt.merge(anom_daily, on="date", how="left")
    mkt_chart_df = pd.DataFrame({
        "date": mkt_chart["date"].dt.strftime("%Y-%m-%d"),
        "close": mkt_chart["adj_close"].round(2),
        "ret": (mkt_chart["ret"] * 100).round(2),
        "vol20": (mkt_chart["vol20"] * 100 * np.sqrt(252)).round(2),
        "sma10": mkt_chart["sma10"].round(2),
        "ema10": mkt_chart["ema10"].round(2),
        "regime": mkt_chart["regime"].fillna("Calm"),
        "event": mkt_chart["event"].fillna("Flat"),
        "abn15": mkt_chart["flag_iqr_1_5"].fillna(0).astype(int),
        "abn50": mkt_chart["flag_iqr_5_0"].fillna(0).astype(int),
        "budget": mkt_chart["is_budget_week"].fillna(0).astype(int),
        "sbp": mkt_chart["is_sbp_day"].fillna(0).astype(int),
        "imf": mkt_chart["is_imf_or_shock"].fillna(0).astype(int),
    })

    # 6. Per-stock recent 260 trading days (~1 year) for interactive stock view
    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    stock_series = {}
    for sym, grp in stk.groupby("symbol"):
        tail = grp.tail(260).copy()
        stock_series[sym] = _clean_records(pd.DataFrame({
            "date": tail["date"].dt.strftime("%Y-%m-%d"),
            "close": tail["adj_close"].round(2),
            "ret": (tail["ret"] * 100).round(2),
            "sma10": tail["sma10"].round(2),
            "volume": tail["volume"].fillna(0).astype(int),
            "regime": tail["regime"].fillna("Calm"),
            "event": tail["event"].fillna("Flat"),
        }))

    # 7. Event-layer impact stats (computed directly from features_market.csv)
    event_impact = []
    for flag, label in [
        ("is_budget_week", "Budget Week"),
        ("is_sbp_day", "SBP Policy Day"),
        ("is_imf_or_shock", "IMF / Political Shock"),
        ("is_ramadan", "Ramadan Window"),
        ("post_eid", "Post-Eid Week"),
    ]:
        sub = mkt[mkt[flag] == 1]
        base = mkt[mkt[flag] == 0]
        event_impact.append({
            "event": label,
            "days": int(len(sub)),
            "avg_abs_move_pct": round(float(sub["ret"].abs().mean() * 100), 2),
            "baseline_abs_move_pct": round(float(base["ret"].abs().mean() * 100), 2),
            "big_drop_rate_pct": round(float((sub["event"] == "BigDrop").mean() * 100), 2),
            "baseline_big_drop_pct": round(float((base["event"] == "BigDrop").mean() * 100), 2),
        })

    # Write bundles
    summary_bundle = {
        "meta": {
            "latest_date": str(mkt["date"].max().date()),
            "total_trading_days": int(len(mkt)),
            "stocks_count": int(pers["symbol"].nunique()),
            "sectors_count": int(latest_sectors["sector_name"].nunique()),
            "random_state": 7,
        },
        "report_cards": _clean_records(cards),
        "trust_scores": _clean_records(trust),
        "personalities": _clean_records(pers),
        "personality_k_selection": _clean_records(k_pers),
        "sector_stats": _clean_records(sec_stats),
        "latest_sectors": _clean_records(latest_sectors),
        "event_impact": event_impact,
        "events_recent": _clean_records(events.tail(30)),
    }

    mining_bundle = {
        "m2_comovement": _clean_records(m2_co),
        "m2_predictive": _clean_records(m2_pr),
        "m2_trivial": _clean_records(m2_triv),
        "m3_mis_rules": _clean_records(m3_mis),
        "m3_sensitivity": _clean_records(m3_sens),
        "m4_transition": {
            "labels": list(m4_trans.columns),
            "matrix": [[round(float(v), 4) for v in row] for row in m4_trans.values],
        },
        "m4_funnel": _clean_records(m4_funnel),
        "m4_3grams": _clean_records(m4_3g),
        "m4_sector_seq": _clean_records(m4_sec_seq),
        "m5_comparison": _clean_records(m5_cmp),
        "m5_info_gain": _clean_records(m5_ig[m5_ig["target"] == "up_next"].head(15)),
        "m5_robustness": _clean_records(m5_rob),
        "m5_walk_forward": _clean_records(m5_wf),
        "m5_calibration": _clean_records(m5_cal),
        "live_track_record": _clean_records(live_tr),
        "stock_corr_252d": corr_matrix,
        "m6_forecast": _clean_records(m6_fc),
        "m6_stock_forecasts": stock_forecasts,
        "m6_anomaly_eval": _clean_records(m6_anom_eval),
        "m7_knn_k": _clean_records(m7_k),
        "m7_twin_days": _clean_records(m7_twins),
        "m7_twin_days_by_symbol": twins_by_symbol,
    }

    series_bundle = {
        "KSE100": _clean_records(mkt_chart_df),
        "stocks": stock_series,
    }

    (WEB_DATA_DIR / "summary.json").write_text(json.dumps(summary_bundle), encoding="utf-8")
    (WEB_DATA_DIR / "mining.json").write_text(json.dumps(mining_bundle), encoding="utf-8")
    (WEB_DATA_DIR / "series.json").write_text(json.dumps(series_bundle), encoding="utf-8")

    for p in (WEB_DATA_DIR / "summary.json", WEB_DATA_DIR / "mining.json", WEB_DATA_DIR / "series.json"):
        print(f"Exported {p.name}: {p.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    export_all()
