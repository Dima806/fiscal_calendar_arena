"""The fiscal-aware approaches beat the calendar/date ones against the planted truth."""

from __future__ import annotations

from src.evaluation.comparison import run_arena
from src.synthetic.generate import generate


def test_fiscal_week_alignment_beats_date_alignment() -> None:
    # A strongly seasonal series; hold out FY2024, the year *after* the 53-week FY2023,
    # where date-based alignment is one fiscal week off all year.
    seasonal = generate("seasonal", amplitude=0.4)
    result = run_arena(seasonal, holdout_fy=2024)
    fiscal = result.loc["seasonal_naive_by_fiscal_week"]
    date = result.loc["seasonal_naive_by_date"]
    assert fiscal["rmse"] < date["rmse"]
    assert fiscal["mase"] < date["mase"]


def test_fiscal_weekly_model_beats_calendar_month_model() -> None:
    seasonal = generate("seasonal", amplitude=0.4)
    result = run_arena(seasonal, holdout_fy=2024)
    assert result.loc["fiscal_weekly", "rmse"] < result.loc["calendar_month", "rmse"]
    # The fiscal-aware weekly model is the best performer overall.
    assert result["rmse"].idxmin() == "fiscal_weekly"
