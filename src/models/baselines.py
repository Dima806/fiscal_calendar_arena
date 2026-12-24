"""Two seasonal-naive baselines that make the alignment point by themselves.

- :func:`seasonal_naive_by_fiscal_week` predicts week W from last year's week W
  (the honest comparison).
- :func:`seasonal_naive_by_date` predicts from 52 positions (364 days) ago. In a
  normal year the two coincide; across a 53-week year the date version lands one
  fiscal week off and tracks the wrong seasonal phase.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def seasonal_naive_by_fiscal_week(
    frame: pd.DataFrame,
    holdout_mask: pd.Series,
    value_col: str = "demand",
) -> pd.Series:
    """Forecast holdout weeks as the same fiscal week of the prior fiscal year."""
    lookup = {
        (int(fy), int(wk)): val
        for fy, wk, val in zip(
            frame["fiscal_year"], frame["fiscal_week"], frame[value_col], strict=False
        )
    }
    preds: list[float] = []
    for fy, wk in zip(
        frame.loc[holdout_mask, "fiscal_year"],
        frame.loc[holdout_mask, "fiscal_week"],
        strict=False,
    ):
        value = lookup.get((int(fy) - 1, int(wk)))
        if value is None:  # e.g. current week 53 with no prior-year week 53
            value = lookup.get((int(fy) - 1, 52))
        preds.append(float("nan") if value is None else float(value))
    return pd.Series(preds, index=frame.index[holdout_mask.to_numpy()], name="snaive_fiscal")


def seasonal_naive_by_date(
    frame: pd.DataFrame,
    holdout_mask: pd.Series,
    value_col: str = "demand",
    weeks_back: int = 52,
) -> pd.Series:
    """Forecast holdout weeks as the value ``weeks_back`` rows (364 days) earlier."""
    shifted = frame[value_col].shift(weeks_back).to_numpy()
    preds = shifted[holdout_mask.to_numpy()]
    return pd.Series(
        np.asarray(preds, dtype=float),
        index=frame.index[holdout_mask.to_numpy()],
        name="snaive_date",
    )
