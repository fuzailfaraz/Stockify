"""Stockify: Explainable PSX Risk & Direction Dashboard (PRD Feature F13)."""

from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
LOGO = ROOT / "Stockify_Logo.png"

st.set_page_config(page_title="Stockify — PSX Risk & Direction Guide", layout="wide")

col_logo, col_title = st.columns([1, 4])
with col_logo:
    if LOGO.exists():
        st.image(str(LOGO), width=180)
with col_title:
    st.title("Stockify: Explainable PSX Risk & Direction Guide")
    st.caption("Educational Data Mining project for Pakistan Stock Exchange (PSX). Not financial advice.")


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


cards = load_csv("report_cards.csv")
trust = load_csv("trust_scores.csv")
pers = load_csv("m8_stock_personalities.csv")
twins = load_csv("m7_latest_twin_days.csv")
m2_co = load_csv("m2_comovement_rules.csv")
m2_pr = load_csv("m2_predictive_rules.csv")
m3_mis = load_csv("m3_mis_rules.csv")
m5_cmp = load_csv("m5_model_comparison.csv")
m6_fc = load_csv("m6_forecast_kse100.csv")

lang_urdu = st.sidebar.toggle("Show Roman Urdu Guidance", value=True)
selected = st.sidebar.selectbox("Select Symbol / Index", cards["symbol"].tolist(), index=0)

card = cards[cards["symbol"] == selected].iloc[0]
badge_colors = {"GREEN": "#16a34a", "YELLOW": "#d97706", "RED": "#dc2626"}
bg = badge_colors.get(card["color"], "#d97706")

st.markdown(
    f"""
    <div style="padding:16px;border-radius:10px;border-left:8px solid {bg};background-color:rgba(128,128,128,0.08);">
      <h2 style="margin:0;color:{bg};">{card['symbol']} — Tomorrow: {card['color']} ({card['color_label']})</h2>
      <p style="margin:6px 0 0 0;"><b>Date:</b> {card['date']} | <b>Close:</b> PKR {card['close']} ({card['ret_pct']:+.2f}%) | <b>Sector:</b> {card['sector']} | <b>Type:</b> {card['personality']}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Mood Today (K-Means)", card["mood_today"])
c2.metric("Direction Signal", card["direction_call"], f"Trust: {card['trust_tier']} ({int(card['trust_cases'])} cases)")
c3.metric("Crash Watch (5d)", card["crash_watch_5d"])
c4.metric("Abnormal Today", card["abnormal_today"].split(",")[0], card["abnormal_today"].split(",")[1].strip() if "," in card["abnormal_today"] else "")

st.info(f"**Why:** {card['why']}  \n**Twin Days (KNN k=20):** {card['twin_days_summary']}  \n**Sector Breadth:** {card['sector_breadth']}")
if lang_urdu:
    st.success(f"**Roman Urdu:** {card['roman_urdu']}")
st.caption(card["disclaimer"])

tab1, tab2, tab3, tab4 = st.tabs(["Twin Days & Regimes", "Association & MIS Rules", "Models & Forecasts", "Charts"])

with tab1:
    st.subheader("20 Historical Twin Days Most Similar to Latest KSE-100 Session")
    st.dataframe(twins, use_container_width=True)
    st.subheader("Stock Personalities (K-Means)")
    st.dataframe(pers[["symbol", "sector", "personality", "volatility_ann", "beta_kse100", "max_drawdown", "share_big_drop"]], use_container_width=True)

with tab2:
    st.subheader("Same-Day Co-Movement Rules (M2)")
    st.dataframe(m2_co.head(15), use_container_width=True)
    st.subheader("Next-Day Predictive Rules (M2)")
    st.dataframe(m2_pr.head(15), use_container_width=True)
    st.subheader("Crash Early-Warning Rare Patterns (M3 MIS)")
    st.dataframe(m3_mis.head(15), use_container_width=True)

with tab3:
    st.subheader("Trust Scores (Test Set vs. Baseline)")
    st.dataframe(trust, use_container_width=True)
    st.subheader("Direction & Crash Risk Model Comparison (M5)")
    st.dataframe(m5_cmp, use_container_width=True)
    st.subheader("KSE-100 Price Forecasting Benchmark (M6)")
    st.dataframe(m6_fc, use_container_width=True)

with tab4:
    for title, fname in [
        ("M1 Sector Return vs Volume", "m1_return_vs_volume.png"),
        ("M2 Rules Support vs Confidence", "m2_rules_scatter.png"),
        ("M4 Transition Matrix Heatmap", "m4_transition_heatmap.png"),
        ("M5 Decision Tree (Depth 3)", "m5_tree_depth3.png"),
        ("M6 Anomaly Residuals", "m6_anomaly_residuals.png"),
        ("M8 Market Mood Regimes", "m8_market_regimes.png"),
    ]:
        p = FIGURES / fname
        if p.exists():
            st.subheader(title)
            st.image(str(p), use_container_width=True)
