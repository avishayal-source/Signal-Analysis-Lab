"""Sample-grid helpers for the fixed 1000 Hz teaching clock."""

from __future__ import annotations

import numpy as np

from signal_lab.constants import DURATION_S, FS_HZ, MAX_VIEW_SAMPLES, N_SAMPLES


def default_sample_times(fs: float = FS_HZ, n_samples: int = N_SAMPLES) -> np.ndarray:
    """Return the launch record: t[n] = n / fs for n = 0 .. N-1."""
    return np.arange(n_samples, dtype=float) / fs


def sample_indices_covering(
    t_start: float,
    t_end: float,
    fs: float = FS_HZ,
    max_samples: int = MAX_VIEW_SAMPLES,
) -> np.ndarray:
    """Integer sample indices whose times n/fs cover [t_start, t_end).

    The default view 0 to 1 s therefore uses indices 0 .. 999, matching the
    original 1000-sample record. A very wide zoom is capped at max_samples,
    keeping the left edge of the requested window.
    """
    if t_end < t_start:
        t_start, t_end = t_end, t_start
    if t_end <= t_start:
        t_end = t_start + 1.0 / fs

    start_index = int(np.floor(t_start * fs + 1e-12))
    stop_index = int(np.ceil(t_end * fs - 1e-12))
    if stop_index <= start_index:
        stop_index = start_index + 1
    if stop_index - start_index > max_samples:
        stop_index = start_index + max_samples
    return np.arange(start_index, stop_index, dtype=np.int64)


def times_from_indices(indices: np.ndarray, fs: float = FS_HZ) -> np.ndarray:
    """Convert integer sample indices to times in seconds."""
    return np.asarray(indices, dtype=float) / fs


def times_covering(
    t_start: float,
    t_end: float,
    fs: float = FS_HZ,
    max_samples: int = MAX_VIEW_SAMPLES,
) -> np.ndarray:
    """Sample times on the 1000 Hz grid that cover the requested interval."""
    return times_from_indices(
        sample_indices_covering(t_start, t_end, fs=fs, max_samples=max_samples),
        fs=fs,
    )


def default_view_range() -> tuple[float, float]:
    """Launch and Reset time window."""
    return 0.0, DURATION_S
