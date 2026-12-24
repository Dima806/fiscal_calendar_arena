"""Configuration schema and loader (pydantic over ``config/settings.yaml``).

All tunable knobs of the arena live here: the fiscal-calendar structure, the
year-end anchor, the week-start day, and the planted-truth generation settings.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

# Monday=0 .. Sunday=6, matching datetime.date.weekday().
WEEKDAYS: dict[str, int] = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}

Pattern = Literal["4-4-5", "4-5-4", "5-4-4"]


class CalendarConfig(BaseModel):
    """A 52/53-week fiscal calendar definition.

    The retail (NRF) default: a 4-5-4 structure whose fiscal year ends on the
    Saturday nearest 31 January, with weeks running Sunday -> Saturday.
    """

    pattern: Pattern = "4-5-4"
    anchor_month: int = 1
    anchor_day: int = 31
    week_start: str = "Sunday"

    @property
    def week_start_idx(self) -> int:
        return WEEKDAYS[self.week_start]

    @property
    def year_end_weekday(self) -> int:
        """Weeks run start..start+6, so the fiscal year ends the day before week-start."""
        return (self.week_start_idx - 1) % 7


class GenerationConfig(BaseModel):
    """Planted-truth synthetic-demand settings (everything is seeded)."""

    start_fiscal_year: int = 2015
    end_fiscal_year: int = 2024  # spans the 53-week FY2023 under the NRF default
    base_demand: float = 1000.0
    trend_per_year: float = 0.0
    seasonal_amplitude: float = 0.30
    holiday_lift: float = 0.60
    noise_sd: float = 0.02
    holiday_country: str = "US"
    seed: int = 806


class Settings(BaseModel):
    calendar: CalendarConfig = Field(default_factory=CalendarConfig)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)


DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"


def load_settings(path: Path | str | None = None) -> Settings:
    """Load settings from a YAML file, falling back to code defaults."""
    p = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return Settings.model_validate(data)
    return Settings()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
