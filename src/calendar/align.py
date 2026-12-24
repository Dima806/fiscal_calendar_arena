"""Honest year-over-year: align by fiscal week, not by calendar date.

- :func:`fiscal_week_yoy` compares fiscal week W this year to week W last year.
- :func:`period_total_yoy` is the naive dashboard comparison (period-index
  totals) that the 53rd week silently breaks.
- :func:`date_yoy` is the plain Gregorian shift, for illustration.
"""

from __future__ import annotations

import pandas as pd


def fiscal_week_yoy(df: pd.DataFrame, value_col: str, fill_week_53: bool = True) -> pd.DataFrame:
    """Return ``df`` with ``prev`` (same fiscal week last year) and ``yoy`` columns.

    When ``fill_week_53`` is set, a current week 53 with no prior-year week 53
    falls back to the prior year's week 52 so the comparison is still defined.
    """
    cur = df[["fiscal_year", "fiscal_week", value_col]].copy()
    prev = cur.rename(columns={value_col: "prev"}).copy()
    prev["fiscal_year"] = prev["fiscal_year"] + 1
    merged = cur.merge(prev, on=["fiscal_year", "fiscal_week"], how="left")

    if fill_week_53:
        fallback = df.loc[df["fiscal_week"] == 52, ["fiscal_year", value_col]].copy()
        fallback = fallback.rename(columns={value_col: "prev52"})
        fallback["fiscal_year"] = fallback["fiscal_year"] + 1
        merged = merged.merge(fallback, on="fiscal_year", how="left")
        mask = merged["prev"].isna() & (merged["fiscal_week"] == 53)
        merged.loc[mask, "prev"] = merged.loc[mask, "prev52"]
        merged = merged.drop(columns="prev52")

    merged["yoy"] = merged[value_col] / merged["prev"] - 1.0
    merged.index = df.index
    return merged


def period_total_yoy(
    df: pd.DataFrame,
    value_col: str,
    grain: str = "fiscal_quarter",
) -> pd.DataFrame:
    """Naive period-index YoY: compare each fiscal period total to last year's.

    This is what dashboards report ("Q4 vs last Q4"). It silently compares a
    14-week quarter against a 13-week one around a 53-week year.
    """
    totals = df.groupby(["fiscal_year", grain], as_index=False)[value_col].sum()
    prev = totals.rename(columns={value_col: "prev"}).copy()
    prev["fiscal_year"] = prev["fiscal_year"] + 1
    merged = totals.merge(prev, on=["fiscal_year", grain], how="left")
    merged["yoy"] = merged[value_col] / merged["prev"] - 1.0
    return merged


def date_yoy(series: pd.Series, weeks: int = 52) -> pd.Series:
    """Plain Gregorian YoY: this week vs ``weeks`` positions ago."""
    return series / series.shift(weeks) - 1.0
