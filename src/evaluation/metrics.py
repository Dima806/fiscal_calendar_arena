"""Forecast-accuracy metrics measured against the planted truth.

MASE / RMSSE scale the error by an in-sample seasonal-naive step, so they are
comparable across series and grains. ``yoy_error`` scores how far a reported
year-over-year is from the true (flat) year-over-year.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ArrayLike = np.ndarray | pd.Series | list


def _pair(y_true: ArrayLike, y_pred: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Align (on index, if both Series) and drop non-finite pairs."""
    if isinstance(y_true, pd.Series) and isinstance(y_pred, pd.Series):
        joined = pd.concat([y_true.rename("t"), y_pred.rename("p")], axis=1).dropna()
        return joined["t"].to_numpy(dtype=float), joined["p"].to_numpy(dtype=float)
    a = np.asarray(y_true, dtype=float)
    b = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(a) & np.isfinite(b)
    return a[mask], b[mask]


def mae(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    a, b = _pair(y_true, y_pred)
    return float(np.mean(np.abs(a - b)))


def rmse(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    a, b = _pair(y_true, y_pred)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def _seasonal_scale(y_train: ArrayLike, m: int) -> float:
    train = np.asarray(y_train, dtype=float)
    train = train[np.isfinite(train)]
    if len(train) <= m:
        return float("nan")
    return float(np.mean(np.abs(train[m:] - train[:-m])))


def mase(y_true: ArrayLike, y_pred: ArrayLike, y_train: ArrayLike, m: int = 1) -> float:
    """Mean Absolute Scaled Error (scale = in-sample seasonal-naive MAE at lag ``m``)."""
    scale = _seasonal_scale(y_train, m)
    return mae(y_true, y_pred) / scale


def rmsse(y_true: ArrayLike, y_pred: ArrayLike, y_train: ArrayLike, m: int = 1) -> float:
    """Root Mean Squared Scaled Error."""
    train = np.asarray(y_train, dtype=float)
    train = train[np.isfinite(train)]
    denom = np.sqrt(np.mean((train[m:] - train[:-m]) ** 2))
    return rmse(y_true, y_pred) / float(denom)


def yoy_error(yoy_pred: ArrayLike, yoy_true: ArrayLike) -> float:
    """Mean absolute difference between a reported and the true year-over-year."""
    return mae(yoy_true, yoy_pred)
