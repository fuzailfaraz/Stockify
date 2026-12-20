"""M8: Stock Personalities and Market Mood Regimes with K-Means (PRD Section 10)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config import FIGURES_DIR, INDEX_SYMBOL, PROCESSED_DIR, RANDOM_STATE, TRAIN_END


def _max_drawdown(close_series: pd.Series) -> float:
    roll_max = close_series.cummax()
    dd = (close_series - roll_max) / roll_max
    return float(dd.min())


def run_m8_kmeans() -> dict:
    """Compute Stock Personalities (k=2..8) and Market Mood Regimes (k=3, train-only fit)."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    px = pd.read_csv(PROCESSED_DIR / "daily_returns.csv", parse_dates=["date"])
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"])

    # --- Part 1: Stock Personalities (20 stocks x 6 features) ---
    # Compute profile on training + full? Wait: use training period to avoid look-ahead, or report both.
    # Using train period for clustering keeps downstream features leak-free.
    train_px = px[px["date"] <= pd.Timestamp(TRAIN_END)].copy()
    mkt_ret_train = train_px[train_px["symbol"] == INDEX_SYMBOL].set_index("date")["ret"]

    profiles = []
    for sym, grp in train_px[train_px["symbol"] != INDEX_SYMBOL].groupby("symbol"):
        g = grp.sort_values("date").dropna(subset=["ret"])
        aligned_mkt = mkt_ret_train.reindex(g["date"]).dropna()
        common_idx = g.set_index("date").index.intersection(aligned_mkt.index)
        r_s = g.set_index("date").loc[common_idx, "ret"]
        r_m = aligned_mkt.loc[common_idx]
        var_m = float(r_m.var())
        beta = float(r_s.cov(r_m) / var_m) if var_m > 1e-12 else 1.0
        profiles.append({
            "symbol": sym,
            "sector": g["sector"].iloc[0],
            "avg_ret_ann": float(g["ret"].mean() * 252),
            "volatility_ann": float(g["ret"].std() * np.sqrt(252)),
            "max_drawdown": _max_drawdown(g["adj_close"]),
            "beta_kse100": beta,
            "avg_volume_log": float(np.log1p(g["volume"].mean())),
            "share_big_drop": float((g["event"] == "BigDrop").mean()),
        })

    prof_df = pd.DataFrame(profiles)
    feat_cols = ["avg_ret_ann", "volatility_ann", "max_drawdown", "beta_kse100", "avg_volume_log", "share_big_drop"]
    scaler_s = StandardScaler()
    Z_s = scaler_s.fit_transform(prof_df[feat_cols])

    k_scores = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE).fit(Z_s)
        sil = silhouette_score(Z_s, km.labels_)
        k_scores.append({"k": k, "inertia": round(float(km.inertia_), 3), "silhouette": round(float(sil), 4)})
    k_scores_df = pd.DataFrame(k_scores)
    k_scores_df.to_csv(PROCESSED_DIR / "m8_personality_k_selection.csv", index=False)

    # Fit k=4 for Steady, Balanced, Aggressive, Wild (and report seed stability across seeds)
    km4 = KMeans(n_clusters=4, n_init=20, random_state=RANDOM_STATE).fit(Z_s)
    prof_df["cluster_id"] = km4.labels_
    # Rank clusters by composite risk: volatility_ann + |max_drawdown| + share_big_drop
    cluster_risk = (
        prof_df.groupby("cluster_id")[["volatility_ann", "beta_kse100"]]
        .mean()
        .assign(risk_score=lambda d: d["volatility_ann"] + 0.1 * d["beta_kse100"])
        .sort_values("risk_score")
    )
    personality_names = ["Steady", "Balanced", "Aggressive", "Wild"]
    cid_to_name = {cid: personality_names[i] for i, cid in enumerate(cluster_risk.index)}
    prof_df["personality"] = prof_df["cluster_id"].map(cid_to_name)
    prof_df.to_csv(PROCESSED_DIR / "m8_stock_personalities.csv", index=False)

    # Plot Elbow & Silhouette
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(k_scores_df["k"], k_scores_df["inertia"], marker="o", color="#1b7f4b")
    axes[0].set_title("Stock Personalities: Elbow Curve")
    axes[0].set_xlabel("k")
    axes[0].set_ylabel("Inertia")
    axes[1].plot(k_scores_df["k"], k_scores_df["silhouette"], marker="s", color="#0d6efd")
    axes[1].set_title("Stock Personalities: Silhouette Score")
    axes[1].set_xlabel("k")
    axes[1].set_ylabel("Silhouette")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m8_personality_k_selection.png", dpi=150)
    plt.close(fig)

    # --- Part 2: Market Mood Regimes (k=3: Calm, Nervous, Panic; fit on TRAIN only) ---
    reg_cols = ["vol20", "ret5", "vol_ratio"]
    reg_df = mkt[["date", "vol20", "ret5", "vol_ratio"]].copy()
    train_mask = (reg_df["date"] <= pd.Timestamp(TRAIN_END)) & reg_df[reg_cols].notna().all(axis=1)

    scaler_r = StandardScaler().fit(reg_df.loc[train_mask, reg_cols])
    km_r = KMeans(n_clusters=3, n_init=20, random_state=RANDOM_STATE).fit(
        scaler_r.transform(reg_df.loc[train_mask, reg_cols])
    )

    # Order 3 regimes strictly by average vol20 on train: Calm < Nervous < Panic
    train_tmp = reg_df.loc[train_mask].copy()
    train_tmp["cid"] = km_r.labels_
    vol_order = train_tmp.groupby("cid")["vol20"].mean().sort_values().index.tolist()
    reg_names = ["Calm", "Nervous", "Panic"]
    cid_to_regime = {cid: reg_names[i] for i, cid in enumerate(vol_order)}
    reg_code_map = {"Calm": 0, "Nervous": 1, "Panic": 2}

    valid_mask = reg_df[reg_cols].notna().all(axis=1)
    reg_df["regime"] = "Calm"
    pred_cids = km_r.predict(scaler_r.transform(reg_df.loc[valid_mask, reg_cols]))
    reg_df.loc[valid_mask, "regime"] = [cid_to_regime[c] for c in pred_cids]
    reg_df["regime_code"] = reg_df["regime"].map(reg_code_map)
    reg_df[["date", "regime", "regime_code"]].to_csv(PROCESSED_DIR / "m8_market_regimes.csv", index=False)

    # Plot regimes over time
    fig, ax = plt.subplots(figsize=(11, 4))
    colors = {"Calm": "#1b7f4b", "Nervous": "#d97706", "Panic": "#dc2626"}
    for r_name, col in colors.items():
        sub = reg_df[reg_df["regime"] == r_name]
        ax.scatter(sub["date"], sub["vol20"] * np.sqrt(252) * 100, s=8, alpha=0.75, label=r_name, color=col)
    ax.axvline(pd.Timestamp("2024-01-01"), color="black", linestyle="--", linewidth=1, label="Train/Val Split")
    ax.set_title("KSE-100 Market Mood Regimes (Annualized 20-Day Volatility %)")
    ax.set_ylabel("20d Volatility (% ann.)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m8_market_regimes.png", dpi=150)
    plt.close(fig)

    # Enrich features_market.csv, features_stocks.csv, and baskets.csv with regime & personality
    mkt_full = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"])
    mkt_full = mkt_full.drop(columns=[c for c in ("regime", "regime_code") if c in mkt_full.columns])
    mkt_full = mkt_full.merge(reg_df[["date", "regime", "regime_code"]], on="date", how="left")
    mkt_full.to_csv(PROCESSED_DIR / "features_market.csv", index=False)

    stk_full = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"])
    stk_full = stk_full.drop(columns=[c for c in ("regime", "regime_code", "personality") if c in stk_full.columns])
    stk_full = stk_full.merge(reg_df[["date", "regime", "regime_code"]], on="date", how="left")
    stk_full = stk_full.merge(prof_df[["symbol", "personality"]], on="symbol", how="left")
    stk_full.to_csv(PROCESSED_DIR / "features_stocks.csv", index=False)

    # Add Regime_* and Event_* items to baskets.csv and rebuild baskets_predictive.csv
    baskets = pd.read_csv(PROCESSED_DIR / "baskets.csv", parse_dates=["date"]).set_index("date")
    extra_cols = {}
    reg_series = reg_df.set_index("date")["regime"]
    for r_name in reg_names:
        extra_cols[f"Regime_{r_name}"] = baskets.index.map(reg_series.eq(r_name)).fillna(False).astype(bool)
    ev_cols = {
        "is_budget_week": "Event_BudgetWeek",
        "is_sbp_day": "Event_SbpDay",
        "is_ramadan": "Event_Ramadan",
        "post_eid": "Event_PostEid",
        "is_imf_or_shock": "Event_ImfOrShock",
    }
    mkt_ev = mkt_full.set_index("date")
    for src_c, dst_c in ev_cols.items():
        extra_cols[dst_c] = baskets.index.map(mkt_ev[src_c].eq(1)).fillna(False).astype(bool)

    extra_df = pd.DataFrame(extra_cols, index=baskets.index)
    baskets = baskets.drop(columns=[c for c in extra_df.columns if c in baskets.columns])
    baskets = pd.concat([baskets, extra_df], axis=1)
    baskets.to_csv(PROCESSED_DIR / "baskets.csv")

    from src.labeling import build_lagged_predictive_basket
    pred_basket = build_lagged_predictive_basket(baskets, target_prefix="KSE100_")
    pred_basket.to_csv(PROCESSED_DIR / "baskets_predictive.csv")

    print("M8 K-Means complete:")
    print(prof_df.groupby("personality")["symbol"].apply(list))
    print("Regime counts:\n", reg_df["regime"].value_counts())
    return {"personalities": prof_df, "regimes": reg_df, "k_selection": k_scores_df}


if __name__ == "__main__":
    run_m8_kmeans()
