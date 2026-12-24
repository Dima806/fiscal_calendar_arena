"""The fiscal-calendar engine (the core deliverable).

Absolute imports mean ``import calendar`` inside this package still resolves to
the Python standard-library module; nothing is shadowed at runtime.
"""

from __future__ import annotations

from src.calendar.align import date_yoy, fiscal_week_yoy, period_total_yoy
from src.calendar.fiscal import PATTERNS, month_lengths, period_boundaries, quarter_of_period
from src.calendar.map import FiscalDate, fiscal_frame, fiscal_week_start, to_fiscal, to_gregorian
from src.calendar.weeks import (
    fiscal_year_end,
    fiscal_year_start,
    is_53_week_year,
    iso_week,
    nearest_weekday,
    weeks_in_fiscal_year,
)

__all__ = [
    "PATTERNS",
    "FiscalDate",
    "date_yoy",
    "fiscal_frame",
    "fiscal_week_start",
    "fiscal_week_yoy",
    "fiscal_year_end",
    "fiscal_year_start",
    "is_53_week_year",
    "iso_week",
    "month_lengths",
    "nearest_weekday",
    "period_boundaries",
    "period_total_yoy",
    "quarter_of_period",
    "to_fiscal",
    "to_gregorian",
    "weeks_in_fiscal_year",
]
