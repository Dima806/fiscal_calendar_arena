"""Shared plotting + artifact helpers.

Every notebook figure is saved as a readable PNG under ``outputs/figures`` and
every table/number as JSON under ``outputs/tables``, so the article and the app
can consume them without re-running anything.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "outputs" / "figures"
TABLE_DIR = ROOT / "outputs" / "tables"
FIG_DIR.mkdir(parents=True, exist_ok=True)
TABLE_DIR.mkdir(parents=True, exist_ok=True)

# Palette (color-blind-safe, consistent across the project).
TRUTH = "#4C4C4C"
CALENDAR = "#D55E00"  # the "wrong" calendar-month view
FISCAL = "#0072B2"  # the fiscal-aware view
ACCENT = "#009E73"
WARN = "#CC3311"

_READABLE: dict[str, Any] = {
    "figure.dpi": 120,
    "savefig.dpi": 130,
    "figure.autolayout": True,
    "font.size": 12,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 12.5,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 11,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "lines.linewidth": 2.0,
}


def apply_style() -> None:
    # RcParams is dict-like and validates values at runtime; cast for the type checker.
    cast("dict[str, Any]", mpl.rcParams).update(_READABLE)


def save_fig(fig: plt.Figure, name: str) -> Path:
    """Save ``fig`` as a readable PNG and return its path."""
    path = FIG_DIR / f"{name}.png"
    fig.savefig(path, dpi=130, bbox_inches="tight", facecolor="white")
    return path


def save_json(obj: Any, name: str) -> Path:
    """Save a JSON artifact (tables, numbers, captions) and return its path."""
    path = TABLE_DIR / f"{name}.json"
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
    return path


apply_style()
