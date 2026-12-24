"""A moving holiday lands in the correct fiscal week each year (and it moves)."""

from __future__ import annotations

from src.calendar.map import fiscal_week_start, to_fiscal
from src.config import CalendarConfig
from src.features.holidays import add_holiday_flag, holiday_fiscal_weeks
from src.synthetic.generate import generate

YEARS = range(2015, 2025)


def _brute_force_week(day, fy: int, cfg: CalendarConfig) -> int:
    return (day - fiscal_week_start(fy, 1, cfg)).days // 7 + 1


def test_moving_holiday_lands_in_the_correct_fiscal_week() -> None:
    cfg = CalendarConfig()
    good_friday = holiday_fiscal_weeks("GB", YEARS, cfg)
    good_friday = good_friday[good_friday["name"].str.contains("Good Friday", case=False)]
    assert len(good_friday) >= 8
    for row in good_friday.itertuples():
        fd = to_fiscal(row.date.date(), cfg)
        # engine agrees with itself and with an independent week count
        assert row.fiscal_week == fd.fiscal_week
        assert row.fiscal_week == _brute_force_week(row.date.date(), fd.fiscal_year, cfg)


def test_moving_holiday_actually_moves_but_stays_in_quarter() -> None:
    cfg = CalendarConfig()
    good_friday = holiday_fiscal_weeks("GB", YEARS, cfg)
    good_friday = good_friday[good_friday["name"].str.contains("Good Friday", case=False)]
    weeks = set(good_friday["fiscal_week"])
    # Easter wanders over a month -> several distinct fiscal weeks ...
    assert len(weeks) >= 3
    assert max(weeks) - min(weeks) >= 3
    # ... yet always in the same fiscal quarter (early in the retail year).
    assert set(good_friday["fiscal_quarter"]) == {1}


def test_fixed_holiday_drifts_across_fiscal_weeks() -> None:
    cfg = CalendarConfig()
    independence = holiday_fiscal_weeks("US", YEARS, cfg)
    independence = independence[independence["name"].str.contains("Independence Day", case=False)]
    # Even a fixed-date holiday sits in different fiscal weeks across years (drift + the 53rd week).
    assert len(set(independence["fiscal_week"])) >= 2


def test_add_holiday_flag_marks_the_right_week() -> None:
    frame = generate("holiday")
    flagged = add_holiday_flag(frame, country="US", config=CalendarConfig())
    assert flagged["is_holiday_week"].any()
    # Every flagged week carries a non-empty holiday name.
    assert (flagged.loc[flagged["is_holiday_week"], "holiday_name"].str.len() > 0).all()
