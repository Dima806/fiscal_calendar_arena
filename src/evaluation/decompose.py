"""Separate the calendar artifact from the real signal, against the truth.

The phantom-seasonality decomposition: roll flat weekly demand up to fiscal (or
calendar) month totals and the 4-vs-5-week swing appears; divide by
weeks-in-period and it vanishes.
"""

from __future__ import annotations

import pandas as pd

from src.features.calendar_features import period_features


def calendar_month_totals(frame: pd.DataFrame, value_col: str = "demand") -> pd.Series:
    """Totals by *Gregorian* calendar month (the default resample-to-monthly move)."""
    return frame[value_col].resample("ME").sum()


def phantom_table(frame: pd.DataFrame, value_col: str = "true_demand") -> pd.DataFrame:
    """Fiscal-month totals plus the per-week average that removes the phantom swing."""
    table = period_features(frame, value_col=value_col)
    table["per_week"] = table["total"] / table["weeks_in_period"]
    return table


def seasonality_strength(values: pd.Series) -> float:
    """Coefficient of variation — a scale-free measure of apparent seasonality."""
    mean = float(values.mean())
    if mean == 0.0:
        return 0.0
    return float(values.std(ddof=0) / mean)
