"""4-4-5 / 4-5-4 / 5-4-4 grouping is correct; every quarter is 13 weeks."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from src.calendar.fiscal import PATTERNS, month_lengths, quarter_of_period
from src.calendar.map import fiscal_frame, to_fiscal, to_gregorian
from src.calendar.weeks import fiscal_year_start, weeks_in_fiscal_year
from src.config import CalendarConfig


@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_month_lengths_follow_pattern(pattern: str) -> None:
    lengths = month_lengths(pattern, is_53_week=False)
    assert len(lengths) == 12
    assert sum(lengths) == 52
    # the per-quarter pattern repeats
    assert tuple(lengths[:3]) == PATTERNS[pattern]
    assert lengths == list(PATTERNS[pattern]) * 4


@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_every_quarter_is_13_weeks(pattern: str) -> None:
    lengths = month_lengths(pattern, is_53_week=False)
    for q in range(4):
        assert sum(lengths[3 * q : 3 * q + 3]) == 13


@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_53_week_year_adds_one_week_to_last_month(pattern: str) -> None:
    normal = month_lengths(pattern, is_53_week=False)
    extended = month_lengths(pattern, is_53_week=True)
    assert sum(extended) == 53
    assert extended[-1] == normal[-1] + 1
    assert extended[:-1] == normal[:-1]


@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_frame_quarters_are_13_weeks_in_a_52_week_year(pattern: str) -> None:
    cfg = CalendarConfig(pattern=pattern)
    # FY2019 is a 52-week year under the NRF anchor.
    frame = fiscal_frame(2019, 2019, cfg)
    assert weeks_in_fiscal_year(2019, cfg) == 52
    counts = frame.groupby("fiscal_quarter").size().to_dict()
    assert counts == {1: 13, 2: 13, 3: 13, 4: 13}


def test_quarter_of_period() -> None:
    assert [quarter_of_period(p) for p in range(1, 13)] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4]


def test_roundtrip_gregorian_fiscal() -> None:
    cfg = CalendarConfig()
    start = fiscal_year_start(2015, cfg)
    for offset in range(0, 366 * 9, 7):  # weekly steps across nine fiscal years
        d = start + timedelta(days=offset)
        assert to_gregorian(to_fiscal(d, cfg), cfg) == d


def test_known_nrf_year_end() -> None:
    cfg = CalendarConfig()
    # FY2023 ran 2023-01-29 .. 2024-02-03 (a 53-week year) under the NRF calendar.
    assert fiscal_year_start(2023, cfg) == date(2023, 1, 29)
    assert to_gregorian(to_fiscal(date(2024, 2, 3), cfg), cfg) == date(2024, 2, 3)
