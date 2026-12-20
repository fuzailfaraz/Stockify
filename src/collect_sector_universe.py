"""Download KSE-100 sector constituents and build Appendix A sector_daily.csv."""

import time
import pandas as pd
from src.collect_data import fetch_yahoo_chart
from src.config import PROCESSED_DIR, RAW_DIR, START_DATE, TRAIN_END

# Map PSX official sector names to Stockify's clean sector labels where relevant,
# while also keeping official sector_code and sector_name in sector_daily.csv.
def download_kse100_universe() -> pd.DataFrame:
    out_dir = RAW_DIR / "sector_universe"
    out_dir.mkdir(parents=True, exist_ok=True)
    kse = pd.read_csv(RAW_DIR / "kse100_constituents.csv")
    sym_map = pd.read_csv(PROCESSED_DIR / "symbol_sector_map.csv")
    cal = pd.read_csv(RAW_DIR / "psx" / "KSE100.csv", parse_dates=["date"])["date"].sort_values().unique()

    frames = []
    for sym in sorted(kse["symbol"].unique()):
        p = out_dir / f"{sym}.csv"
        if p.exists():
            df = pd.read_csv(p, parse_dates=["date"])
        else:
            # Reuse already-downloaded PSX/Yahoo if in main 20
            main_psx = RAW_DIR / "psx" / f"{sym}.csv"
            if main_psx.exists():
                df = pd.read_csv(main_psx, parse_dates=["date"])
                df["adj_close"] = df["close"]
            else:
                df = fetch_yahoo_chart(f"{sym}.KA", start=START_DATE)
                if df is None or df.empty:
                    df = pd.DataFrame()
                time.sleep(0.12)
            if not df.empty:
                df.to_csv(p, index=False)

        if not df.empty:
            df = df[df["date"].isin(cal)].copy()
            df["symbol"] = sym
            frames.append(df[["date", "symbol", "close", "adj_close", "volume"]])

    px = pd.concat(frames, ignore_index=True).sort_values(["symbol", "date"])
    px = px.drop_duplicates(["symbol", "date"])
    px["ret"] = px.groupby("symbol")["adj_close"].pct_change()
    # Guard against unadjusted Yahoo split jumps > 50% when computing equal-weighted sector mean
    px.loc[px["ret"].abs() > 0.45, "ret"] = pd.NA
    px["turnover_val"] = px["close"] * px["volume"].fillna(0)

    px = px.merge(sym_map[["symbol", "sector_code", "sector_name"]].drop_duplicates("symbol"), on="symbol", how="inner")
    px["sector_code"] = px["sector_code"].fillna(0).astype(int).astype(str).str.zfill(4)

    def _summarize(g: pd.DataFrame) -> pd.Series:
        valid_r = g["ret"].dropna()
        return pd.Series({
            "n_stocks": int(valid_r.shape[0]),
            "n_adv": int((valid_r > 0).sum()),
            "n_dec": int((valid_r < 0).sum()),
            "n_unch": int((valid_r == 0).sum()),
            "sector_ret": float(valid_r.mean()) if len(valid_r) else float("nan"),
            "turnover_proxy": float(g["turnover_val"].sum()),
        })

    sec_daily = (
        px.groupby(["date", "sector_code", "sector_name"], as_index=False)
        .apply(_summarize, include_groups=False)
        .reset_index(drop=True)
    )
    denom = (sec_daily["n_adv"] + sec_daily["n_dec"]).replace(0, pd.NA)
    sec_daily["breadth"] = sec_daily["n_adv"] / denom
    sec_daily = sec_daily[sec_daily["n_stocks"] >= 3].copy()

    # Train-only quantile thresholds for sector_event (PRD Section 19.4)
    train = sec_daily[sec_daily["date"] <= pd.Timestamp(TRAIN_END)]
    lo = float(train["sector_ret"].quantile(0.05))
    hi = float(train["sector_ret"].quantile(0.95))
    sec_daily["sector_event"] = pd.cut(
        sec_daily["sector_ret"],
        bins=[-1.0, lo, -0.005, 0.005, hi, 10.0],
        labels=["BigDrop", "Drop", "Flat", "Rise", "BigRise"],
        include_lowest=True,
    )
    sec_daily.to_csv(PROCESSED_DIR / "sector_daily.csv", index=False)
    print(f"Saved sector_daily.csv: {sec_daily.shape}, sectors={sec_daily['sector_name'].nunique()}")
    return sec_daily


if __name__ == "__main__":
    download_kse100_universe()
