"""Regressors that let a model forecast demand instead of the calendar.

Period length (weeks-per-period), trading/weekend days, a 53-week-year flag, a
weekly trend index, and a smooth fiscal-week seasonal (Fourier) basis. The
single most important one is ``weeks_in_period``: it is what turns the phantom
seasonality from a hidden corruption into an explicit, modelable input.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WEEKS_PER_YEAR = 52.0
TRADING_DAYS_PER_WEEK = 5
WEEKEND_DAYS_PER_WEEK = 2


def add_time_index(frame: pd.DataFrame) -> pd.DataFrame:
    """Add a 0-based weekly trend index ``t`` and ``years_elapsed``."""
    out = frame.copy()
    out["t"] = np.arange(len(out), dtype=float)
    out["years_elapsed"] = out["t"] / WEEKS_PER_YEAR
    return out


def add_trading_days(frame: pd.DataFrame) -> pd.DataFrame:
    """Add per-week trading/weekend-day counts (constant 5/2 for a 7-day week)."""
    out = frame.copy()
    out["trading_days"] = TRADING_DAYS_PER_WEEK
    out["weekend_days"] = WEEKEND_DAYS_PER_WEEK
    return out


def add_fourier(frame: pd.DataFrame, n_harmonics: int = 2) -> pd.DataFrame:
    """Add smooth fiscal-week seasonal terms sin/cos(2*pi*k*week/52)."""
    out = frame.copy()
    phase = 2.0 * np.pi * (out["fiscal_week"].to_numpy() - 1) / WEEKS_PER_YEAR
    for k in range(1, n_harmonics + 1):
        out[f"sin_{k}"] = np.sin(k * phase)
        out[f"cos_{k}"] = np.cos(k * phase)
    return out


def period_features(frame: pd.DataFrame, value_col: str | None = None) -> pd.DataFrame:
    """Aggregate a weekly frame to fiscal periods (months) with calendar regressors.

    Returns one row per (fiscal_year, fiscal_period): weeks_in_period,
    trading_days, weekend_days, is_53_week_year, and the summed ``value_col``.
    """
    group = frame.groupby(["fiscal_year", "fiscal_period"], as_index=False)
    out = group.agg(
        fiscal_quarter=("fiscal_quarter", "first"),
        weeks_in_period=("fiscal_week", "size"),
        is_53_week_year=("is_53_week_year", "first"),
    )
    out["trading_days"] = out["weeks_in_period"] * TRADING_DAYS_PER_WEEK
    out["weekend_days"] = out["weeks_in_period"] * WEEKEND_DAYS_PER_WEEK
    if value_col is not None:
        totals = group[value_col].sum().rename(columns={value_col: "total"})
        out = out.merge(totals, on=["fiscal_year", "fiscal_period"])
    return out


def per_week_average(period_frame: pd.DataFrame, total_col: str = "total") -> pd.Series:
    """Divide period totals by weeks-in-period: the fix that removes phantom seasonality."""
    return period_frame[total_col] / period_frame["weeks_in_period"]


def design_matrix(frame: pd.DataFrame, n_harmonics: int = 2) -> pd.DataFrame:
    """Weekly design matrix for the fiscal-aware model."""
    out = add_fourier(add_time_index(frame), n_harmonics=n_harmonics)
    cols = ["t", "weeks_in_period"]
    cols += [f"sin_{k}" for k in range(1, n_harmonics + 1)]
    cols += [f"cos_{k}" for k in range(1, n_harmonics + 1)]
    if "is_holiday_week" in out.columns:
        out["is_holiday_week"] = out["is_holiday_week"].astype(float)
        cols.append("is_holiday_week")
    return out[cols]
