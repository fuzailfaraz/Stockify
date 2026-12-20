"""Chronological splitting utilities (no future leakage)."""

import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from src.config import TRAIN_END, VAL_START, VAL_END, TEST_START


def chronological_split(
    df: pd.DataFrame,
    date_col: str = "date",
    train_end: str = TRAIN_END,
    val_start: str = VAL_START,
    val_end: str = VAL_END,
    test_start: str = TEST_START,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a DataFrame strictly by date into (train, validation, test)."""
    dates = pd.to_datetime(df[date_col])
    train = df[dates <= pd.Timestamp(train_end)].copy()
    val = df[(dates >= pd.Timestamp(val_start)) & (dates <= pd.Timestamp(val_end))].copy()
    test = df[dates >= pd.Timestamp(test_start)].copy()
    return train, val, test


def get_ts_cv(n_splits: int = 5) -> TimeSeriesSplit:
    """Return scikit-learn TimeSeriesSplit for cross-validation inside train."""
    return TimeSeriesSplit(n_splits=n_splits)
