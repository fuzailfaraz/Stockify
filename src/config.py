"""Project-wide configuration, paths, stock universe, and chronological splits."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"

RANDOM_STATE = 7
START_DATE = "2018-01-01"

# Chronological split boundaries (PRD Section 8.10)
TRAIN_END = "2023-12-31"
VAL_START = "2024-01-01"
VAL_END = "2024-12-31"
TEST_START = "2025-01-01"

# Suggested 20 PSX stocks across sectors + KSE-100 index (PRD Section 6)
# Verified / updated during data collection if any ticker has incomplete history.
TICKER_SECTORS = {
    # Oil & Gas
    "OGDC": "Oil&Gas",
    "PPL": "Oil&Gas",
    "PSO": "Oil&Gas",
    "MARI": "Oil&Gas",
    # Banks
    "HBL": "Bank",
    "UBL": "Bank",
    "MCB": "Bank",
    "MEBL": "Bank",
    # Cement
    "LUCK": "Cement",
    "DGKC": "Cement",
    "MLCF": "Cement",
    # Fertilizer (ENGRO restructured into ENGROH in Jan 2025; documented in data_sources.md)
    "FFC": "Fertilizer",
    "EFERT": "Fertilizer",
    "ENGROH": "Fertilizer",
    # Power
    "HUBC": "Power",
    # Tech
    "SYS": "Tech",
    "TRG": "Tech",
    # Others (defensive / consumer names to fill to 20)
    "NESTLE": "Others",
    "PAKT": "Others",
    "COLG": "Others",
}

INDEX_SYMBOL = "KSE100"
YAHOO_INDEX_TICKER = "^KSE"
EXTERNAL_TICKERS = {
    "USDPKR": "PKR=X",
    "BRENT": "BZ=F",
}

# Fixed return event thresholds for index (PRD Section 8.7)
INDEX_EVENT_BINS = [-1.0, -0.02, -0.005, 0.005, 0.02, 10.0]
EVENT_LABELS = ["BigDrop", "Drop", "Flat", "Rise", "BigRise"]

# Evaluation cost: Cost = FP + 3 * FN (PRD Section 3, 12)
FN_COST_WEIGHT = 3
