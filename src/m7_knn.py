"""M7: Historical Twin Days with KNN (PRD Section 10) — Index + All 20 Stocks."""

import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import PROCESSED_DIR
from src.metrics import classification_report_dict
from src.splits import chronological_split

KNN_FEATURES = [
    "ret", "ret2", "ret5", "vol5", "vol_chg",
    "sec_ret_Bank", "sec_ret_Oil&Gas", "regime_code",
]

STOCK_KNN_FEATURES = [
    "ret", "ret2", "ret5", "vol5", "vol_chg",
    "mkt_ret", "regime_code",
]


def find_twin_days_for_date(
    df: pd.DataFrame,
    target_date: pd.Timestamp,
    k: int = 20,
    features: list[str] = KNN_FEATURES,
) -> dict:
    """Find the k most similar strictly-past trading days for any given trading date."""
    s_df = df.sort_values("date").copy()
    feats = [c for c in features if c in s_df.columns]
    past = s_df[(s_df["date"] < target_date) & s_df[feats].notna().all(axis=1) & s_df["up_next"].notna()].copy()
    today = s_df[s_df["date"] == target_date]
    if today.empty or today[feats].isna().any(axis=1).iloc[0] or len(past) < k:
        return {"n_twins": 0, "up_count": 0, "down_count": 0, "up_pct": None, "big_drop_5d_pct": None, "worst_date": None, "worst_next_ret_pct": None, "twins": pd.DataFrame()}

    imp = SimpleImputer(strategy="median").fit(past[feats])
    scaler = StandardScaler().fit(imp.transform(past[feats]))
    X_past = scaler.transform(imp.transform(past[feats]))
    X_today = scaler.transform(imp.transform(today[feats]))

    nn = NearestNeighbors(n_neighbors=k).fit(X_past)
    dists, idx = nn.kneighbors(X_today)
    twins = past.iloc[idx[0]].copy()
    twins["distance"] = dists[0]

    worst_row = twins.sort_values("next_ret").iloc[0]
    return {
        "n_twins": k,
        "up_count": int(twins["up_next"].sum()),
        "down_count": int(k - twins["up_next"].sum()),
        "up_pct": round(float(twins["up_next"].mean() * 100), 1),
        "big_drop_5d_pct": round(float(twins["big_drop_5d"].fillna(0).mean() * 100), 1),
        "worst_date": str(worst_row["date"].date()),
        "worst_next_ret_pct": round(float(worst_row["next_ret"] * 100), 2),
        "twins": twins[["date", "ret", "vol5", "regime", "next_ret", "up_next", "distance"]],
    }


def run_m7_knn() -> dict:
    """Tune KNN k on Validation (5, 11, 21, 31), evaluate on Test, and compute Twin Days for KSE100 + all 20 stocks."""
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date")
    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    feats = [c for c in KNN_FEATURES if c in mkt.columns]
    df = mkt.dropna(subset=["up_next"]).copy()
    df["up_next"] = df["up_next"].astype(int)

    train, val, test = chronological_split(df)
    k_rows = []
    best_k, best_val_f1 = 21, -1.0
    for k in (5, 11, 21, 31):
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("knn", KNeighborsClassifier(n_neighbors=k)),
        ])
        pipe.fit(train[feats], train["up_next"])
        va_rep = classification_report_dict(val["up_next"], pipe.predict(val[feats]), include_crash_cost=False)
        te_rep = classification_report_dict(test["up_next"], pipe.predict(test[feats]), include_crash_cost=False)
        k_rows.append({
            "k": k,
            "val_accuracy": round(va_rep["accuracy"], 4),
            "val_macro_f1": round(va_rep["macro_f1"], 4),
            "test_accuracy": round(te_rep["accuracy"], 4),
            "test_n_days": te_rep["n_days"],
            "test_ci_low": te_rep["ci_low"],
            "test_ci_high": te_rep["ci_high"],
            "test_macro_f1": round(te_rep["macro_f1"], 4),
            "test_cost": te_rep["cost"],
        })
        if va_rep["macro_f1"] > best_val_f1:
            best_val_f1 = va_rep["macro_f1"]
            best_k = k

    k_df = pd.DataFrame(k_rows)
    k_df.to_csv(PROCESSED_DIR / "m7_knn_k_selection.csv", index=False)

    latest_date = mkt["date"].max()
    latest_twins = find_twin_days_for_date(mkt, latest_date, k=best_k, features=feats)
    if len(latest_twins["twins"]):
        latest_twins["twins"].to_csv(PROCESSED_DIR / "m7_latest_twin_days.csv", index=False)

    # Compute best_k Twin Days for EVERY symbol (KSE100 + 20 stocks)
    all_twins_frames = []
    if len(latest_twins["twins"]):
        t_k = latest_twins["twins"].copy()
        t_k.insert(0, "symbol", "KSE100")
        all_twins_frames.append(t_k)

    for sym, grp in stk.groupby("symbol"):
        s_feats = [c for c in STOCK_KNN_FEATURES if c in grp.columns]
        sym_latest = grp["date"].max()
        s_res = find_twin_days_for_date(grp, sym_latest, k=best_k, features=s_feats)
        if len(s_res["twins"]):
            t_s = s_res["twins"].copy()
            t_s.insert(0, "symbol", sym)
            all_twins_frames.append(t_s)

    if all_twins_frames:
        pd.concat(all_twins_frames, ignore_index=True).to_csv(
            PROCESSED_DIR / "m7_all_symbols_twin_days.csv", index=False
        )

    # Test-period twin-day backtest for KSE100
    twin_preds = []
    for d in test["date"].tolist():
        res = find_twin_days_for_date(mkt, d, k=best_k, features=feats)
        if res["up_pct"] is not None:
            twin_preds.append({"date": d, "twin_up_prob": res["up_pct"] / 100.0, "twin_pred_up": int(res["up_pct"] >= 50.0)})
    twin_test_df = pd.DataFrame(twin_preds).merge(test[["date", "up_next"]], on="date", how="inner")
    twin_test_df.to_csv(PROCESSED_DIR / "m7_twin_test_backtest.csv", index=False)

    print(f"M7 KNN complete (best k={best_k} on Val macro-F1={best_val_f1:.4f}); exported twins for {len(all_twins_frames)} symbols.")
    return {"k_selection": k_df, "best_k": best_k, "latest_twins": latest_twins}


if __name__ == "__main__":
    run_m7_knn()
