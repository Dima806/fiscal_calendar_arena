"""Planted-truth generator: known weekly demand on a fiscal calendar.

Every claim in the arena is measured against ``true_demand`` (the noise-free
structural component), never asserted. ``demand`` is what a business would
actually record (truth + multiplicative noise). All series are seeded and span
a 53-week fiscal year by default so the year-over-year break is observable.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.calendar.map import fiscal_frame
from src.config import Settings, get_settings
from src.features.calendar_features import WEEKS_PER_YEAR, add_time_index
from src.features.holidays import add_holiday_flag

KINDS = ("flat", "seasonal", "trend", "holiday")
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


@dataclass(frozen=True)
class SeriesSpec:
    amplitude: float
    trend_per_year: float
    holiday: bool


def _spec(kind: str, trend_default: float) -> SeriesSpec:
    if kind == "flat":
        return SeriesSpec(0.0, 0.0, False)
    if kind == "seasonal":
        return SeriesSpec(0.30, 0.0, False)
    if kind == "trend":
        return SeriesSpec(0.0, trend_default or 0.08, False)
    if kind == "holiday":
        return SeriesSpec(0.10, 0.0, True)
    raise ValueError(f"unknown series kind: {kind!r}")


def _seasonal_multiplier(fiscal_week: np.ndarray, amplitude: float) -> np.ndarray:
    """Smooth fiscal-week seasonal shape (two harmonics), mean ~ 1 over a year."""
    phase = 2.0 * np.pi * (fiscal_week - 1) / WEEKS_PER_YEAR
    return 1.0 + amplitude * (np.sin(phase) + 0.5 * np.sin(2 * phase))


def generate(
    kind: str = "flat",
    settings: Settings | None = None,
    seed: int | None = None,
    amplitude: float | None = None,
) -> pd.DataFrame:
    """Generate one multi-year weekly series of the given ``kind``.

    Columns added to the fiscal backbone: ``t``, ``years_elapsed``,
    ``is_holiday_week``, ``true_demand`` (planted truth) and ``demand`` (observed).
    """
    cfg = settings if settings is not None else get_settings()
    gen = cfg.generation
    spec = _spec(kind, gen.trend_per_year)
    amp = spec.amplitude if amplitude is None else amplitude

    frame = fiscal_frame(gen.start_fiscal_year, gen.end_fiscal_year, cfg.calendar)
    frame = add_time_index(frame)
    frame = add_holiday_flag(frame, gen.holiday_country, cfg.calendar)

    level = gen.base_demand * (1.0 + spec.trend_per_year * frame["years_elapsed"].to_numpy())
    seasonal = _seasonal_multiplier(frame["fiscal_week"].to_numpy(), amp)
    holiday_add = np.where(
        frame["is_holiday_week"].to_numpy() & spec.holiday,
        gen.base_demand * gen.holiday_lift,
        0.0,
    )
    true_demand = level * seasonal + holiday_add

    rng = np.random.default_rng(gen.seed if seed is None else seed)
    noise = rng.normal(0.0, gen.noise_sd, size=len(frame))
    frame["true_demand"] = true_demand
    frame["demand"] = true_demand * (1.0 + noise)
    return frame


def generate_all(settings: Settings | None = None) -> dict[str, pd.DataFrame]:
    return {kind: generate(kind, settings=settings) for kind in KINDS}


def main() -> None:
    """Write every planted-truth series to ``data/`` as CSV."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings = get_settings()
    for kind, frame in generate_all(settings).items():
        path = DATA_DIR / f"{kind}.csv"
        frame.to_csv(path)
        print(
            f"wrote {path}  ({len(frame)} weeks, FY{frame['fiscal_year'].min()}-{frame['fiscal_year'].max()})"
        )


if __name__ == "__main__":
    main()
