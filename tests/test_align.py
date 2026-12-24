"""Fiscal-week YoY is flat on flat demand across a 53-week boundary; the naive one breaks."""

from __future__ import annotations

from src.calendar.align import fiscal_week_yoy, period_total_yoy
from src.synthetic.generate import generate


def test_fiscal_week_yoy_is_flat_on_flat_truth() -> None:
    flat = generate("flat")
    yoy = fiscal_week_yoy(flat, "true_demand")
    # Same fiscal week vs same fiscal week: identical every year, including across FY2023.
    assert yoy["yoy"].abs().max() < 1e-9


def test_naive_period_yoy_spikes_at_the_53rd_week() -> None:
    flat = generate("flat")
    naive = period_total_yoy(flat, "true_demand", grain="fiscal_quarter")
    worst = naive.loc[naive["yoy"].abs().idxmax()]
    # The 53-week year's 14-week Q4 posts a phantom +1/13 (~7.7%) boom on demand
    # that never changed; the following year's Q4 posts the matching ~-7% bust.
    assert worst["fiscal_quarter"] == 4
    assert int(worst["fiscal_year"]) in {2017, 2023}  # the 53-week years in range
    assert worst["yoy"] > 0.05  # a boom
    after = naive[
        (naive["fiscal_year"] == int(worst["fiscal_year"]) + 1) & (naive["fiscal_quarter"] == 4)
    ]
    assert after["yoy"].iloc[0] < -0.05  # the bust


def test_fiscal_alignment_removes_the_phantom_swing() -> None:
    flat = generate("flat")
    fiscal = fiscal_week_yoy(flat, "true_demand")["yoy"].abs().max()
    naive = period_total_yoy(flat, "true_demand", grain="fiscal_quarter")["yoy"].abs().max()
    assert fiscal < 1e-9 < naive
