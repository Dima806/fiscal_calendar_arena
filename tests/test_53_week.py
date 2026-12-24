"""53-week fiscal years are detected correctly over a long span (vs the NRF reference)."""

from __future__ import annotations

from src.calendar.weeks import (
    fiscal_year_end,
    fiscal_year_start,
    is_53_week_year,
    weeks_in_fiscal_year,
)
from src.config import CalendarConfig

# Published NRF 4-5-4 53-week fiscal years.
NRF_53_WEEK_YEARS = {2006, 2012, 2017, 2023, 2028, 2034}


def test_detection_matches_nrf_reference() -> None:
    cfg = CalendarConfig()
    detected = {fy for fy in range(2001, 2040) if is_53_week_year(fy, cfg)}
    assert detected == NRF_53_WEEK_YEARS


def test_every_year_is_52_or_53_weeks() -> None:
    cfg = CalendarConfig()
    for fy in range(1995, 2051):
        assert weeks_in_fiscal_year(fy, cfg) in (52, 53)


def test_53_week_year_spans_371_days() -> None:
    cfg = CalendarConfig()
    for fy in NRF_53_WEEK_YEARS:
        span = (fiscal_year_end(fy, cfg) - fiscal_year_start(fy, cfg)).days + 1
        assert span == 371


def test_roughly_every_five_or_six_years() -> None:
    years = sorted(NRF_53_WEEK_YEARS)
    gaps = [b - a for a, b in zip(years, years[1:], strict=False)]
    assert all(gap in (5, 6) for gap in gaps)
