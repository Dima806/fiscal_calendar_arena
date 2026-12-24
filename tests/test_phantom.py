"""Flat demand yields calendar-month seasonality; period-length handling removes it."""

from __future__ import annotations

from src.evaluation.decompose import phantom_table, seasonality_strength
from src.synthetic.generate import generate


def test_flat_demand_has_zero_true_variation() -> None:
    flat = generate("flat")
    # The planted truth is dead flat at the weekly grain.
    assert seasonality_strength(flat["true_demand"]) < 1e-9


def test_fiscal_month_totals_invent_seasonality() -> None:
    flat = generate("flat")
    table = phantom_table(flat, "true_demand")
    # Totals swing (phantom); the per-week average does not (truth).
    assert seasonality_strength(table["total"]) > 0.05
    assert seasonality_strength(table["per_week"]) < 1e-9


def test_five_week_month_is_exactly_25pct_higher() -> None:
    flat = generate("flat")
    table = phantom_table(flat, "true_demand")
    four = table.loc[table["weeks_in_period"] == 4, "total"].round(6).unique()
    five = table.loc[table["weeks_in_period"] == 5, "total"].round(6).unique()
    assert len(four) == 1 and len(five) == 1
    # Five weeks of identical demand is 25% more than four weeks — arithmetic, not behavior.
    assert abs(five[0] / four[0] - 1.25) < 1e-9
