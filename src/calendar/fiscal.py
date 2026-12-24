"""4-4-5 / 4-5-4 / 5-4-4 month grouping inside 13-week quarters.

A quarter is 3 fiscal months whose week-counts follow the pattern and sum to 13.
The pattern repeats each quarter (12 months, 52 weeks). In a 53-week year the
extra week is appended to the final month of the year (so Q4 becomes 14 weeks).
"""

from __future__ import annotations

PATTERNS: dict[str, tuple[int, int, int]] = {
    "4-4-5": (4, 4, 5),
    "4-5-4": (4, 5, 4),
    "5-4-4": (5, 4, 4),
}


def month_lengths(pattern: str, is_53_week: bool) -> list[int]:
    """Week-count of each of the 12 fiscal months (last month +1 in a 53-week year)."""
    quarter = PATTERNS[pattern]
    months = list(quarter) * 4
    if is_53_week:
        months[-1] += 1
    return months


def period_boundaries(pattern: str, is_53_week: bool) -> list[int]:
    """Cumulative last-week number of each fiscal month, e.g. 4-5-4 -> [4,9,13,...]."""
    cumulative = 0
    bounds: list[int] = []
    for length in month_lengths(pattern, is_53_week):
        cumulative += length
        bounds.append(cumulative)
    return bounds


def quarter_of_period(period: int) -> int:
    """Fiscal month 1..12 -> quarter 1..4."""
    return (period - 1) // 3 + 1
