"""52- vs 53-week-year logic, year-end anchoring, and the ISO 8601 week-date.

A fiscal year is 52 weeks (364 days). The solar year is ~365.25 days, so the
year-end date drifts ~1.25 days earlier each year; roughly every 5-6 years a
53rd week is inserted to re-anchor. Which years get the extra week is *computed*
from the anchor rule, then validated against a reference calendar (see tests).
"""

from __future__ import annotations

from datetime import date, timedelta

from src.config import CalendarConfig


def nearest_weekday(anchor: date, weekday: int) -> date:
    """Return the occurrence of ``weekday`` (Mon=0..Sun=6) nearest to ``anchor``."""
    offset = (anchor.weekday() - weekday) % 7  # days back to the previous `weekday`
    previous = anchor - timedelta(days=offset)
    following = previous + timedelta(days=7)
    # 7 is odd, so there is never an exact tie.
    return previous if (anchor - previous) <= (following - anchor) else following


def fiscal_year_end(fiscal_year: int, config: CalendarConfig) -> date:
    """Last day of ``fiscal_year`` = year-end weekday nearest the anchor date."""
    anchor = date(fiscal_year + 1, config.anchor_month, config.anchor_day)
    return nearest_weekday(anchor, config.year_end_weekday)


def fiscal_year_start(fiscal_year: int, config: CalendarConfig) -> date:
    """First day of ``fiscal_year`` = the day after the previous year-end."""
    return fiscal_year_end(fiscal_year - 1, config) + timedelta(days=1)


def weeks_in_fiscal_year(fiscal_year: int, config: CalendarConfig) -> int:
    """52 or 53, from the span between consecutive year-ends."""
    span = (fiscal_year_end(fiscal_year, config) - fiscal_year_end(fiscal_year - 1, config)).days
    return span // 7


def is_53_week_year(fiscal_year: int, config: CalendarConfig) -> bool:
    return weeks_in_fiscal_year(fiscal_year, config) == 53


def iso_week(d: date) -> tuple[int, int, int]:
    """(iso_year, iso_week, iso_weekday) — an independent 52/53-week reference."""
    iso = d.isocalendar()
    return (iso.year, iso.week, iso.weekday)
