"""Map fixed and moving holidays into fiscal weeks (keyless ``holidays`` library).

A holiday falls in a *different fiscal week* across years (a fixed holiday
drifts ~1 week and jumps a week around a 53-week year; a moving feast like
Easter wanders over a month). Keyed to calendar dates, its demand spike smears
across the wrong fiscal periods; mapped into fiscal weeks, it lands where it
actually falls.
"""

from __future__ import annotations

from collections.abc import Iterable

import holidays as holidays_lib
import pandas as pd

from src.calendar.map import to_fiscal
from src.config import CalendarConfig, get_settings


def holiday_dates(country: str, years: Iterable[int]) -> dict:
    """{date: name} for a country over the given years (no keys, no network)."""
    return dict(holidays_lib.country_holidays(country, years=list(years)))


def holiday_fiscal_weeks(
    country: str,
    years: Iterable[int],
    config: CalendarConfig | None = None,
) -> pd.DataFrame:
    """Each holiday mapped to its fiscal (year, quarter, period, week)."""
    cfg = config if config is not None else get_settings().calendar
    rows: list[dict[str, object]] = []
    for day, name in sorted(holiday_dates(country, years).items()):
        fd = to_fiscal(day, cfg)
        rows.append(
            {
                "date": pd.Timestamp(day),
                "name": name,
                "gregorian_year": day.year,
                "fiscal_year": fd.fiscal_year,
                "fiscal_quarter": fd.fiscal_quarter,
                "fiscal_period": fd.fiscal_period,
                "fiscal_week": fd.fiscal_week,
            }
        )
    return pd.DataFrame(rows)


def add_holiday_flag(
    frame: pd.DataFrame,
    country: str | None = None,
    config: CalendarConfig | None = None,
    names: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Add an ``is_holiday_week`` flag (and ``holiday_name``) to a weekly frame."""
    settings = get_settings()
    cfg = config if config is not None else settings.calendar
    ctry = country if country is not None else settings.generation.holiday_country

    years = range(int(frame["fiscal_year"].min()), int(frame["fiscal_year"].max()) + 2)
    holidays_df = holiday_fiscal_weeks(ctry, years, cfg)
    if names is not None:
        wanted = set(names)
        holidays_df = holidays_df[holidays_df["name"].isin(wanted)]

    key = set(zip(holidays_df["fiscal_year"], holidays_df["fiscal_week"], strict=False))
    label = dict(
        zip(
            zip(holidays_df["fiscal_year"], holidays_df["fiscal_week"], strict=False),
            holidays_df["name"],
            strict=False,
        )
    )

    out = frame.copy()
    pairs = list(zip(out["fiscal_year"], out["fiscal_week"], strict=False))
    out["is_holiday_week"] = [p in key for p in pairs]
    out["holiday_name"] = [label.get(p, "") for p in pairs]
    return out
