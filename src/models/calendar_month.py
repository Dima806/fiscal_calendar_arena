"""The naive calendar-month model — the default everyone builds, done faithfully.

It resamples the weekly series to *calendar* months, fits a seasonal model
(ETS, with a seasonal-naive fallback), forecasts monthly totals, then spreads
each total evenly across the weeks of that month. Because calendar-month totals
carry the phantom (4-vs-5-week) seasonality, the weekly path it implies wobbles
away from smooth truth. This class exists to demonstrate the wrong way.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


class CalendarMonthModel:
    def __init__(self, method: str = "ets", seasonal_periods: int = 12) -> None:
        self.method = method
        self.seasonal_periods = seasonal_periods
        self.monthly_: pd.Series | None = None
        self._fitted = None
        self._weekly_mean = 0.0

    def fit(self, frame: pd.DataFrame, value_col: str = "demand") -> CalendarMonthModel:
        monthly = frame[value_col].resample("ME").sum()
        self.monthly_ = monthly
        self._weekly_mean = float(frame[value_col].mean())
        if self.method == "ets" and len(monthly) >= 2 * self.seasonal_periods:
            try:
                from statsmodels.tsa.holtwinters import ExponentialSmoothing

                self._fitted = ExponentialSmoothing(
                    monthly.to_numpy(),
                    trend="add",
                    seasonal="add",
                    seasonal_periods=self.seasonal_periods,
                ).fit()
            except Exception:  # noqa: BLE001 - fall back to a deterministic model
                self._fitted = None
        return self

    def _month_totals(self, target_periods: list[pd.Period]) -> dict[pd.Period, float]:
        assert self.monthly_ is not None
        index = pd.DatetimeIndex(self.monthly_.index).to_period("M")
        hist = {p: float(v) for p, v in zip(index, self.monthly_.to_numpy(), strict=False)}
        last_period = max(hist)
        totals: dict[pd.Period, float] = {}
        if self._fitted is not None:
            steps = max((p - last_period).n for p in target_periods)
            forecast = np.asarray(self._fitted.forecast(steps), dtype=float)
            for p in target_periods:
                idx = (p - last_period).n - 1
                totals[p] = (
                    float(forecast[idx]) if 0 <= idx < len(forecast) else self._weekly_mean * 4.3
                )
        else:  # seasonal naive on calendar months
            for p in target_periods:
                totals[p] = hist.get(p - self.seasonal_periods, self._weekly_mean * 4.3)
        return totals

    def predict_weeks(self, target_frame: pd.DataFrame) -> pd.Series:
        """Weekly predictions for ``target_frame`` by even monthly disaggregation."""
        periods = pd.DatetimeIndex(target_frame.index).to_period("M")
        unique_periods = sorted(set(periods))
        totals = self._month_totals(unique_periods)
        counts = periods.value_counts()
        values = [totals[p] / int(counts[p]) for p in periods]
        return pd.Series(values, index=target_frame.index, name="calendar_month")
