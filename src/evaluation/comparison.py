"""The arena harness: run every model on a holdout fiscal year, score vs truth."""

from __future__ import annotations

import pandas as pd

from src.evaluation.metrics import mase, rmse
from src.models.baselines import seasonal_naive_by_date, seasonal_naive_by_fiscal_week
from src.models.calendar_month import CalendarMonthModel
from src.models.fiscal_weekly import FiscalWeeklyModel

WEEKLY_SEASON = 52


def split_holdout(frame: pd.DataFrame, holdout_fy: int) -> tuple[pd.Series, pd.Series]:
    train_mask = frame["fiscal_year"] < holdout_fy
    test_mask = frame["fiscal_year"] == holdout_fy
    return train_mask, test_mask


def run_arena(
    frame: pd.DataFrame,
    holdout_fy: int,
    truth_col: str = "true_demand",
    obs_col: str = "demand",
) -> pd.DataFrame:
    """Return a per-model table of RMSE and MASE against the planted truth."""
    train_mask, test_mask = split_holdout(frame, holdout_fy)
    y_true = frame.loc[test_mask, truth_col]
    y_train = frame.loc[train_mask, obs_col]

    predictions: dict[str, pd.Series] = {
        "seasonal_naive_by_date": seasonal_naive_by_date(frame, test_mask, obs_col),
        "calendar_month": CalendarMonthModel(method="ets")
        .fit(frame.loc[train_mask], obs_col)
        .predict_weeks(frame.loc[test_mask]),
        "seasonal_naive_by_fiscal_week": seasonal_naive_by_fiscal_week(frame, test_mask, obs_col),
        "fiscal_weekly": FiscalWeeklyModel()
        .fit(frame.loc[train_mask], obs_col)
        .predict(frame.loc[test_mask]),
    }

    rows = {
        name: {
            "rmse": rmse(y_true, pred),
            "mase": mase(y_true, pred, y_train, WEEKLY_SEASON),
        }
        for name, pred in predictions.items()
    }
    out = pd.DataFrame(rows).T
    out.index.name = "model"
    return out
