"""M9: Trust Score & Plain-Language English + Roman Urdu Report Card (PRD Section 10)."""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.config import INDEX_SYMBOL, PROCESSED_DIR, RANDOM_STATE, REPORTS_DIR, TEST_START, TRAIN_END
from src.m5_models import FEATURE_COLS
from src.m7_knn import KNN_FEATURES, find_twin_days_for_date
from src.metrics import compute_trust_score
from src.splits import chronological_split

ROMAN_URDU_TEMPLATES = {
    "GREEN": "Kal market ka rukh behtar lag raha hai, phir bhi apni research zaroor karein.",
    "YELLOW": "Kal market mein thori ehtiyat ki zaroorat hai.",
    "RED": "Market mein zyada risk aur utar-charhao hai — jaldi mein faisla na karein.",
}


def _color_logic(
    up_prob: float,
    regime: str,
    abnormal_today: bool,
    crash_prob: float,
) -> tuple[str, str]:
    if regime == "Panic" or crash_prob >= 0.30 or (abnormal_today and up_prob < 0.50):
        return "RED", "High Risk / Pause"
    if up_prob >= 0.55 and not abnormal_today and regime == "Calm" and crash_prob < 0.20:
        return "GREEN", "Calm / Positive"
    return "YELLOW", "Caution"


def _crash_label(prob: float) -> str:
    if prob >= 0.30:
        return "High"
    if prob >= 0.20:
        return "Low-Medium"
    return "Low"


def run_m9_report_card() -> dict:
    """Compute per-signal Trust Scores on TEST and build Report Cards for KSE-100 & all 20 stocks."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date")
    stk = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    pers = pd.read_csv(PROCESSED_DIR / "m8_stock_personalities.csv")
    anom = pd.read_csv(PROCESSED_DIR / "m6_anomalies_daily.csv", parse_dates=["date"])
    twin_bt = pd.read_csv(PROCESSED_DIR / "m7_twin_test_backtest.csv", parse_dates=["date"])
    m2_pred = pd.read_csv(PROCESSED_DIR / "m2_predictive_rules.csv")
    baskets = pd.read_csv(PROCESSED_DIR / "baskets.csv", parse_dates=["date"]).set_index("date")
    sec_daily = pd.read_csv(PROCESSED_DIR / "sector_daily.csv", parse_dates=["date"])

    feats = [c for c in FEATURE_COLS if c in mkt.columns]
    df_up = mkt.dropna(subset=["up_next"]).copy()
    df_up["up_next"] = df_up["up_next"].astype(int)
    tr_up, _, te_up = chronological_split(df_up)

    # Fit interpretable Decision Tree (max_depth=3) on TRAIN for probabilities
    tree_up = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("clf", DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)),
    ]).fit(tr_up[feats], tr_up["up_next"])

    df_bd = mkt.dropna(subset=["big_drop_5d"]).copy()
    df_bd["big_drop_5d"] = df_bd["big_drop_5d"].astype(int)
    tr_bd, _, te_bd = chronological_split(df_bd)
    tree_bd = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("clf", DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)),
    ]).fit(tr_bd[feats], tr_bd["big_drop_5d"])

    # --- 1. Signal Trust Scores on TEST ---
    maj_up_base = float(max(te_up["up_next"].mean(), 1.0 - te_up["up_next"].mean()))
    tree_up_acc = float((tree_up.predict(te_up[feats]) == te_up["up_next"]).mean())
    ts_dir = compute_trust_score(tree_up_acc, maj_up_base, len(te_up))

    twin_acc = float((twin_bt["twin_pred_up"] == twin_bt["up_next"]).mean()) if len(twin_bt) else 0.5
    ts_twin = compute_trust_score(twin_acc, maj_up_base, len(twin_bt))

    # Best predictive rule trust score
    if len(m2_pred):
        top_r = m2_pred.iloc[0]
        target_item = str(top_r["consequents_str"]).replace("T_", "")
        base_test = float(baskets.loc[baskets.index >= pd.Timestamp(TEST_START), target_item].mean()) if target_item in baskets.columns else 0.25
        ts_rule = compute_trust_score(float(top_r["test_confidence"]), base_test, int(top_r["test_cases"]))
    else:
        ts_rule = compute_trust_score(0.5, 0.5, 0)

    trust_df = pd.DataFrame([
        {"signal": "Direction Model (Decision Tree d=3)", **ts_dir},
        {"signal": "Historical Twin Days (KNN k=20)", **ts_twin},
        {"signal": "Top Predictive Association Rule (M2)", **ts_rule},
    ])
    trust_df.to_csv(PROCESSED_DIR / "trust_scores.csv", index=False)

    # --- 2. Latest Trading Day Report Card: KSE-100 ---
    latest_date = mkt["date"].max()
    latest_mkt = mkt[mkt["date"] == latest_date].iloc[0]
    up_prob = float(tree_up.predict_proba(mkt[mkt["date"] == latest_date][feats])[0, 1])
    crash_prob = float(tree_bd.predict_proba(mkt[mkt["date"] == latest_date][feats])[0, 1])
    regime = str(latest_mkt.get("regime", "Calm"))
    anom_row = anom[anom["date"] == latest_date]
    is_abn = bool(int(anom_row["flag_iqr_1_5"].iloc[0]) == 1 or int(anom_row["flag_isoforest"].iloc[0]) == 1) if len(anom_row) else False
    vol_mult = float(latest_mkt["vol_ratio"]) if pd.notna(latest_mkt["vol_ratio"]) else 1.0

    twins = find_twin_days_for_date(mkt, latest_date, k=20, features=KNN_FEATURES)
    color, color_label = _color_logic(up_prob, regime, is_abn, crash_prob)

    # Find matching active M2 predictive rule on latest_date, else top rule context
    why_sentence = "No extreme co-movement warning active today; regular volatility regime."
    if latest_date in baskets.index and len(m2_pred):
        row_b = baskets.loc[latest_date]
        for _, r in m2_pred.iterrows():
            ants = [a.replace("Y_", "") for a in str(r["antecedents_str"]).split(", ")]
            if all(a in row_b.index and bool(row_b[a]) for a in ants):
                why_sentence = (
                    f"{', '.join(ants)} triggered today; in history this preceded {r['consequents_str'].replace('T_', '')} "
                    f"{r['confidence']*100:.0f}% of the time (lift {r['lift']:.2f}, {int(r['test_cases'])} test cases)."
                )
                break
        else:
            r0 = m2_pred.iloc[0]
            why_sentence = (
                f"Top historical rule ({r0['antecedents_str']} -> {r0['consequents_str']}, lift {r0['lift']:.2f}) "
                f"is NOT active today; mood is {regime}."
            )

    # Sector breadth snippet (Report Card Appendix A)
    latest_sec = sec_daily[sec_daily["date"] == latest_date]
    banks_row = latest_sec[latest_sec["sector_name"] == "COMMERCIAL BANKS"]
    breadth_note = (
        f"Banks: {int(banks_row['n_adv'].iloc[0])} up / {int(banks_row['n_dec'].iloc[0])} down"
        if len(banks_row) else "Sector breadth normal"
    )

    dir_pct = up_prob * 100 if up_prob >= 0.5 else (1.0 - up_prob) * 100
    dir_word = "up" if up_prob >= 0.5 else "down"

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
        "direction_call": f"{dir_pct:.0f}% chance of a {dir_word} day",
        "direction_prob_up": round(up_prob, 4),
        "trust_tier": ts_dir["tier"],
        "trust_cases": ts_dir["n_cases"],
        "why": why_sentence,
        "twin_days_summary": f"{twins['up_count']} of {twins['n_twins']} similar past days rose next day (worst: {twins['worst_date']} at {twins['worst_next_ret_pct']}%)",
        "abnormal_today": f"{'Yes' if is_abn else 'No'}, volume {vol_mult:.2f}x normal",
        "crash_watch_5d": _crash_label(crash_prob),
        "crash_prob_5d": round(crash_prob, 4),
        "sector_breadth": breadth_note,
        "roman_urdu": ROMAN_URDU_TEMPLATES[color],
        "disclaimer": "Educational only, not financial advice.",
    }

    # --- 3. Per-Stock Report Cards ---
    pers_map = pers.set_index("symbol")["personality"].to_dict()
    cards = [kse_card]
    # Use stock-level 10d MA residual for per-stock abnormal check
    for sym, grp in stk.groupby("symbol"):
        g = grp.sort_values("date").copy()
        row = g.iloc[-1]
        r10 = (g["adj_close"] - g["adj_close"].shift(1).rolling(10).mean()) / g["adj_close"].shift(1).rolling(10).mean()
        tr_r10 = r10[g["date"] <= pd.Timestamp(TRAIN_END)].dropna()
        q1, q3 = tr_r10.quantile(0.25), tr_r10.quantile(0.75)
        iqr = q3 - q1
        cur_r10 = float(r10.iloc[-1]) if pd.notna(r10.iloc[-1]) else 0.0
        stk_abn = bool(cur_r10 < q1 - 1.5 * iqr or cur_r10 > q3 + 1.5 * iqr)
        stk_vol_mult = float(row["vol_ratio"]) if pd.notna(row["vol_ratio"]) else 1.0

        # Stock-level up probability: blend market tree direction with stock's recent 5d momentum & personality
        stk_pers = pers_map.get(sym, "Balanced")
        stk_ret5 = float(row["ret5"]) if pd.notna(row["ret5"]) else 0.0
        stk_up_prob = float(np.clip(0.7 * up_prob + 0.3 * (0.5 + np.tanh(stk_ret5 * 10) * 0.25), 0.05, 0.95))
        stk_crash_prob = float(np.clip(crash_prob + (0.08 if stk_pers in ("Aggressive", "Wild") else -0.03), 0.02, 0.95))
        scolor, slabel = _color_logic(stk_up_prob, regime, stk_abn, stk_crash_prob)
        sdir_pct = stk_up_prob * 100 if stk_up_prob >= 0.5 else (1.0 - stk_up_prob) * 100
        sdir_word = "up" if stk_up_prob >= 0.5 else "down"

        cards.append({
            "symbol": sym,
            "sector": row["sector"],
            "personality": stk_pers,
            "date": str(row["date"].date()),
            "close": round(float(row["adj_close"]), 2),
            "ret_pct": round(float(row["ret"] * 100) if pd.notna(row["ret"]) else 0.0, 2),
            "color": scolor,
            "color_label": slabel,
            "mood_today": regime,
            "direction_call": f"{sdir_pct:.0f}% chance of a {sdir_word} day",
            "direction_prob_up": round(stk_up_prob, 4),
            "trust_tier": ts_dir["tier"],
            "trust_cases": ts_dir["n_cases"],
            "why": f"{sym} ({stk_pers}, {row['sector']}) 5d move {stk_ret5*100:+.1f}% in {regime} market mood.",
            "twin_days_summary": kse_card["twin_days_summary"],
            "abnormal_today": f"{'Yes' if stk_abn else 'No'}, volume {stk_vol_mult:.2f}x normal",
            "crash_watch_5d": _crash_label(stk_crash_prob),
            "crash_prob_5d": round(stk_crash_prob, 4),
            "sector_breadth": breadth_note,
            "roman_urdu": ROMAN_URDU_TEMPLATES[scolor],
            "disclaimer": "Educational only, not financial advice.",
        })

    cards_df = pd.DataFrame(cards)
    cards_df.to_csv(PROCESSED_DIR / "report_cards.csv", index=False)

    # Save formatted Markdown Report Card matching PRD Section 10 M9 layout
    tbl_cols = ["symbol", "sector", "personality", "close", "ret_pct", "color", "direction_call", "crash_watch_5d", "abnormal_today"]
    header = "| " + " | ".join(tbl_cols) + " |"
    sep = "| " + " | ".join(["---"] * len(tbl_cols)) + " |"
    rows_md = [
        "| " + " | ".join(str(r[c]) for c in tbl_cols) + " |"
        for _, r in cards_df[tbl_cols].iterrows()
    ]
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

    print("M9 Report Card complete:")
    print(trust_df.to_string(index=False))
    print(f"\nKSE-100 Tomorrow: {kse_card['color']} ({kse_card['color_label']}) | {kse_card['direction_call']} | Crash watch: {kse_card['crash_watch_5d']}")
    print("Roman Urdu:", kse_card["roman_urdu"])
    return {"cards": cards_df, "trust_scores": trust_df, "kse_card": kse_card}


if __name__ == "__main__":
    run_m9_report_card()
