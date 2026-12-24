"""Fiscal-aware rolling-origin cross-validation (does not leak).

Splits respect the fiscal structure: every test block is a whole fiscal year,
and training uses only strictly-earlier fiscal years. This is temporal
cross-validation done right (cf. data_leakage_101).
"""

from __future__ import annotations

import pandas as pd


def fiscal_year_splits(
    frame: pd.DataFrame,
    min_train_years: int = 3,
) -> list[tuple[pd.Series, pd.Series]]:
    """Expanding-window splits, one test fiscal year at a time."""
    years = sorted(frame["fiscal_year"].unique())
    splits: list[tuple[pd.Series, pd.Series]] = []
    for test_year in years[min_train_years:]:
        train_mask = frame["fiscal_year"] < test_year
        test_mask = frame["fiscal_year"] == test_year
        splits.append((train_mask, test_mask))
    return splits
