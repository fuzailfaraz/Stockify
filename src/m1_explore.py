"""M1: Exploratory Data Analysis & Sector Summary (Labs 1-2, Appendix A validation)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import FIGURES_DIR, INTERIM_DIR, PROCESSED_DIR, RAW_DIR


def run_m1_explore() -> dict:
    """Compute EDA summaries, sector stats, and Lab 1-2 scatter plots."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    px = pd.read_csv(PROCESSED_DIR / "daily_returns.csv", parse_dates=["date"])
    miss = pd.read_csv(INTERIM_DIR / "missing_report_per_stock.csv")

    # Sector-level summary (Lab 2 groupby)
    sec_stats = (
        px.groupby("sector")
        .agg(
            n_rows=("ret", "count"),
            median_ret_pct=("ret", lambda s: s.median() * 100),
            mean_ret_pct=("ret", lambda s: s.mean() * 100),
            volatility_pct=("ret", lambda s: s.std() * 100),
            big_move_pct=("event", lambda s: s.isin(["BigDrop", "BigRise"]).mean() * 100),
            median_vol=("volume", "median"),
        )
        .reset_index()
        .sort_values("volatility_pct", ascending=False)
    )
    sec_stats.to_csv(PROCESSED_DIR / "m1_sector_stats.csv", index=False)

    # Scatter plot: daily return (%) vs log1p(volume) colored by sector (Lab 2 style)
    stocks_only = px[(px["sector"] != "Index") & px["ret"].notna()].copy()
    stocks_only["ret_pct"] = stocks_only["ret"] * 100
    stocks_only["log_vol"] = np.log1p(stocks_only["volume"])
    sample_df = stocks_only.sample(n=min(6000, len(stocks_only)), random_state=7)

    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.scatterplot(
        data=sample_df,
        x="log_vol",
        y="ret_pct",
        hue="sector",
        alpha=0.45,
        s=18,
        ax=ax,
    )
    ax.axhline(0, color="gray", linestyle="--", linewidth=0.8)
    ax.set_title("M1 Explore: Daily Return (%) vs. Log Trading Volume by Sector")
    ax.set_xlabel("log(1 + Volume)")
    ax.set_ylabel("Daily Return (%)")
    ax.legend(title="Sector", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m1_return_vs_volume.png", dpi=150)
    plt.close(fig)

    # Sector volatility & big-move bar chart
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    sns.barplot(data=sec_stats, x="volatility_pct", y="sector", hue="sector", legend=False, ax=axes[0], palette="viridis")
    axes[0].set_title("Daily Return Volatility (%) by Sector")
    axes[0].set_xlabel("Std Dev of Daily Return (%)")
    sns.barplot(data=sec_stats, x="big_move_pct", y="sector", hue="sector", legend=False, ax=axes[1], palette="magma")
    axes[1].set_title("Share of Big-Move Days (%) by Sector")
    axes[1].set_xlabel("BigDrop + BigRise (%)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m1_sector_summary.png", dpi=150)
    plt.close(fig)

    # Validate Appendix A sector_daily.csv against sector_snapshot.csv if both exist
    sec_daily_p = PROCESSED_DIR / "sector_daily.csv"
    snap_p = RAW_DIR / "sector_snapshot.csv"
    if sec_daily_p.exists() and snap_p.exists():
        sd = pd.read_csv(sec_daily_p, parse_dates=["date"])
        snap = pd.read_csv(snap_p)
        latest_d = sd["date"].max()
        sd_latest = sd[sd["date"] == latest_d][["sector_name", "n_stocks", "n_adv", "n_dec", "n_unch", "breadth", "sector_ret"]]
        val_cmp = sd_latest.merge(snap[["sector_name", "advance", "decline", "unchanged"]], on="sector_name", how="inner")
        val_cmp.to_csv(PROCESSED_DIR / "m1_sector_snapshot_validation.csv", index=False)

    # Layman summary
    hi_vol = sec_stats[sec_stats["sector"] != "Index"].iloc[0]
    lo_vol = sec_stats[sec_stats["sector"] != "Index"].iloc[-1]
    layman = (
        f"{lo_vol['sector']} moves less (daily vol {lo_vol['volatility_pct']:.2f}%) than "
        f"{hi_vol['sector']} (daily vol {hi_vol['volatility_pct']:.2f}%); "
        f"{sec_stats.sort_values('big_move_pct', ascending=False).iloc[0]['sector']} has the most big-move days."
    )
    print("M1 Explore complete.")
    print(sec_stats.to_string(index=False))
    print("Layman:", layman)
    return {"missing": miss, "sector_stats": sec_stats, "layman": layman}


if __name__ == "__main__":
    run_m1_explore()
