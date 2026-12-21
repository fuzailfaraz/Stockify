"""M5: Direction & Crash Risk Classification (Labs 8 and 11)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import AdaBoostClassifier, BaggingClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, plot_tree

from src.config import FIGURES_DIR, PROCESSED_DIR, RANDOM_STATE
from src.metrics import classification_report_dict
from src.splits import chronological_split, get_ts_cv

FEATURE_COLS = [
    "ret", "ret2", "ret5", "vol5", "vol20", "vol_chg", "vol_ratio",
    "sma_gap", "ema_gap", "day_of_week",
    "sec_ret_Bank", "sec_ret_Oil&Gas", "sec_ret_Cement", "sec_ret_Fertilizer",
    "usdpkr_ret", "brent_ret", "sbp_rate",
    "is_budget_week", "is_sbp_day", "is_ramadan", "post_eid", "is_imf_or_shock",
    "regime_code",
]


def _entropy(y: pd.Series) -> float:
    probs = y.value_counts(normalize=True)
    probs = probs[probs > 0]
    return float(-(probs * np.log2(probs)).sum())


def _info_gain_table(train_df: pd.DataFrame, features: list[str], target: str) -> pd.DataFrame:
    """Lab 8: Discretize numeric features into quantile bins on TRAIN and compute Information Gain."""
    y = train_df[target].dropna().astype(int)
    h_y = _entropy(y)
    rows = []
    for col in features:
        s = train_df.loc[y.index, col]
        if s.dropna().nunique() <= 5:
            binned = s.fillna(-999)
        else:
            binned = pd.qcut(s.rank(method="first"), q=4, labels=False, duplicates="drop").fillna(-1)
        cond_h = 0.0
        for _, grp_idx in binned.groupby(binned).groups.items():
            w = len(grp_idx) / len(y)
            cond_h += w * _entropy(y.loc[grp_idx])
        ig = max(0.0, h_y - cond_h)
        rows.append({"feature": col, "target": target, "target_entropy": round(h_y, 4), "info_gain": round(ig, 5)})
    return pd.DataFrame(rows).sort_values("info_gain", ascending=False).reset_index(drop=True)


def _evaluate_task(mkt: pd.DataFrame, features: list[str], target: str) -> tuple[pd.DataFrame, dict]:
    """Run TimeSeriesSplit CV on TRAIN, tune/compare on VAL, and evaluate once on TEST."""
    df = mkt.dropna(subset=[target]).copy()
    df[target] = df[target].astype(int)
    train, val, test = chronological_split(df)

    X_tr, y_tr = train[features], train[target]
    X_va, y_va = val[features], val[target]
    X_te, y_te = test[features], test[target]

    models = {
        "Majority Baseline": DummyClassifier(strategy="most_frequent"),
        "Decision Tree (d=3)": DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE),
        "Bagging (40 trees, d=3)": BaggingClassifier(
            estimator=DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE),
            n_estimators=40,
            random_state=RANDOM_STATE,
        ),
        "AdaBoost (40, lr=0.5)": AdaBoostClassifier(
            n_estimators=40,
            learning_rate=0.5,
            random_state=RANDOM_STATE,
        ),
    }
    if target == "big_drop_5d":
        models["Decision Tree Balanced (d=3)"] = DecisionTreeClassifier(
            max_depth=3, class_weight="balanced", random_state=RANDOM_STATE
        )

    tscv = get_ts_cv(n_splits=5)
    use_crash_cost = target == "big_drop_5d"
    va_base = float(max(y_va.mean(), 1.0 - y_va.mean())) if len(y_va) else 0.5
    te_base = float(max(y_te.mean(), 1.0 - y_te.mean())) if len(y_te) else 0.5
    results = []
    fitted = {}
    for name, est in models.items():
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", est),
        ])
        cv_f1 = float(cross_val_score(pipe, X_tr, y_tr, cv=tscv, scoring="f1_macro").mean())
        pipe.fit(X_tr, y_tr)
        va_rep = classification_report_dict(y_va, pipe.predict(X_va), include_crash_cost=use_crash_cost)
        te_rep = classification_report_dict(y_te, pipe.predict(X_te), include_crash_cost=use_crash_cost)
        results.append({
            "target": target,
            "model": name,
            "cv_train_macro_f1": round(cv_f1, 4),
            "val_macro_f1": round(va_rep["macro_f1"], 4),
            "val_acc": round(va_rep["accuracy"], 4),
            "val_baseline": round(va_base, 4),
            "val_n_days": va_rep["n_days"],
            "val_ci_low": va_rep["ci_low"],
            "val_ci_high": va_rep["ci_high"],
            "test_macro_f1": round(te_rep["macro_f1"], 4),
            "test_acc": round(te_rep["accuracy"], 4),
            "test_baseline": round(te_base, 4),
            "test_n_days": te_rep["n_days"],
            "test_ci_low": te_rep["ci_low"],
            "test_ci_high": te_rep["ci_high"],
            "test_prec_1": round(te_rep["precision_1"], 4),
            "test_recall_1": round(te_rep["recall_1"], 4),
            "test_tp": te_rep["tp"],
            "test_fp": te_rep["fp"],
            "test_fn": te_rep["fn"],
            "test_tn": te_rep["tn"],
            "test_cost": te_rep["cost"],
        })
        fitted[name] = pipe

    res_df = pd.DataFrame(results).sort_values("val_macro_f1", ascending=False).reset_index(drop=True)
    return res_df, fitted


def _walk_forward_and_calibration(mkt: pd.DataFrame, features: list[str], target: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Expanding-window yearly walk-forward evaluation + 5-bin probability calibration."""
    df = mkt.dropna(subset=[target]).sort_values("date").copy()
    df[target] = df[target].astype(int)
    df["year"] = df["date"].dt.year
    years = sorted(df["year"].unique())

    wf_rows = []
    cal_probs, cal_true = [], []
    use_crash_cost = target == "big_drop_5d"

    for yr in years:
        tr = df[df["year"] < yr]
        te = df[df["year"] == yr]
        if len(tr) < 250 or len(te) < 30:
            continue
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", DecisionTreeClassifier(max_depth=3, min_samples_leaf=30, random_state=RANDOM_STATE)),
        ])
        pipe.fit(tr[features], tr[target])
        preds = pipe.predict(te[features])
        probs = pipe.predict_proba(te[features])[:, 1]
        rep = classification_report_dict(te[target], preds, include_crash_cost=use_crash_cost)
        maj_base = float(max(te[target].mean(), 1.0 - te[target].mean()))
        wf_rows.append({
            "target": target,
            "test_year": int(yr),
            "train_days": len(tr),
            "n_days": rep["n_days"],
            "accuracy": round(rep["accuracy"], 4),
            "baseline": round(maj_base, 4),
            "ci_low": rep["ci_low"],
            "ci_high": rep["ci_high"],
            "macro_f1": round(rep["macro_f1"], 4),
        })
        cal_probs.extend(probs.tolist())
        cal_true.extend(te[target].tolist())

    cal_rows = []
    if cal_probs:
        cal_df = pd.DataFrame({"prob": cal_probs, "y": cal_true})
        brier = float(np.mean((cal_df["prob"] - cal_df["y"]) ** 2))
        cal_df["bin"] = pd.cut(cal_df["prob"], bins=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0], include_lowest=True)
        for b, grp in cal_df.groupby("bin", observed=False):
            if len(grp) == 0:
                continue
            cal_rows.append({
                "target": target,
                "prob_bin": str(b),
                "n_days": len(grp),
                "mean_pred_prob": round(float(grp["prob"].mean()), 4),
                "observed_rate": round(float(grp["y"].mean()), 4),
                "brier_score": round(brier, 4),
            })

    return pd.DataFrame(wf_rows), pd.DataFrame(cal_rows)


def run_m5_models() -> dict:
    """Execute Lab 8 Information Gain + Lab 11 Model Comparison + Robustness Window Checks."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"])
    features = [c for c in FEATURE_COLS if c in mkt.columns]

    train_df, _, _ = chronological_split(mkt)

    # 1. Information Gain (Lab 8)
    ig_up = _info_gain_table(train_df, features, "up_next")
    ig_bd = _info_gain_table(train_df, features, "big_drop_5d")
    ig_all = pd.concat([ig_up, ig_bd], ignore_index=True)
    ig_all.to_csv(PROCESSED_DIR / "m5_information_gain.csv", index=False)

    # 2. Compare models on up_next and big_drop_5d + walk-forward & calibration
    res_up, fitted_up = _evaluate_task(mkt, features, "up_next")
    res_bd, fitted_bd = _evaluate_task(mkt, features, "big_drop_5d")
    comp_all = pd.concat([res_up, res_bd], ignore_index=True)
    comp_all.to_csv(PROCESSED_DIR / "m5_model_comparison.csv", index=False)

    wf_up, cal_up = _walk_forward_and_calibration(mkt, features, "up_next")
    wf_bd, cal_bd = _walk_forward_and_calibration(mkt, features, "big_drop_5d")
    pd.concat([wf_up, wf_bd], ignore_index=True).to_csv(PROCESSED_DIR / "m5_walk_forward.csv", index=False)
    pd.concat([cal_up, cal_bd], ignore_index=True).to_csv(PROCESSED_DIR / "m5_calibration.csv", index=False)

    # Plot depth-3 Decision Tree for up_next and compare root with top IG feature
    tree_pipe = fitted_up["Decision Tree (d=3)"]
    tree_est = tree_pipe.named_steps["model"]
    root_feat = features[int(tree_est.tree_.feature[0])] if tree_est.tree_.feature[0] >= 0 else "None"

    fig, ax = plt.subplots(figsize=(16, 7))
    plot_tree(tree_est, feature_names=features, class_names=["Down/Flat", "Up"], filled=True, rounded=True, fontsize=8, ax=ax)
    ax.set_title(f"M5 Decision Tree (max_depth=3) for KSE-100 Next-Day Direction (Root: {root_feat})")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m5_tree_depth3.png", dpi=150)
    plt.close(fig)

    # 3. Robustness check (PRD Section 12): Pre-2022 vs 2022-2023 Crisis vs 2024+ Rally
    df_up = mkt.dropna(subset=["up_next"]).copy()
    df_up["up_next"] = df_up["up_next"].astype(int)
    windows = [
        ("2018-2021 (Pre-Crisis)", df_up[df_up["date"] < "2022-01-01"]),
        ("2022-2023 (IMF/Political Crisis)", df_up[(df_up["date"] >= "2022-01-01") & (df_up["date"] <= "2023-12-31")]),
        ("2024 (Validation)", df_up[(df_up["date"] >= "2024-01-01") & (df_up["date"] <= "2024-12-31")]),
        ("2025-2026 (Test)", df_up[df_up["date"] >= "2025-01-01"]),
    ]
    rob_rows = []
    for w_name, sub in windows:
        for m_name in ("Majority Baseline", "Decision Tree (d=3)", "AdaBoost (40, lr=0.5)"):
            rep = classification_report_dict(sub["up_next"], fitted_up[m_name].predict(sub[features]), include_crash_cost=False)
            rob_rows.append({
                "window": w_name,
                "model": m_name,
                "n": len(sub),
                "accuracy": round(rep["accuracy"], 4),
                "ci_low": rep["ci_low"],
                "ci_high": rep["ci_high"],
                "macro_f1": round(rep["macro_f1"], 4),
                "cost": rep["cost"],
            })
    rob_df = pd.DataFrame(rob_rows)
    rob_df.to_csv(PROCESSED_DIR / "m5_robustness_windows.csv", index=False)

    print("M5 Models complete:")
    print(f"Top IG feature (up_next): {ig_up.iloc[0]['feature']} (IG={ig_up.iloc[0]['info_gain']}) | Tree root: {root_feat}")
    print("\nModel Comparison:")
    print(comp_all.to_string(index=False))
    return {"ig": ig_all, "comparison": comp_all, "robustness": rob_df, "root_feature": root_feat}


if __name__ == "__main__":
    run_m5_models()
