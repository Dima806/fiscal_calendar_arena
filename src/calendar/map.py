"""Gregorian date <-> fiscal (year, quarter, period, week) mapping.

``to_fiscal`` and ``to_gregorian`` are round-trip inverses on week boundaries,
and ``fiscal_frame`` builds the per-week backbone table every notebook uses.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.calendar.fiscal import month_lengths, period_boundaries, quarter_of_period
from src.calendar.weeks import (
    fiscal_year_end,
    fiscal_year_start,
    is_53_week_year,
    iso_week,
    weeks_in_fiscal_year,
)
from src.config import CalendarConfig, get_settings


def _resolve(config: CalendarConfig | None) -> CalendarConfig:
    return config if config is not None else get_settings().calendar


@dataclass(frozen=True)
class FiscalDate:
    fiscal_year: int
    fiscal_quarter: int
    fiscal_period: int  # fiscal "month", 1..12
    fiscal_week: int  # 1..52 or 1..53
    day_of_week: int  # 0..6 within the fiscal week


def to_fiscal(d: date, config: CalendarConfig | None = None) -> FiscalDate:
    """Map a Gregorian date to its fiscal coordinates."""
    cfg = _resolve(config)
    fiscal_year: int | None = None
    for candidate in range(d.year - 1, d.year + 2):
        if fiscal_year_start(candidate, cfg) <= d <= fiscal_year_end(candidate, cfg):
            fiscal_year = candidate
            break
    if fiscal_year is None:  # pragma: no cover - defensive
        raise ValueError(f"{d!r} could not be mapped to a fiscal year")

    delta = (d - fiscal_year_start(fiscal_year, cfg)).days
    week = delta // 7 + 1
    day_of_week = delta % 7
    bounds = period_boundaries(cfg.pattern, is_53_week_year(fiscal_year, cfg))
    period = next(i + 1 for i, bound in enumerate(bounds) if week <= bound)
    return FiscalDate(fiscal_year, quarter_of_period(period), period, week, day_of_week)


def to_gregorian(fd: FiscalDate, config: CalendarConfig | None = None) -> date:
    """Inverse of :func:`to_fiscal` (on the fiscal-week grid)."""
    cfg = _resolve(config)
    start = fiscal_year_start(fd.fiscal_year, cfg)
    return start + timedelta(days=(fd.fiscal_week - 1) * 7 + fd.day_of_week)


def fiscal_week_start(
    fiscal_year: int, fiscal_week: int, config: CalendarConfig | None = None
) -> date:
    cfg = _resolve(config)
    return fiscal_year_start(fiscal_year, cfg) + timedelta(days=(fiscal_week - 1) * 7)


def fiscal_frame(
    start_fy: int,
    end_fy: int,
    config: CalendarConfig | None = None,
) -> pd.DataFrame:
    """One row per fiscal week for ``start_fy..end_fy`` (inclusive).

    Columns: fiscal_year, fiscal_quarter, fiscal_period, fiscal_week,
    weeks_in_period, period_length, is_53_week_year, iso_year, iso_week.
    Index: ``week_start`` (Timestamp of the first day of each fiscal week).
    """
    cfg = _resolve(config)
    rows: list[dict[str, object]] = []
    for fy in range(start_fy, end_fy + 1):
        is53 = is_53_week_year(fy, cfg)
        n_weeks = weeks_in_fiscal_year(fy, cfg)
        lengths = month_lengths(cfg.pattern, is53)
        bounds = period_boundaries(cfg.pattern, is53)
        start = fiscal_year_start(fy, cfg)
        for week in range(1, n_weeks + 1):
            week_start = start + timedelta(days=(week - 1) * 7)
            period = next(i + 1 for i, bound in enumerate(bounds) if week <= bound)
            iso_year, iso_wk, _ = iso_week(week_start)
            rows.append(
                {
                    "week_start": pd.Timestamp(week_start),
                    "fiscal_year": fy,
                    "fiscal_quarter": quarter_of_period(period),
                    "fiscal_period": period,
                    "fiscal_week": week,
                    "weeks_in_period": lengths[period - 1],
                    "period_length": lengths[period - 1],
                    "is_53_week_year": is53,
                    "iso_year": iso_year,
                    "iso_week": iso_wk,
                }
            )
    return pd.DataFrame(rows).set_index("week_start")
