"""Nearest-sample and nearest-bin cursor readouts for the analyzer plots."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CursorPoint:
    """A cursor snapped to one plotted axis position and its sample value."""

    axis: float
    value: float
    index: int


@dataclass(frozen=True)
class CursorPairReadout:
    """Two cursor points and the difference cursor B minus cursor A."""

    cursor_a: CursorPoint
    cursor_b: CursorPoint
    delta_axis: float
    delta_value: float


def nearest_index(axis: np.ndarray, position: float) -> int:
    """Index of the axis sample closest to `position`."""
    values = np.asarray(axis, dtype=float)
    if values.size == 0:
        raise ValueError("axis must contain at least one sample")
    return int(np.argmin(np.abs(values - position)))


def snap_cursor(axis: np.ndarray, values: np.ndarray, position: float) -> CursorPoint:
    """Read the nearest axis sample and the corresponding plotted value."""
    axis_values = np.asarray(axis, dtype=float)
    plotted = np.asarray(values, dtype=float)
    if axis_values.shape != plotted.shape:
        raise ValueError("axis and values must have the same length")
    index = nearest_index(axis_values, position)
    return CursorPoint(float(axis_values[index]), float(plotted[index]), index)


def pair_readout(
    axis: np.ndarray,
    values: np.ndarray,
    position_a: float,
    position_b: float,
) -> CursorPairReadout:
    """Snap two cursors and report cursor B minus cursor A."""
    cursor_a = snap_cursor(axis, values, position_a)
    cursor_b = snap_cursor(axis, values, position_b)
    return CursorPairReadout(
        cursor_a=cursor_a,
        cursor_b=cursor_b,
        delta_axis=cursor_b.axis - cursor_a.axis,
        delta_value=cursor_b.value - cursor_a.value,
    )
