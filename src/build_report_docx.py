"""Build reports/final_report.docx following PRD Section 16 outline with real tables & figures."""

from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.config import FIGURES_DIR, INTERIM_DIR, PROCESSED_DIR, REPORTS_DIR, ROOT_DIR


def _add_df_table(doc: Document, df: pd.DataFrame, max_rows: int = 12) -> None:
    sub = df.head(max_rows).copy()
    tbl = doc.add_table(rows=len(sub) + 1, cols=len(sub.columns))
    tbl.style = "Light Grid Accent 1"
    for j, col in enumerate(sub.columns):
        cell = tbl.rows[0].cells[j]
        cell.text = str(col)
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(8.5)
    for i, (_, row) in enumerate(sub.iterrows(), start=1):
        for j, col in enumerate(sub.columns):
            val = row[col]
            cell = tbl.rows[i].cells[j]
            cell.text = f"{val:.4f}" if isinstance(val, float) and abs(val) < 10 else (f"{val:.2f}" if isinstance(val, float) else str(val))
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(8.0)
    doc.add_paragraph()


def build_final_report() -> Path:
    doc = Document()

    # Cover / Header with Logo
    logo_path = ROOT_DIR / "Stockify_Logo.png"
    if logo_path.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.add_run().add_picture(str(logo_path), width=Inches(3.2))

    title = doc.add_heading("Stockify: Explainable Stock Risk & Direction Guide for PSX", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph(
        "Author: Fuzail Faraz (241201010), DS-01 | Course: Data Mining Lab | Submitted to: Sir Saad\n"
        "Date: 20 December 2026 | Educational Project — Not Financial Advice"
    )
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 1. Introduction and Problem
    doc.add_heading("1. Introduction and Problem Statement", level=1)
    doc.add_paragraph(
        "Retail investors on the Pakistan Stock Exchange (PSX) frequently react to rumors, unverified social media tips, "
        "and macro-political shocks (federal budgets, SBP monetary policy decisions, IMF program reviews, and elections). "
        "Beginners often mistake holding multiple stocks in the same sector (e.g., 3 banks) for diversification, and have "
        "no quantitative way to judge whether a signal can be trusted."
    )
    doc.add_paragraph(
        "Stockify transforms 9 years of daily PSX price history (2018–2026) into plain-language English and Roman Urdu signals "
        "with explicit Trust Scores, historical hit rates, and strict chronological validation."
    )

    # 2. Dataset and Sources
    doc.add_heading("2. Dataset and Sources", level=1)
    doc.add_paragraph(
        "Data covers 2,221 PSX trading days from 2018-01-01 to 2026-12-18 across 20 sector-balanced blue-chip equities "
        "(OGDC, PPL, PSO, MARI, HBL, UBL, MCB, MEBL, LUCK, DGKC, MLCF, FFC, EFERT, ENGROH, HUBC, SYS, TRG, NESTLE, PAKT, COLG) "
        "plus the KSE-100 index. Official PSX Data Portal (dps.psx.com.pk via psxdata) and Yahoo Finance v8 chart endpoints "
        "were cross-checked across 57 random date pairs (52/57 exact matches within 0.5%; remaining 5 due to pre-2023 bonus-share adjustments). "
        "In addition, Appendix A downloaded 100 KSE-100 constituents to rebuild 11 sectors across 24,091 sector-day rows (sector_daily.csv), "
        "and captured a 38-sector live snapshot (sector_snapshot.csv) and 1,086-symbol directory."
    )
    cc_df = pd.read_csv(RAW_DIR_PATH := ROOT_DIR / "data" / "raw" / "cross_check_yahoo_vs_psx.csv")
    _add_df_table(doc, cc_df[cc_df["status"].str.startswith("OK", na=False)].head(10), max_rows=10)

    # 3. Preprocessing
    doc.add_heading("3. Preprocessing & Leakage Prevention", level=1)
    doc.add_paragraph(
        "All data was aligned to the 2,221-day KSE-100 master trading calendar (rather than 1-calendar-day checks, since PSX trades Mon–Fri). "
        "Unresolved missing closes after 1–2 day forward-fill were 0.043% (20 rows in ENGROH's restructuring transition, well under the 1% target). "
        "Corporate-action split/bonus glitches (MARI 9:1, LUCK 5:1, SYS 5:1, UBL 2:1) and PSX-only ex-dividend drops (HUBC, ENGROH) were audited "
        "and corrected in cleaning_log.md. Event thresholds (BigDrop/BigRise 5%/95% quantiles), scalers, imputers, and K-Means clusters were "
        "fitted strictly on Train (2018–2023), tuned on Validation (2024), and evaluated once on Test (2025–2026)."
    )

    # 4. Methodology per Module
    doc.add_heading("4. Methodology (Lab-Mapped Modules M1–M9)", level=1)
    mods = [
        ("M1 Explore (Labs 1–2)", "Missing value counts, sector groupby statistics, and return-vs-volume scatter plots."),
        ("M2 Association Rules (Labs 3–4)", "Apriori on daily boolean baskets (same-day co-movement and Y_* -> T_KSE100_* predictive rules, lift >= 1.2)."),
        ("M3 MIS Rare Events (Labs 6–7)", "MS-Apriori (M -> L -> F1 -> C2 -> F2 -> C3 -> F3) with floor 1.5% and phi=0.25 + sensitivity grid."),
        ("M4 Sequences (Lab 5)", "Bigram transition heatmap P(next|current), 3/4-grams ending in BigDrop, and 3-drop funnel analysis."),
        ("M5 Direction & Risk Models (Labs 8, 11)", "Information Gain feature ranking, Majority Baseline, Decision Tree (depth 3), Bagging (40), AdaBoost (40) via TimeSeriesSplit and Cost = FP + 3*FN."),
        ("M6 Forecast & Anomalies (Lab 12)", "Yesterday (shift 1), Last week (shift 5), SMA, WMA, EMA, Lag Regression (1,5), plus 10d MA IQR (1.5x/5.0x) and Isolation Forest."),
        ("M7 Twin Days (KNN)", "Standardized 8-feature vector; k tuned on Validation (5, 11, 21, 31); 20 nearest strictly-past days for explanation."),
        ("M8 Personalities & Regimes (K-Means)", "20 stocks clustered into Steady/Balanced/Aggressive/Wild; market days into Calm/Nervous/Panic (train-only fit)."),
        ("M9 Trust Score & Report Card", "Test-set hit rate vs. baseline (High/Medium/Low) + Green/Yellow/Red English & Roman Urdu report card."),
    ]
    for name, desc in mods:
        p = doc.add_paragraph(style="List Bullet")
        r = p.add_run(f"{name}: ")
        r.bold = True
        p.add_run(desc)

    # 5. Results with Tables and Charts
    doc.add_heading("5. Empirical Results", level=1)

    doc.add_heading("5.1 M1 Sector Summary", level=2)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m1_sector_stats.csv"), max_rows=10)
    if (FIGURES_DIR / "m1_return_vs_volume.png").exists():
        doc.add_picture(str(FIGURES_DIR / "m1_return_vs_volume.png"), width=Inches(5.8))

    doc.add_heading("5.2 M2 Co-Movement & Predictive Rules", level=2)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m2_comovement_rules.csv")[["antecedents_str", "consequents_str", "confidence", "lift", "test_confidence", "test_lift"]], max_rows=8)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m2_predictive_rules.csv")[["antecedents_str", "consequents_str", "confidence", "lift", "test_confidence", "test_lift", "test_cases"]], max_rows=6)
    if (FIGURES_DIR / "m2_rules_scatter.png").exists():
        doc.add_picture(str(FIGURES_DIR / "m2_rules_scatter.png"), width=Inches(5.5))

    doc.add_heading("5.3 M3 MIS Crash Early-Warning & M4 Sequences", level=2)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m3_mis_rules.csv")[["antecedent", "consequent", "support", "confidence", "lift", "test_confidence", "test_lift"]], max_rows=8)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m4_funnel_3drops.csv"), max_rows=5)
    if (FIGURES_DIR / "m4_transition_heatmap.png").exists():
        doc.add_picture(str(FIGURES_DIR / "m4_transition_heatmap.png"), width=Inches(5.2))

    doc.add_heading("5.4 M5 Classification & M6 Forecasting / Anomalies", level=2)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m5_model_comparison.csv")[["target", "model", "val_macro_f1", "test_macro_f1", "test_acc", "test_recall_1", "test_cost"]], max_rows=10)
    if (FIGURES_DIR / "m5_tree_depth3.png").exists():
        doc.add_picture(str(FIGURES_DIR / "m5_tree_depth3.png"), width=Inches(6.0))
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m6_forecast_kse100.csv"), max_rows=10)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m6_anomaly_eval.csv"), max_rows=5)

    doc.add_heading("5.5 M7 KNN Twin Days & M8 K-Means Personalities / Regimes", level=2)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m7_knn_k_selection.csv"), max_rows=6)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "m8_stock_personalities.csv")[["symbol", "sector", "personality", "volatility_ann", "beta_kse100", "max_drawdown"]], max_rows=20)
    if (FIGURES_DIR / "m8_market_regimes.png").exists():
        doc.add_picture(str(FIGURES_DIR / "m8_market_regimes.png"), width=Inches(5.8))

    # 6. Layman Interpretation
    doc.add_heading("6. Layman Interpretation & Latest Report Card", level=1)
    _add_df_table(doc, pd.read_csv(PROCESSED_DIR / "trust_scores.csv"), max_rows=5)
    cards = pd.read_csv(PROCESSED_DIR / "report_cards.csv")
    k_card = cards.iloc[0]
    doc.add_paragraph(
        f"Latest KSE-100 Report Card ({k_card['date']}): {k_card['color']} ({k_card['color_label']}). "
        f"Mood: {k_card['mood_today']}. Signal: {k_card['direction_call']} (Trust: {k_card['trust_tier']}, {int(k_card['trust_cases'])} cases). "
        f"Why: {k_card['why']} Twin days: {k_card['twin_days_summary']}. "
        f"Roman Urdu: {k_card['roman_urdu']}"
    )

    # 7. Evaluation and Limitations
    doc.add_heading("7. Honest Evaluation & Limitations", level=1)
    doc.add_paragraph(
        "• Daily equity direction is inherently noisy: Bagging achieved 55.4% test accuracy (macro-F1 0.5467 vs Majority 0.3392), "
        "matching the PRD's realistic 52–58% expectation. During the 2022–2023 IMF/political crisis, volatility shifted sharply.\n"
        "• Price forecasting confirms random-walk behavior: Lag Regression (val MAE 680.26) barely edges Yesterday (683.79), "
        "while on Test Yesterday (1490.56) edges Lag Regression (1498.23) as index levels tripled past 169,000.\n"
        "• Limitations: Daily OHLCV only (no live order-book, intraday ticks, or Urdu/English news sentiment); 20-stock core universe; educational use only."
    )

    # 8. Conclusion and Future Work
    doc.add_heading("8. Conclusion and Future Work", level=1)
    doc.add_paragraph(
        "Stockify successfully integrates Labs 1–12 plus KNN and K-Means into an honest, explainable PSX risk guide. "
        "Future work includes adding automated news/PSX announcement sentiment, expanding the daily sector snapshot archive, "
        "and computing market-cap-weighted sector returns."
    )

    # 9. Appendix
    doc.add_heading("9. Appendix: Project Artifacts & Code", level=1)
    doc.add_paragraph(
        "• Notebooks: notebooks/01_data_collection.ipynb through 11_report_card.ipynb\n"
        "• Source Modules: src/collect_data.py, src/preprocess.py, src/m1_explore.py .. src/m9_report_card.py\n"
        "• Streamlit App: app/streamlit_app.py\n"
        "• Data Logs: data_sources.md, cleaning_log.md, reports/latest_report_card.md"
    )

    out_path = REPORTS_DIR / "final_report.docx"
    doc.save(out_path)
    print(f"Saved {out_path} ({out_path.stat().st_size:,} bytes)")
    return out_path


if __name__ == "__main__":
    build_final_report()
