"""The fiscal-aware weekly model: forecast demand, not the calendar.

A linear model on the weekly grain with calendar regressors — a trend, a smooth
fiscal-week seasonal (Fourier) basis, the period length, and a holiday flag.
Forecast weekly and aggregate up; never resample to calendar months.
"""

from __future__ import annotations

import pandas as pd
from sklearn.linear_model import LinearRegression

from src.features.calendar_features import design_matrix


class FiscalWeeklyModel:
    def __init__(self, n_harmonics: int = 2) -> None:
        self.n_harmonics = n_harmonics
        self.model_ = LinearRegression()
        self.columns_: list[str] = []

    def fit(self, frame: pd.DataFrame, value_col: str = "demand") -> FiscalWeeklyModel:
        design = design_matrix(frame, n_harmonics=self.n_harmonics)
        self.columns_ = list(design.columns)
        self.model_.fit(design.to_numpy(), frame[value_col].to_numpy())
        return self

    def predict(self, frame: pd.DataFrame) -> pd.Series:
        design = design_matrix(frame, n_harmonics=self.n_harmonics)
        design = design.reindex(columns=self.columns_, fill_value=0.0)
        preds = self.model_.predict(design.to_numpy())
        return pd.Series(preds, index=frame.index, name="fiscal_weekly")
