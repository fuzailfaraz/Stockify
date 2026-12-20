"""Generate the 11 PRD-aligned Jupyter notebooks (01_data_collection.ipynb .. 11_report_card.ipynb)."""

from pathlib import Path
import nbformat as nbf

NB_DIR = Path(__file__).resolve().parent.parent / "notebooks"


def _make_nb(title: str, subtitle: str, cells_spec: list[tuple[str, str]]) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    cells = [nbf.v4.new_markdown_cell(f"# {title}\n\n{subtitle}\n\n> *Educational project (Data Mining Lab). Stockify is not financial advice.*")]
    for kind, src in cells_spec:
        if kind == "md":
            cells.append(nbf.v4.new_markdown_cell(src))
        else:
            cells.append(nbf.v4.new_code_cell(src))
    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.15"},
    }
    return nb


SETUP_CODE = (
    "import sys\n"
    "from pathlib import Path\n"
    "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
    "if str(ROOT) not in sys.path:\n"
    "    sys.path.insert(0, str(ROOT))\n"
    "import pandas as pd\n"
    "import numpy as np\n"
    "from src.config import PROCESSED_DIR, RAW_DIR, INTERIM_DIR, FIGURES_DIR, RANDOM_STATE"
)


NOTEBOOKS = [
    (
        "01_data_collection.ipynb",
        "Notebook 01: PSX & Yahoo Finance Data Collection",
        "PRD Section 6, 7 & Appendix A: Collect 20 PSX stocks + KSE-100 (2018-2026), cross-check two sources, and archive PSX sector snapshots.",
        [
            ("code", SETUP_CODE),
            ("md", "## 1. Stock Universe & Two-Source Strategy\n- **Official PSX Data Portal (`dps.psx.com.pk` via `psxdata`)** for all 20 stocks + `KSE100` index + 38 sectors + 1,086 symbol mappings.\n- **Yahoo Finance (`v8/finance/chart`)** for `adj_close` + external macro series (`PKR=X`, `BZ=F`).\n- To re-download from scratch, run `python -m src.collect_data --download` and `python -m src.collect_sector_universe`."),
            ("code", "cc = pd.read_csv(RAW_DIR / 'cross_check_yahoo_vs_psx.csv')\nprint(f'Cross-checked pairs: {len(cc)}')\ndisplay(cc.head(20))"),
            ("md", "## 2. Sector Snapshot & KSE-100 Constituents (Appendix A)"),
            ("code", "snap = pd.read_csv(RAW_DIR / 'sector_snapshot.csv')\nconst = pd.read_csv(RAW_DIR / 'kse100_constituents.csv')\nprint('Sectors in snapshot:', len(snap), '| KSE-100 constituents:', len(const))\ndisplay(snap.head(10))"),
        ],
    ),
    (
        "02_cleaning_and_eda.ipynb",
        "Notebook 02: Data Cleaning, Calendar Alignment & EDA (Labs 1-2)",
        "PRD Sections 8 & 10 (M1): Missing values, master KSE-100 trading calendar, corporate action fixes, IQR outlier audit, and sector EDA.",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m1_explore import run_m1_explore"),
            ("md", "## 1. Missing Value Audit & Cleaning Pipeline\nExecuted via `python -m src.preprocess`; intermediate outputs are saved in `data/interim/` and documented in `cleaning_log.md`."),
            ("code", "miss = pd.read_csv(INTERIM_DIR / 'missing_report_per_stock.csv')\ndisplay(miss)\niqr = pd.read_csv(INTERIM_DIR / 'iqr_outlier_audit.csv')\ndisplay(iqr.head(10))"),
            ("md", "## 2. M1 Explore: Sector Return & Volatility Summary (Labs 1-2)"),
            ("code", "res = run_m1_explore()\ndisplay(res['sector_stats'])\ndisplay(Image(filename=str(FIGURES_DIR / 'm1_return_vs_volume.png')))\ndisplay(Image(filename=str(FIGURES_DIR / 'm1_sector_summary.png')))"),
        ],
    ),
    (
        "03_events_and_baskets.ipynb",
        "Notebook 03: Event Labeling, Pakistan Event Layer & Baskets",
        "PRD Sections 8.7, 8.8 & 8.9: BigDrop..BigRise labels (train-only quantiles), Pakistan calendar (`events.csv`), and boolean basket matrices.",
        [
            ("code", SETUP_CODE),
            ("md", "## 1. Pakistan Event Layer (`events.csv`)"),
            ("code", "events = pd.read_csv(PROCESSED_DIR / 'events.csv', parse_dates=['date'])\nprint(events['event_type'].value_counts())\ndisplay(events.tail(15))"),
            ("md", "## 2. Daily Basket & Next-Day Predictive Basket"),
            ("code", "baskets = pd.read_csv(PROCESSED_DIR / 'baskets.csv', parse_dates=['date']).set_index('date')\npred_b = pd.read_csv(PROCESSED_DIR / 'baskets_predictive.csv', parse_dates=['date']).set_index('date')\nprint('Same-day basket shape:', baskets.shape)\nprint('Predictive basket shape:', pred_b.shape)\ndisplay(baskets.iloc[-5:, :10])"),
        ],
    ),
    (
        "04_association_rules.ipynb",
        "Notebook 04: Co-Movement & Next-Day Association Rules (Labs 3-4)",
        "PRD M2: Apriori mining on daily baskets with Support, Confidence, and Lift (>= 1.2), plus Lab 4 high-confidence / lift~1 contrast.",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m2_rules import run_m2_rules"),
            ("code", "res = run_m2_rules()\nprint('--- Top 10 Co-Movement Rules ---')\ndisplay(res['comovement'][['antecedents_str','consequents_str','support','confidence','lift','test_confidence','test_lift']].head(10))\nprint('--- Top 10 Next-Day Predictive Rules ---')\ndisplay(res['predictive'][['antecedents_str','consequents_str','support','confidence','lift','test_confidence','test_lift','test_cases']].head(10))"),
            ("md", "## Why High Confidence Alone Misleads (Lab 4)\nRules predicting common `Flat` days achieve high confidence (~50%+) yet `lift ~ 1.0`, meaning the antecedent provides no real edge over baseline frequency."),
            ("code", "display(res['trivial'])\ndisplay(Image(filename=str(FIGURES_DIR / 'm2_rules_scatter.png')))"),
        ],
    ),
    (
        "05_mis_rare_events.ipynb",
        "Notebook 05: Crash Early-Warning via MIS Rare-Pattern Mining (Labs 6-7)",
        "PRD M3: Item-specific Minimum Supports (M -> L -> F1 -> C2 -> F2 -> C3 -> F3) + Lab 6 B3 sensitivity test.",
        [
            ("code", SETUP_CODE + "\nfrom src.m3_mis import run_m3_mis"),
            ("code", "res = run_m3_mis()\nprint('--- Assigned MIS Table ---')\ndisplay(res['mis_table'])\nprint('--- Top Crash Warning Rules ---')\ndisplay(res['rules'].head(15))"),
            ("md", "## MIS Floor & Support-Difference Sensitivity (Lab 6 B3)"),
            ("code", "display(res['sensitivity'])"),
        ],
    ),
    (
        "06_sequences.ipynb",
        "Notebook 06: Sequence Mining, Transition Heatmap & 3-Drop Funnel (Lab 5)",
        "PRD M4: Bigram transition matrix P(next|current), contiguous 3/4-grams ending in BigDrop, sector lead sequences, and 3-drop funnel analysis.",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m4_sequences import run_m4_sequences"),
            ("code", "res = run_m4_sequences()\ndisplay(Image(filename=str(FIGURES_DIR / 'm4_transition_heatmap.png')))\ndisplay(res['funnel'])\ndisplay(res['crash_3grams'].head(10))"),
            ("code", "sec_seq = pd.read_csv(PROCESSED_DIR / 'm4_sector_crash_sequences.csv')\ndisplay(sec_seq)"),
        ],
    ),
    (
        "07_classification.ipynb",
        "Notebook 07: Direction & Crash Risk Classification (Labs 8 & 11)",
        "PRD M5: Information Gain ranking, depth-3 Decision Tree, Majority Baseline, Bagging, AdaBoost with TimeSeriesSplit and Cost = FP + 3*FN.",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m5_models import run_m5_models"),
            ("code", "res = run_m5_models()\nprint('--- Top 12 Features by Information Gain (up_next) ---')\ndisplay(res['ig'][res['ig']['target']=='up_next'].head(12))\nprint('--- Chronological Model Comparison ---')\ndisplay(res['comparison'])\ndisplay(Image(filename=str(FIGURES_DIR / 'm5_tree_depth3.png')))"),
            ("md", "## Robustness Across Market Windows (Pre-2022, 2022-23 Crisis, 2024 Val, 2025-26 Test)"),
            ("code", "display(res['robustness'])"),
        ],
    ),
    (
        "08_forecast_and_anomaly.ipynb",
        "Notebook 08: Price Forecasting & Anomaly Alerts (Lab 12)",
        "PRD M6: Yesterday/Last-week naive baselines, SMA, WMA, EMA, Lag Regression (MAE/RMSE) and 10-day MA IQR (1.5x vs 5.0x) + Isolation Forest.",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m6_forecast_anomaly import run_m6_forecast_anomaly"),
            ("code", "res = run_m6_forecast_anomaly()\ndisplay(res['forecast'])\ndisplay(res['anomaly_eval'])\ndisplay(Image(filename=str(FIGURES_DIR / 'm6_anomaly_residuals.png')))"),
        ],
    ),
    (
        "09_knn_twin_days.ipynb",
        "Notebook 09: Historical Twin Days with KNN (New Module M7)",
        "PRD M7: Tune k on Validation macro-F1 (5, 11, 21, 31) and inspect the 20 strictly-past trading days most similar to the latest session.",
        [
            ("code", SETUP_CODE + "\nfrom src.m7_knn import run_m7_knn"),
            ("code", "res = run_m7_knn()\ndisplay(res['k_selection'])\ndisplay(res['latest_twins']['twins'])"),
        ],
    ),
    (
        "10_kmeans_personality_regime.ipynb",
        "Notebook 10: Stock Personalities & Market Mood Regimes with K-Means (New Module M8)",
        "PRD M8: Cluster 20 stocks into Steady/Balanced/Aggressive/Wild (elbow + silhouette) and cluster market days into Calm/Nervous/Panic (train-only fit).",
        [
            ("code", SETUP_CODE + "\nfrom IPython.display import Image, display\nfrom src.m8_kmeans import run_m8_kmeans"),
            ("code", "res = run_m8_kmeans()\ndisplay(res['k_selection'])\ndisplay(res['personalities'][['symbol','sector','personality','volatility_ann','beta_kse100','max_drawdown','share_big_drop']])\ndisplay(Image(filename=str(FIGURES_DIR / 'm8_personality_k_selection.png')))\ndisplay(Image(filename=str(FIGURES_DIR / 'm8_market_regimes.png')))"),
        ],
    ),
    (
        "11_report_card.ipynb",
        "Notebook 11: Trust Score & Plain-Language Report Card (M9)",
        "PRD M9: Combine M1-M8 outputs with Test-Set Trust Scores into an English + Roman Urdu traffic-light Report Card.",
        [
            ("code", SETUP_CODE + "\nfrom src.m9_report_card import run_m9_report_card"),
            ("code", "res = run_m9_report_card()\nprint('--- Signal Trust Scores ---')\ndisplay(res['trust_scores'])\nprint('--- KSE-100 & Stock Report Cards ---')\ndisplay(res['cards'][['symbol','sector','personality','close','ret_pct','color','direction_call','crash_watch_5d','abnormal_today','roman_urdu']])"),
        ],
    ),
]


def generate_all() -> None:
    NB_DIR.mkdir(parents=True, exist_ok=True)
    for fname, title, subtitle, spec in NOTEBOOKS:
        nb = _make_nb(title, subtitle, spec)
        out = NB_DIR / fname
        nbf.write(nb, out)
        print(f"Created {out.name}")


if __name__ == "__main__":
    generate_all()
