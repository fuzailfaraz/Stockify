"""Two-source data collection & cross-check script for Stockify (PRD Sections 7, 18, 19)."""

import argparse
import datetime as dt
import time
from pathlib import Path

import pandas as pd
import psxdata
import requests

from src.config import (
    EXTERNAL_TICKERS,
    INDEX_SYMBOL,
    PROCESSED_DIR,
    RAW_DIR,
    START_DATE,
    TICKER_SECTORS,
)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
YF_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={p1}&period2={p2}&interval=1d&events=div,splits"
FINSIGHT_KSE_URL = "https://raw.githubusercontent.com/Muhammad-Ahmad2511/FinSight-PK/main/Data/Datasets/kse100_data.csv"
FINSIGHT_SBP_URL = "https://raw.githubusercontent.com/Muhammad-Ahmad2511/FinSight-PK/main/Data/Datasets/sbp_policy_rate.csv"


def fetch_yahoo_chart(ticker: str, start: str = START_DATE) -> pd.DataFrame | None:
    """Fetch daily OHLCV + Adj Close from Yahoo Finance v8 chart endpoint."""
    p1 = int(pd.Timestamp(start).timestamp())
    p2 = int((pd.Timestamp.today() + pd.Timedelta(days=2)).timestamp())
    r = requests.get(YF_CHART_URL.format(ticker=ticker, p1=p1, p2=p2), headers=HEADERS, timeout=20)
    if r.status_code != 200:
        return None
    payload = r.json().get("chart", {})
    results = payload.get("result")
    if not results:
        return None

    res = results[0]
    ts = res.get("timestamp", [])
    if not ts:
        return None

    q = res["indicators"]["quote"][0]
    adj_list = res["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    dates = pd.to_datetime(ts, unit="s", utc=True).tz_convert("Asia/Karachi").tz_localize(None).normalize()

    df = pd.DataFrame({
        "date": dates,
        "open": q.get("open"),
        "high": q.get("high"),
        "low": q.get("low"),
        "close": q.get("close"),
        "adj_close": adj_list,
        "volume": q.get("volume"),
    })
    df = df.dropna(subset=["close"]).sort_values("date").drop_duplicates("date").reset_index(drop=True)
    return df


def download_all_sources(start: str = START_DATE) -> None:
    """Download PSX Data Portal (official) and Yahoo Finance raw files, then cross-check."""
    psx_dir = RAW_DIR / "psx"
    yf_dir = RAW_DIR / "yahoo"
    for d in (RAW_DIR, psx_dir, yf_dir, PROCESSED_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Download PSX Data Portal (all 20 stocks + KSE100)
    print("=== 1. Downloading Official PSX Data Portal (psxdata) ===")
    all_syms = list(TICKER_SECTORS.keys()) + [INDEX_SYMBOL]
    for sym in all_syms:
        try:
            df_psx = psxdata.stocks(sym, start=start, cache=False)
            df_psx["date"] = pd.to_datetime(df_psx["date"]).dt.normalize()
            df_psx = df_psx.sort_values("date").drop_duplicates("date").reset_index(drop=True)
            df_psx.to_csv(psx_dir / f"{sym}.csv", index=False)
            print(f"[PSX] {sym:7s} -> rows={len(df_psx):4d} ({df_psx['date'].min().date()} .. {df_psx['date'].max().date()})")
        except Exception as exc:
            print(f"[PSX] {sym:7s} -> ERROR: {exc}")
        time.sleep(0.25)

    # 2. Download Yahoo Finance (.KA stocks + external series USDPKR, BRENT)
    print("\n=== 2. Downloading Yahoo Finance v8 Chart (with Adj Close) ===")
    for sym in TICKER_SECTORS:
        df_yf = fetch_yahoo_chart(f"{sym}.KA", start=start)
        if df_yf is not None and not df_yf.empty:
            df_yf.to_csv(yf_dir / f"{sym}.csv", index=False)
            print(f"[YF ] {sym:7s} -> rows={len(df_yf):4d} ({df_yf['date'].min().date()} .. {df_yf['date'].max().date()})")
        else:
            print(f"[YF ] {sym:7s} -> UNAVAILABLE (using PSX raw)")
        time.sleep(0.2)

    for name, yf_ticker in EXTERNAL_TICKERS.items():
        df_ext = fetch_yahoo_chart(yf_ticker, start=start)
        if df_ext is not None:
            df_ext.to_csv(RAW_DIR / f"EXT_{name}.csv", index=False)
            print(f"[EXT] {name:7s} -> rows={len(df_ext):4d} ({df_ext['date'].min().date()} .. {df_ext['date'].max().date()})")

    # 3. Build unified primary raw CSV per symbol in data/raw/{SYM}.csv
    # Prefer Yahoo (has adj_close) when available, and fill/fallback with PSX; use PSX for HUBC, ENGROH, KSE100.
    print("\n=== 3. Saving unified raw files to data/raw/ ===")
    for sym in all_syms:
        yf_p = yf_dir / f"{sym}.csv"
        psx_p = psx_dir / f"{sym}.csv"
        if yf_p.exists() and psx_p.exists():
            ydf = pd.read_csv(yf_p, parse_dates=["date"])
            pdf = pd.read_csv(psx_p, parse_dates=["date"])
            # Keep Yahoo OHLCV + adj_close, and note PSX is stored in data/raw/psx/ for cross-check
            ydf.to_csv(RAW_DIR / f"{sym}.csv", index=False)
        elif psx_p.exists():
            pdf = pd.read_csv(psx_p, parse_dates=["date"])
            pdf["adj_close"] = pdf["close"]
            cols = ["date", "open", "high", "low", "close", "adj_close", "volume"]
            pdf[cols].to_csv(RAW_DIR / f"{sym}.csv", index=False)
        elif yf_p.exists():
            pd.read_csv(yf_p).to_csv(RAW_DIR / f"{sym}.csv", index=False)

    # 4. Cross-check 3 random dates per stock between Yahoo and PSX
    print("\n=== 4. Cross-checking 3 random dates per stock (Yahoo vs PSX) ===")
    cc_rows = []
    for sym in TICKER_SECTORS:
        yf_p = yf_dir / f"{sym}.csv"
        psx_p = psx_dir / f"{sym}.csv"
        if not (yf_p.exists() and psx_p.exists()):
            cc_rows.append({"symbol": sym, "status": "SINGLE_SOURCE_PSX_ONLY"})
            continue
        ydf = pd.read_csv(yf_p, parse_dates=["date"])[["date", "close"]].rename(columns={"close": "yf_close"})
        pdf = pd.read_csv(psx_p, parse_dates=["date"])[["date", "close"]].rename(columns={"close": "psx_close"})
        m = pd.merge(ydf, pdf, on="date", how="inner").dropna()
        if m.empty:
            cc_rows.append({"symbol": sym, "status": "NO_OVERLAP"})
            continue
        sample = m.sample(n=min(3, len(m)), random_state=7)
        for _, row in sample.iterrows():
            pct_diff = abs(row["yf_close"] - row["psx_close"]) / max(row["psx_close"], 1e-9) * 100.0
            cc_rows.append({
                "symbol": sym,
                "date": row["date"].date(),
                "yf_close": round(float(row["yf_close"]), 2),
                "psx_close": round(float(row["psx_close"]), 2),
                "pct_diff": round(float(pct_diff), 4),
                "within_0_5_pct": pct_diff <= 0.5,
                "status": "OK",
            })

    # Also cross-check KSE100 against FinSight-PK reference CSV
    try:
        r_fs = requests.get(FINSIGHT_KSE_URL, headers=HEADERS, timeout=20)
        if r_fs.status_code == 200:
            (RAW_DIR / "KSE100_finsight_ref.csv").write_text(r_fs.text, encoding="utf-8")
            fs_df = pd.read_csv(RAW_DIR / "KSE100_finsight_ref.csv", parse_dates=["Date"]).rename(columns={"Date": "date", "Close": "ref_close"})
            psx_kse = pd.read_csv(psx_dir / "KSE100.csv", parse_dates=["date"])[["date", "close"]].rename(columns={"close": "psx_close"})
            mk = pd.merge(psx_kse, fs_df[["date", "ref_close"]], on="date", how="inner").dropna()
            for _, row in mk.sample(n=min(3, len(mk)), random_state=7).iterrows():
                pct_diff = abs(row["psx_close"] - row["ref_close"]) / max(row["ref_close"], 1e-9) * 100.0
                cc_rows.append({
                    "symbol": "KSE100",
                    "date": row["date"].date(),
                    "yf_close": round(float(row["ref_close"]), 2),
                    "psx_close": round(float(row["psx_close"]), 2),
                    "pct_diff": round(float(pct_diff), 4),
                    "within_0_5_pct": pct_diff <= 0.5,
                    "status": "OK_FINSIGHT_REF",
                })
        r_sbp = requests.get(FINSIGHT_SBP_URL, headers=HEADERS, timeout=20)
        if r_sbp.status_code == 200:
            (RAW_DIR / "EXT_SBP_POLICY_RATE.csv").write_text(r_sbp.text, encoding="utf-8")
    except Exception as exc:
        print("FinSight ref warning:", exc)

    cc_df = pd.DataFrame(cc_rows)
    cc_df.to_csv(RAW_DIR / "cross_check_yahoo_vs_psx.csv", index=False)
    ok_df = cc_df[cc_df["status"].str.startswith("OK", na=False)]
    print(f"Cross-check rows: {len(ok_df)}, within 0.5%: {ok_df['within_0_5_pct'].sum()}/{len(ok_df)}")

    # 5. Appendix A: PSX Sector Summary snapshot, symbol-sector map, KSE100 constituents
    print("\n=== 5. Saving PSX sector snapshot, symbol map, and KSE100 constituents ===")
    try:
        sec_df = psxdata.sectors(cache=False)
        today_str = str(dt.date.today())
        sec_df.insert(0, "date", today_str)
        snap_path = RAW_DIR / "sector_snapshot.csv"
        if snap_path.exists() and today_str in pd.read_csv(snap_path)["date"].astype(str).values:
            print("[PSX Sector] Today's snapshot already saved.")
        else:
            sec_df.to_csv(snap_path, mode="a", header=not snap_path.exists(), index=False)
            print(f"[PSX Sector] Saved {len(sec_df)} sectors.")

        sym_map = psxdata.symbols(cache=False)
        sym_map.to_csv(RAW_DIR / "symbol_sector_map_raw.csv", index=False)
        # Join sector_code from sectors() onto symbol map for Appendix A
        code_map = sec_df[["sector_code", "sector_name"]].drop_duplicates()
        merged_map = sym_map.merge(code_map, on="sector_name", how="left")
        merged_map[["symbol", "sector_code", "sector_name", "name", "is_etf", "is_debt", "is_gem"]].to_csv(
            PROCESSED_DIR / "symbol_sector_map.csv", index=False
        )
        print(f"[PSX Symbols] Saved {len(merged_map)} symbols to symbol_sector_map.csv.")

        kse_const = psxdata.indices("KSE100", cache=False)
        kse_const.to_csv(RAW_DIR / "kse100_constituents.csv", index=False)
        print(f"[PSX KSE100] Saved {len(kse_const)} KSE-100 constituents.")
    except Exception as exc:
        print("Sector/Symbol metadata warning:", exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="Download all PSX & Yahoo datasets")
    args = parser.parse_args()
    if args.download:
        download_all_sources()
