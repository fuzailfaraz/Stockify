"""Tests verifying processed daily returns match official PSX data outside listed corporate actions."""

import pandas as pd
from src.config import DATA_DIR, PROCESSED_DIR, RAW_DIR


def test_daily_returns_match_psx_outside_corporate_actions():
    """Fail if any daily return differs from PSX by > 2 percentage points on a non-corporate-action day."""
    prices = pd.read_csv(PROCESSED_DIR / "prices_clean.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    ca_path = DATA_DIR / "corporate_actions.csv"
    ca = pd.read_csv(ca_path, parse_dates=["ex_date"]) if ca_path.exists() else pd.DataFrame(columns=["symbol", "ex_date"])
    ca_pairs = set(zip(ca["symbol"].astype(str), ca["ex_date"].dt.normalize()))

    mismatches = []
    for sym, grp in prices.groupby("symbol"):
        psx_path = RAW_DIR / "psx" / f"{sym}.csv"
        assert psx_path.exists(), f"Missing PSX raw file for {sym}"
        psx = pd.read_csv(psx_path, parse_dates=["date"]).sort_values("date")
        psx["psx_ret"] = psx["close"].pct_change()

        g = grp.copy()
        g["our_ret"] = g["close"].pct_change()
        merged = g.merge(psx[["date", "psx_ret"]], on="date", how="inner")
        merged = merged.dropna(subset=["our_ret", "psx_ret"])

        for _, r in merged.iterrows():
            if (sym, r["date"].normalize()) in ca_pairs:
                continue
            diff = abs(float(r["our_ret"]) - float(r["psx_ret"]))
            if diff > 0.02:
                mismatches.append((sym, str(r["date"].date()), round(float(r["our_ret"]) * 100, 2), round(float(r["psx_ret"]) * 100, 2)))

    assert not mismatches, f"Daily return differs from PSX by >2pp on non-corporate-action days: {mismatches[:10]}"
