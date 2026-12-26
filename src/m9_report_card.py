"""M9: Trust Score & Plain-Language English + Roman Urdu Report Card (PRD Section 10).

Computes genuine per-symbol direction models, crash-risk models, KNN Twin Days,
sector breadth, M2 association rules, and Trust Scores for KSE100 and all 20 stocks.
"""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.config import INDEX_SYMBOL, PROCESSED_DIR, RANDOM_STATE, REPORTS_DIR, TEST_START, TRAIN_END
from src.m5_models import FEATURE_COLS
from src.m7_knn import KNN_FEATURES, STOCK_KNN_FEATURES, find_twin_days_for_date
from src.metrics import beats_baseline_statistically, compute_trust_score, wilson_interval
from src.splits import chronological_split

ROMAN_URDU_TEMPLATES = {
    "GREEN": "Kal is stock/market ka rukh behtar lag raha hai, phir bhi apni research zaroor karein.",
    "YELLOW": "Kal market mein thori ehtiyat ki zaroorat hai — signals mile-jule hain.",
    "RED": "Zyada risk aur utar-charhao hai — jaldi mein faisla na karein.",
}

SECTOR_TO_PSX_NAME = {
    "Bank": "COMMERCIAL BANKS",
    "Oil&Gas": "OIL & GAS EXPLORATION COMPANIES",
    "Cement": "CEMENT",
    "Fertilizer": "FERTILIZER",
    "Power": "POWER GENERATION & DISTRIBUTION",
    "Tech": "TECHNOLOGY & COMMUNICATION",
    "Others": "FOOD & PERSONAL CARE PRODUCTS",
}

STOCK_FEATURE_COLS = [
    "ret", "ret2", "ret5", "vol5", "vol20", "vol_chg", "vol_ratio",
    "sma_gap", "ema_gap", "day_of_week",
    "mkt_ret", "mkt_vol5", "mkt_vol20", "mkt_event_code",
    "sec_ret_Bank", "sec_ret_Oil&Gas", "sec_ret_Cement", "sec_ret_Fertilizer",
    "is_budget_week", "is_sbp_day", "is_ramadan", "post_eid", "is_imf_or_shock",
    "regime_code",
]


def _color_logic(
    up_prob: float,
    regime: str,
    abnormal_today: bool,
    crash_prob: float,
) -> tuple[str, str]:
    if regime == "Panic" or crash_prob >= 0.30 or (abnormal_today and up_prob < 0.48) or (up_prob < 0.42 and regime == "Nervous"):
        return "RED", "High Risk / Pause"
    if up_prob >= 0.53 and not abnormal_today and regime == "Calm" and crash_prob < 0.22:
        return "GREEN", "Calm / Positive"
    return "YELLOW", "Caution"


def _crash_label(prob: float) -> str:
    if prob >= 0.30:
        return "High"
    if prob >= 0.20:
        return "Low-Medium"
    return "Low"


def _fit_tree_and_score(df: pd.DataFrame, feats: list[str], target: str) -> tuple[Pipeline, dict, dict]:
    """Fit depth-3 Decision Tree (min_samples_leaf=30) on TRAIN, validate on VAL, and score on TEST."""
    sub = df.dropna(subset=[target]).copy()
    sub[target] = sub[target].astype(int)
    tr, va, te = chronological_split(sub)
    pipe = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("clf", DecisionTreeClassifier(max_depth=3, min_samples_leaf=30, random_state=RANDOM_STATE)),
    ]).fit(tr[feats], tr[target])

    # Validation check (never tune or gate on TEST)
    val_reliable = False
    val_brier_ok = False
    if len(va) >= 30:
        va_preds = pipe.predict(va[feats])
        va_probs = pipe.predict_proba(va[feats])[:, 1]
        va_correct = int((va_preds == va[target]).sum())
        va_base = float(max(va[target].mean(), 1.0 - va[target].mean()))
        val_reliable = beats_baseline_statistically(va_correct, len(va), va_base)
        # Brier check for probability targets (especially rare crash events)
        tr_rate = float(tr[target].mean())
        brier_model = float(np.mean((va_probs - va[target]) ** 2))
        brier_base = float(np.mean((tr_rate - va[target]) ** 2))
        val_brier_ok = (int(va[target].sum()) >= 3) and (brier_model <= brier_base + 0.005)

    if len(te):
        base = float(max(te[target].mean(), 1.0 - te[target].mean()))
        acc = float((pipe.predict(te[feats]) == te[target]).mean())
        trust = compute_trust_score(acc, base, len(te))
    else:
        trust = compute_trust_score(0.5, 0.5, 0)

    meta = {
        "val_reliable": val_reliable,
        "val_brier_ok": val_brier_ok,
        "tr_rate": float(tr[target].mean()) if len(tr) else 0.0,
    }
    return pipe, trust, meta


def _predict_smoothed_prob(pipe: Pipeline, row_df: pd.DataFrame, feats: list[str]) -> tuple[float, int]:
    """Return Laplace-smoothed leaf probability (k=2) and leaf sample count."""
    X_sc = pipe.named_steps["sc"].transform(pipe.named_steps["imp"].transform(row_df[feats]))
    clf = pipe.named_steps["clf"]
    leaf_id = int(clf.apply(X_sc)[0])
    n_samples = int(clf.tree_.n_node_samples[leaf_id])
    # clf.tree_.value[leaf_id, 0] contains weighted/raw counts for [class 0, class 1]
    counts = clf.tree_.value[leaf_id, 0]
    pos = float(counts[1]) if len(counts) > 1 else 0.0
    tot = float(counts.sum())
    prob_1 = (pos + 1.0) / (tot + 2.0)
    return float(prob_1), n_samples


def _explain_tree_path(pipe: Pipeline, row_df: pd.DataFrame, feats: list[str]) -> str:
    """Return a plain-language summary of the exact decision tree path taken for this row."""
    X_imp = pipe.named_steps["imp"].transform(row_df[feats])
    X_sc = pipe.named_steps["sc"].transform(X_imp)
    clf = pipe.named_steps["clf"]
    tree = clf.tree_
    node_indicator = clf.decision_path(X_sc)
    node_index = node_indicator.indices[node_indicator.indptr[0]:node_indicator.indptr[1]]
    parts = []
    for nid in node_index:
        if tree.children_left[nid] == tree.children_right[nid]:
            continue
        f_idx = int(tree.feature[nid])
        fname = feats[f_idx]
        raw_val = float(X_imp[0, f_idx])
        # Unscale threshold back to original feature units
        sc = pipe.named_steps["sc"]
        raw_thresh = float(tree.threshold[nid] * sc.scale_[f_idx] + sc.mean_[f_idx])
        op = "<=" if X_sc[0, f_idx] <= tree.threshold[nid] else ">"
        if fname in ("ret", "ret2", "ret5", "sma_gap", "ema_gap", "mkt_ret") or fname.startswith("sec_ret_"):
            parts.append(f"{fname}={raw_val*100:+.2f}% ({op} {raw_thresh*100:+.2f}%)")
        else:
            parts.append(f"{fname}={raw_val:.2f} ({op} {raw_thresh:.2f})")
    leaf_id = int(clf.apply(X_sc)[0])
    n_leaf = int(tree.n_node_samples[leaf_id])
    return f"Tree path ({n_leaf} training days): " + "; ".join(parts) + "." if parts else f"Tree leaf ({n_leaf} training days)."


def run_m9_report_card() -> dict:
    """Compute per-signal Trust Scores on TEST and build Report Cards for KSE-100 & all 20 stocks."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date")
    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    pers = pd.read_csv(PROCESSED_DIR / "m8_stock_personalities.csv")
    anom = pd.read_csv(PROCESSED_DIR / "m6_anomalies_daily.csv", parse_dates=["date"])
    twin_bt = pd.read_csv(PROCESSED_DIR / "m7_twin_test_backtest.csv", parse_dates=["date"])
    m2_pred = pd.read_csv(PROCESSED_DIR / "m2_predictive_rules.csv")
    m2_co = pd.read_csv(PROCESSED_DIR / "m2_comovement_rules.csv")
    baskets = pd.read_csv(PROCESSED_DIR / "baskets.csv", parse_dates=["date"]).set_index("date")
    sec_daily = pd.read_csv(PROCESSED_DIR / "sector_daily.csv", parse_dates=["date"])

    # --- 1. KSE-100 Direction & Crash Models ---
    mkt_feats = [c for c in FEATURE_COLS if c in mkt.columns]
    tree_up, ts_dir, meta_up = _fit_tree_and_score(mkt, mkt_feats, "up_next")
    tree_bd, _, meta_bd = _fit_tree_and_score(mkt, mkt_feats, "big_drop_5d")

    knn_k_path = PROCESSED_DIR / "m7_knn_k_selection.csv"
    best_k = 20
    if knn_k_path.exists():
        k_df = pd.read_csv(knn_k_path).sort_values("val_macro_f1", ascending=False)
        if len(k_df):
            best_k = int(k_df.iloc[0]["k"])

    df_up = mkt.dropna(subset=["up_next"]).copy()
    _, _, te_up = chronological_split(df_up)
    maj_up_base = float(max(te_up["up_next"].mean(), 1.0 - te_up["up_next"].mean()))
    twin_acc = float((twin_bt["twin_pred_up"] == twin_bt["up_next"]).mean()) if len(twin_bt) else 0.5
    ts_twin = compute_trust_score(twin_acc, maj_up_base, len(twin_bt))

    if len(m2_pred):
        top_r = m2_pred.iloc[0]
        target_item = str(top_r["consequents_str"]).replace("T_", "")
        base_test = float(baskets.loc[baskets.index >= pd.Timestamp(TEST_START), target_item].mean()) if target_item in baskets.columns else 0.25
        ts_rule = compute_trust_score(float(top_r["test_confidence"]), base_test, int(top_r["test_cases"]))
    else:
        ts_rule = compute_trust_score(0.5, 0.5, 0)

    trust_df = pd.DataFrame([
        {"signal": "Direction Model (Decision Tree d=3)", **ts_dir},
        {"signal": f"Historical Twin Days (KNN k={best_k})", **ts_twin},
        {"signal": "Top Predictive Association Rule (M2)", **ts_rule},
    ])
    trust_df.to_csv(PROCESSED_DIR / "trust_scores.csv", index=False)

    # --- 2. KSE-100 Report Card ---
    latest_date = mkt["date"].max()
    latest_mkt_df = mkt[mkt["date"] == latest_date]
    latest_mkt = latest_mkt_df.iloc[0]
    raw_up_prob, _ = _predict_smoothed_prob(tree_up, latest_mkt_df, mkt_feats)
    raw_crash_prob, bd_leaf_n = _predict_smoothed_prob(tree_bd, latest_mkt_df, mkt_feats)
    up_prob = raw_up_prob if meta_up["val_reliable"] else 0.5
    crash_reliable = meta_bd["val_brier_ok"] and bd_leaf_n >= 30
    crash_prob = raw_crash_prob if crash_reliable else 0.0
    regime = str(latest_mkt.get("regime", "Calm"))
    anom_row = anom[anom["date"] == latest_date]
    is_abn = bool(int(anom_row["flag_iqr_1_5"].iloc[0]) == 1 or int(anom_row["flag_isoforest"].iloc[0]) == 1) if len(anom_row) else False
    vol_mult = float(latest_mkt["vol_ratio"]) if pd.notna(latest_mkt["vol_ratio"]) else 1.0

    twins_kse = find_twin_days_for_date(mkt, latest_date, k=best_k, features=KNN_FEATURES)
    color, color_label = _color_logic(up_prob, regime, is_abn, crash_prob)

    latest_sec = sec_daily[sec_daily["date"] == latest_date]

    # sector_daily is not refreshed daily: count the tracked stocks when it is stale
    if latest_sec.empty:
        today = stk[stk["date"] == latest_date]
        counted = f"{int((today['ret'] > 0).sum())} up / {int((today['ret'] < 0).sum())} down (20 tracked stocks)"

    def _sector_breadth_str(sector_label: str) -> str:
        if latest_sec.empty:
            return f"Market-wide: {counted}"
        if sector_label == "Index":
            return f"Market-wide: {int(latest_sec['n_adv'].sum())} up / {int(latest_sec['n_dec'].sum())} down"
        psx_sec = SECTOR_TO_PSX_NAME.get(sector_label, "COMMERCIAL BANKS")
        s_row = latest_sec[latest_sec["sector_name"] == psx_sec]
        if len(s_row):
            n_adv = int(s_row["n_adv"].iloc[0])
            n_dec = int(s_row["n_dec"].iloc[0])
            short_lbl = "Banks" if sector_label == "Bank" else sector_label
            return f"{short_lbl}: {n_adv} up / {n_dec} down"
        return f"Market-wide: {int(latest_sec['n_adv'].sum())} up / {int(latest_sec['n_dec'].sum())} down"

    why_kse = _explain_tree_path(tree_up, latest_mkt_df, mkt_feats)
    if meta_up["val_reliable"]:
        dir_pct = up_prob * 100 if up_prob >= 0.5 else (1.0 - up_prob) * 100
        dir_phrase = "an up day" if up_prob >= 0.5 else "a down day"
        dir_call_str = f"{dir_pct:.0f}% chance of {dir_phrase}"
    else:
        dir_call_str = "No clear signal"

    kse_card = {
        "symbol": INDEX_SYMBOL,
        "sector": "Index",
        "personality": "Market Index",
        "date": str(latest_date.date()),
        "close": round(float(latest_mkt["adj_close"]), 2),
        "ret_pct": round(float(latest_mkt["ret"] * 100), 2),
        "color": color,
        "color_label": color_label,
        "mood_today": regime,
        "direction_call": dir_call_str,
        "direction_prob_up": round(up_prob, 4),
        "trust_tier": ts_dir["tier"],
        "trust_cases": ts_dir["n_cases"],
        "trust_hit_rate": ts_dir["hit_rate"],
        "trust_baseline": ts_dir["baseline_rate"],
        "why": why_kse,
        "twin_days_summary": f"{twins_kse['up_count']} of {twins_kse['n_twins']} similar past days rose next day (worst: {twins_kse['worst_date']} at {twins_kse['worst_next_ret_pct']}%)",
        "abnormal_today": f"Price: {'unusual' if is_abn else 'normal'} | Volume: {vol_mult:.2f}x normal",
        "crash_watch_5d": _crash_label(crash_prob) if crash_reliable else "No reliable estimate",
        "crash_prob_5d": round(crash_prob, 4),
        "sector_breadth": _sector_breadth_str("Index"),
        "roman_urdu": ROMAN_URDU_TEMPLATES[color],
        "disclaimer": "Educational only, not financial advice.",
    }

    # --- 3. Genuine Per-Stock Report Cards ---
    pers_map = pers.set_index("symbol")["personality"].to_dict()
    cards = [kse_card]
    stk_feats = [c for c in STOCK_FEATURE_COLS if c in stk.columns]

    for sym, grp in stk.groupby("symbol"):
        g = grp.sort_values("date").copy()
        row = g.iloc[-1]
        row_df = g.iloc[[-1]]
        sym_date = row["date"]
        sym_sector = str(row["sector"])
        stk_pers = pers_map.get(sym, "Balanced")

        # 3a. Per-stock Decision Trees (up_next + big_drop_5d) fitted on THIS stock's Train rows, gated on Validation
        s_tree_up, s_ts_dir, s_meta_up = _fit_tree_and_score(g, stk_feats, "up_next")
        s_tree_bd, _, s_meta_bd = _fit_tree_and_score(g, stk_feats, "big_drop_5d")
        raw_stk_up, _ = _predict_smoothed_prob(s_tree_up, row_df, stk_feats)
        raw_stk_crash, s_bd_leaf_n = _predict_smoothed_prob(s_tree_bd, row_df, stk_feats)

        stk_up_prob = raw_stk_up if s_meta_up["val_reliable"] else 0.5
        s_crash_reliable = s_meta_bd["val_brier_ok"] and s_bd_leaf_n >= 30
        stk_crash_prob = raw_stk_crash if s_crash_reliable else 0.0

        # 3b. Per-stock 10-day MA IQR abnormal day check
        r10 = (g["adj_close"] - g["adj_close"].shift(1).rolling(10).mean()) / g["adj_close"].shift(1).rolling(10).mean()
        tr_r10 = r10[g["date"] <= pd.Timestamp(TRAIN_END)].dropna()
        q1, q3 = tr_r10.quantile(0.25), tr_r10.quantile(0.75)
        iqr = q3 - q1
        cur_r10 = float(r10.iloc[-1]) if pd.notna(r10.iloc[-1]) else 0.0
        stk_abn = bool(cur_r10 < q1 - 1.5 * iqr or cur_r10 > q3 + 1.5 * iqr)
        stk_vol_mult = float(row["vol_ratio"]) if pd.notna(row["vol_ratio"]) else 1.0

        # 3c. Per-stock best_k Historical Twin Days (KNN)
        s_knn_feats = [c for c in STOCK_KNN_FEATURES if c in g.columns]
        s_twins = find_twin_days_for_date(g, sym_date, k=best_k, features=s_knn_feats)
        if s_twins["n_twins"] > 0:
            twin_str = f"{s_twins['up_count']} of {s_twins['n_twins']} similar {sym} days rose next day (worst: {s_twins['worst_date']} at {s_twins['worst_next_ret_pct']}%)"
        else:
            twin_str = kse_card["twin_days_summary"]

        # 3d. Stock-specific "Why" strictly describing the model path taken
        why_stk = _explain_tree_path(s_tree_up, row_df, stk_feats)

        scolor, slabel = _color_logic(stk_up_prob, regime, stk_abn, stk_crash_prob)
        if s_meta_up["val_reliable"]:
            sdir_pct = stk_up_prob * 100 if stk_up_prob >= 0.5 else (1.0 - stk_up_prob) * 100
            sdir_phrase = "an up day" if stk_up_prob >= 0.5 else "a down day"
            sdir_call_str = f"{sdir_pct:.0f}% chance of {sdir_phrase}"
        else:
            sdir_call_str = "No clear signal"

        cards.append({
            "symbol": sym,
            "sector": sym_sector,
            "personality": stk_pers,
            "date": str(sym_date.date()),
            "close": round(float(row["adj_close"]), 2),
            "ret_pct": round(float(row["ret"] * 100) if pd.notna(row["ret"]) else 0.0, 2),
            "color": scolor,
            "color_label": slabel,
            "mood_today": regime,
            "direction_call": sdir_call_str,
            "direction_prob_up": round(stk_up_prob, 4),
            "trust_tier": s_ts_dir["tier"],
            "trust_cases": s_ts_dir["n_cases"],
            "trust_hit_rate": s_ts_dir["hit_rate"],
            "trust_baseline": s_ts_dir["baseline_rate"],
            "why": why_stk,
            "twin_days_summary": twin_str,
            "abnormal_today": f"Price: {'unusual' if stk_abn else 'normal'} | Volume: {stk_vol_mult:.2f}x normal",
            "crash_watch_5d": _crash_label(stk_crash_prob) if s_crash_reliable else "No reliable estimate",
            "crash_prob_5d": round(stk_crash_prob, 4),
            "sector_breadth": _sector_breadth_str(sym_sector),
            "roman_urdu": ROMAN_URDU_TEMPLATES[scolor],
            "disclaimer": "Educational only, not financial advice.",
        })

    cards_df = pd.DataFrame(cards)
    cards_df.to_csv(PROCESSED_DIR / "report_cards.csv", index=False)

    # Append-only daily prediction log (keeps prior forecasts and scores them once outcome is known)
    log_path = PROCESSED_DIR / "prediction_log.csv"
    new_log = cards_df[["date", "symbol", "direction_call", "direction_prob_up", "crash_watch_5d", "crash_prob_5d"]].copy()
    new_log["actual_next_ret"] = np.nan
    new_log["actual_up_next"] = np.nan
    if log_path.exists():
        old_log = pd.read_csv(log_path)
        combined = pd.concat([old_log, new_log], ignore_index=True).drop_duplicates(subset=["date", "symbol"], keep="first")
    else:
        combined = new_log
    # Score any logged rows whose next-day return is now available
    ret_lookup = pd.concat([
        mkt[["date", "next_ret", "up_next"]].assign(symbol=INDEX_SYMBOL),
        stk[["date", "symbol", "next_ret", "up_next"]],
    ], ignore_index=True)
    ret_lookup["date"] = ret_lookup["date"].dt.strftime("%Y-%m-%d")
    combined = combined.drop(columns=["actual_next_ret", "actual_up_next"], errors="ignore").merge(
        ret_lookup.rename(columns={"next_ret": "actual_next_ret", "up_next": "actual_up_next"}),
        on=["date", "symbol"],
        how="left",
    )
    combined.to_csv(log_path, index=False)

    # Summarize scored predictions into live_track_record.csv
    scored = combined.dropna(subset=["actual_up_next"]).copy()
    if len(scored):
        scored_sig = scored[scored["direction_call"] != "No clear signal"].copy()
        n_scored = len(scored_sig)
        if n_scored > 0:
            pred_up = (scored_sig["direction_prob_up"] >= 0.5).astype(int)
            correct = int((pred_up == scored_sig["actual_up_next"].astype(int)).sum())
            acc = correct / n_scored
            base = float(max(scored_sig["actual_up_next"].mean(), 1.0 - scored_sig["actual_up_next"].mean()))
            ci_l, ci_h = wilson_interval(correct, n_scored)
        else:
            acc, base, ci_l, ci_h = None, None, None, None
        pd.DataFrame([{
            "total_logged": len(combined),
            "scored_rows": len(scored),
            "scored_with_signal": n_scored,
            "accuracy": round(acc, 4) if acc is not None else None,
            "baseline": round(base, 4) if base is not None else None,
            "ci_low": ci_l,
            "ci_high": ci_h,
        }]).to_csv(PROCESSED_DIR / "live_track_record.csv", index=False)

    # Save formatted Markdown Report Card
    tbl_cols = ["symbol", "sector", "personality", "close", "ret_pct", "color", "direction_call", "crash_watch_5d", "sector_breadth"]
    header = "| " + " | ".join(tbl_cols) + " |"
    sep = "| " + " | ".join(["---"] * len(tbl_cols)) + " |"
    rows_md = ["| " + " | ".join(str(r[c]) for c in tbl_cols) + " |" for _, r in cards_df[tbl_cols].iterrows()]
    md = [
        f"# Stockify Report Card ({kse_card['date']})\n",
        f"## {kse_card['symbol']}, tomorrow: **{kse_card['color']} ({kse_card['color_label']})**\n",
        f"- **Mood today:** {kse_card['mood_today']}",
        f"- **Direction:** {kse_card['direction_call']} (Trust: {kse_card['trust_tier']}, {kse_card['trust_cases']} test cases)",
        f"- **Why:** {kse_card['why']}",
        f"- **Twin days:** {kse_card['twin_days_summary']}",
        f"- **Abnormal today:** {kse_card['abnormal_today']}",
        f"- **Crash watch (5 days):** {kse_card['crash_watch_5d']}",
        f"- **Sector breadth:** {kse_card['sector_breadth']}",
        f"- **Roman Urdu:** *{kse_card['roman_urdu']}*",
        f"- *{kse_card['disclaimer']}*\n",
        "## Per-Stock Summary\n",
        header,
        sep,
        *rows_md,
    ]
    (REPORTS_DIR / "latest_report_card.md").write_text("\n".join(md), encoding="utf-8")

    print("M9 Report Card complete — Color distribution:")
    print(cards_df["color"].value_counts().to_dict())
    print(cards_df[["symbol", "sector", "color", "direction_call", "crash_watch_5d", "trust_tier", "sector_breadth"]].to_string(index=False))
    return {"cards": cards_df, "trust_scores": trust_df, "kse_card": kse_card}


if __name__ == "__main__":
    run_m9_report_card()
