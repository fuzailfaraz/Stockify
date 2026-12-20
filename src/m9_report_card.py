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
from src.metrics import compute_trust_score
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


def _fit_tree_and_score(df: pd.DataFrame, feats: list[str], target: str) -> tuple[Pipeline, dict]:
    """Fit depth-3 Decision Tree on TRAIN and compute honest Test-Set hit rate vs majority baseline."""
    sub = df.dropna(subset=[target]).copy()
    sub[target] = sub[target].astype(int)
    tr, _, te = chronological_split(sub)
    pipe = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("clf", DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=RANDOM_STATE)),
    ]).fit(tr[feats], tr[target])

    if len(te):
        base = float(max(te[target].mean(), 1.0 - te[target].mean()))
        acc = float((pipe.predict(te[feats]) == te[target]).mean())
        trust = compute_trust_score(acc, base, len(te))
    else:
        trust = compute_trust_score(0.5, 0.5, 0)
    return pipe, trust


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
    tree_up, ts_dir = _fit_tree_and_score(mkt, mkt_feats, "up_next")
    tree_bd, _ = _fit_tree_and_score(mkt, mkt_feats, "big_drop_5d")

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
        {"signal": "Historical Twin Days (KNN k=20)", **ts_twin},
        {"signal": "Top Predictive Association Rule (M2)", **ts_rule},
    ])
    trust_df.to_csv(PROCESSED_DIR / "trust_scores.csv", index=False)

    # --- 2. KSE-100 Report Card ---
    latest_date = mkt["date"].max()
    latest_mkt = mkt[mkt["date"] == latest_date].iloc[0]
    up_prob = float(tree_up.predict_proba(mkt[mkt["date"] == latest_date][mkt_feats])[0, 1])
    crash_prob = float(tree_bd.predict_proba(mkt[mkt["date"] == latest_date][mkt_feats])[0, 1])
    regime = str(latest_mkt.get("regime", "Calm"))
    anom_row = anom[anom["date"] == latest_date]
    is_abn = bool(int(anom_row["flag_iqr_1_5"].iloc[0]) == 1 or int(anom_row["flag_isoforest"].iloc[0]) == 1) if len(anom_row) else False
    vol_mult = float(latest_mkt["vol_ratio"]) if pd.notna(latest_mkt["vol_ratio"]) else 1.0

    twins_kse = find_twin_days_for_date(mkt, latest_date, k=20, features=KNN_FEATURES)
    color, color_label = _color_logic(up_prob, regime, is_abn, crash_prob)

    latest_sec = sec_daily[sec_daily["date"] == latest_date]

    def _sector_breadth_str(sector_label: str) -> str:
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

    why_kse = "No extreme co-movement warning active today; regular volatility regime."
    if latest_date in baskets.index and len(m2_pred):
        row_b = baskets.loc[latest_date]
        for _, r in m2_pred.iterrows():
            ants = [a.replace("Y_", "") for a in str(r["antecedents_str"]).split(", ")]
            if all(a in row_b.index and bool(row_b[a]) for a in ants):
                why_kse = (
                    f"{', '.join(ants)} triggered today; in history this preceded {r['consequents_str'].replace('T_', '')} "
                    f"{r['confidence']*100:.0f}% of the time (lift {r['lift']:.2f}, {int(r['test_cases'])} test cases)."
                )
                break

    dir_pct = up_prob * 100 if up_prob >= 0.5 else (1.0 - up_prob) * 100
    dir_phrase = "an up day" if up_prob >= 0.5 else "a down day"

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
        "direction_call": f"{dir_pct:.0f}% chance of {dir_phrase}",
        "direction_prob_up": round(up_prob, 4),
        "trust_tier": ts_dir["tier"],
        "trust_cases": ts_dir["n_cases"],
        "trust_hit_rate": ts_dir["hit_rate"],
        "trust_baseline": ts_dir["baseline_rate"],
        "why": why_kse,
        "twin_days_summary": f"{twins_kse['up_count']} of {twins_kse['n_twins']} similar past days rose next day (worst: {twins_kse['worst_date']} at {twins_kse['worst_next_ret_pct']}%)",
        "abnormal_today": f"{'Yes' if is_abn else 'No'}, volume {vol_mult:.2f}x normal",
        "crash_watch_5d": _crash_label(crash_prob),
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
        sym_date = row["date"]
        sym_sector = str(row["sector"])
        stk_pers = pers_map.get(sym, "Balanced")

        # 3a. Per-stock Decision Trees (up_next + big_drop_5d) fitted on THIS stock's 2018-2023 Train rows
        s_tree_up, s_ts_dir = _fit_tree_and_score(g, stk_feats, "up_next")
        s_tree_bd, _ = _fit_tree_and_score(g, stk_feats, "big_drop_5d")
        stk_up_prob = float(s_tree_up.predict_proba(g.iloc[[-1]][stk_feats])[0, 1])
        stk_crash_prob = float(s_tree_bd.predict_proba(g.iloc[[-1]][stk_feats])[0, 1])

        # 3b. Per-stock 10-day MA IQR abnormal day check
        r10 = (g["adj_close"] - g["adj_close"].shift(1).rolling(10).mean()) / g["adj_close"].shift(1).rolling(10).mean()
        tr_r10 = r10[g["date"] <= pd.Timestamp(TRAIN_END)].dropna()
        q1, q3 = tr_r10.quantile(0.25), tr_r10.quantile(0.75)
        iqr = q3 - q1
        cur_r10 = float(r10.iloc[-1]) if pd.notna(r10.iloc[-1]) else 0.0
        stk_abn = bool(cur_r10 < q1 - 1.5 * iqr or cur_r10 > q3 + 1.5 * iqr)
        stk_vol_mult = float(row["vol_ratio"]) if pd.notna(row["vol_ratio"]) else 1.0

        # 3c. Per-stock 20 Historical Twin Days (KNN)
        s_knn_feats = [c for c in STOCK_KNN_FEATURES if c in g.columns]
        s_twins = find_twin_days_for_date(g, sym_date, k=20, features=s_knn_feats)
        if s_twins["n_twins"] > 0:
            twin_str = f"{s_twins['up_count']} of {s_twins['n_twins']} similar {sym} days rose next day (worst: {s_twins['worst_date']} at {s_twins['worst_next_ret_pct']}%)"
        else:
            twin_str = kse_card["twin_days_summary"]

        # 3d. Stock-specific "Why" from active M2 rules or top historical co-movement link + stock momentum
        stk_ret5 = float(row["ret5"]) if pd.notna(row["ret5"]) else 0.0
        stk_sma_gap = float(row["sma_gap"]) if pd.notna(row["sma_gap"]) else 0.0
        sym_event = str(row["event"]) if pd.notna(row["event"]) else "Flat"

        why_stk = None
        if sym_date in baskets.index:
            row_b = baskets.loc[sym_date]
            # Check M2 co-movement or predictive rules explicitly mentioning this symbol
            for df_r, is_pred in ((m2_pred, True), (m2_co, False)):
                for _, r in df_r.iterrows():
                    ants = [a.replace("Y_", "") for a in str(r["antecedents_str"]).split(", ")]
                    con = str(r["consequents_str"]).replace("T_", "")
                    involves_sym = any(sym in x for x in ants) or (sym in con)
                    if involves_sym and all(a in row_b.index and bool(row_b[a]) for a in ants):
                        why_stk = (
                            f"{sym} ({sym_event}) matched rule {', '.join(ants)} -> {con} "
                            f"({r['confidence']*100:.0f}% historical conf, lift {r['lift']:.2f})."
                        )
                        break
                if why_stk:
                    break

        if not why_stk:
            # Fallback to strongest historical M2 partner + stock's own 5d momentum & 10d SMA gap
            rel = m2_co[
                m2_co["antecedents_str"].str.contains(sym, na=False)
                | m2_co["consequents_str"].str.contains(sym, na=False)
            ]
            partner_note = ""
            if len(rel):
                top_rel = rel.iloc[0]
                partner_note = f" Co-moves with {top_rel['antecedents_str']} -> {top_rel['consequents_str']} (lift {top_rel['lift']:.2f})."
            why_stk = (
                f"{sym} ({stk_pers}, {sym_sector}) is {stk_ret5*100:+.1f}% over 5d and "
                f"{stk_sma_gap*100:+.1f}% vs 10d SMA.{partner_note}"
            )

        scolor, slabel = _color_logic(stk_up_prob, regime, stk_abn, stk_crash_prob)
        sdir_pct = stk_up_prob * 100 if stk_up_prob >= 0.5 else (1.0 - stk_up_prob) * 100
        sdir_phrase = "an up day" if stk_up_prob >= 0.5 else "a down day"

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
            "direction_call": f"{sdir_pct:.0f}% chance of {sdir_phrase}",
            "direction_prob_up": round(stk_up_prob, 4),
            "trust_tier": s_ts_dir["tier"],
            "trust_cases": s_ts_dir["n_cases"],
            "trust_hit_rate": s_ts_dir["hit_rate"],
            "trust_baseline": s_ts_dir["baseline_rate"],
            "why": why_stk,
            "twin_days_summary": twin_str,
            "abnormal_today": f"{'Yes' if stk_abn else 'No'}, volume {stk_vol_mult:.2f}x normal",
            "crash_watch_5d": _crash_label(stk_crash_prob),
            "crash_prob_5d": round(stk_crash_prob, 4),
            "sector_breadth": _sector_breadth_str(sym_sector),
            "roman_urdu": ROMAN_URDU_TEMPLATES[scolor],
            "disclaimer": "Educational only, not financial advice.",
        })

    cards_df = pd.DataFrame(cards)
    cards_df.to_csv(PROCESSED_DIR / "report_cards.csv", index=False)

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
