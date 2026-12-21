"""Data loading and saving helpers for Stockify."""

from pathlib import Path
import pandas as pd
from src.config import RAW_DIR, INTERIM_DIR, PROCESSED_DIR, TICKER_SECTORS, INDEX_SYMBOL


def ensure_dirs() -> None:
    """Create standard data and report directories if missing."""
    for d in (RAW_DIR, INTERIM_DIR, PROCESSED_DIR):
        d.mkdir(parents=True, exist_ok=True)


def load_raw_prices(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Combine all raw PSX stock and index CSVs into one standardized long DataFrame."""
    psx_dir = raw_dir / "psx"
    source_dir = psx_dir if psx_dir.exists() else raw_dir
    frames = []
    valid_symbols = set(TICKER_SECTORS.keys()) | {INDEX_SYMBOL}
    for f in sorted(source_dir.glob("*.csv")):
        if f.stem not in valid_symbols:
            continue
        df = pd.read_csv(f)
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        if "date" not in df.columns:
            # Handle unnamed index column if exported without name
            first_col = df.columns[0]
            df = df.rename(columns={first_col: "date"})
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])
        df["symbol"] = f.stem
        frames.append(df)

    if not frames:
        raise FileNotFoundError(f"No matching raw ticker CSVs found in {source_dir}")

    all_px = pd.concat(frames, ignore_index=True)
    if "adj_close" not in all_px.columns and "close" in all_px.columns:
        all_px["adj_close"] = all_px["close"]

    all_px["sector"] = all_px["symbol"].map(TICKER_SECTORS).fillna("Index")
    keep_cols = ["date", "symbol", "sector", "open", "high", "low", "close", "adj_close", "volume"]
    for col in keep_cols:
        if col not in all_px.columns:
            all_px[col] = pd.NA
    all_px = all_px[keep_cols]
    all_px = all_px.sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"]).reset_index(drop=True)
    return all_px


def load_processed(name: str, parse_dates: list[str] | None = None) -> pd.DataFrame:
    """Load a processed CSV from data/processed/."""
    path = PROCESSED_DIR / name
    return pd.read_csv(path, parse_dates=parse_dates or ["date"])
