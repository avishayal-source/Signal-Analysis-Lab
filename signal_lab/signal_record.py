"""Shared length-N signal record passed along the three-block chain."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SignalRecord:
    """Discrete-time sequence with the sampling metadata needed to plot it."""

    samples: np.ndarray
    fs: float
    t: np.ndarray

    def __post_init__(self) -> None:
        samples = np.asarray(self.samples, dtype=float)
        times = np.asarray(self.t, dtype=float)
        object.__setattr__(self, "samples", samples)
        object.__setattr__(self, "t", times)
        if samples.ndim != 1 or times.ndim != 1:
            raise ValueError("samples and t must be one-dimensional")
        if samples.shape != times.shape:
            raise ValueError("samples and t must have the same length")
        if self.fs <= 0:
            raise ValueError("fs must be positive")

    @property
    def n_samples(self) -> int:
        return int(self.samples.shape[0])

    @property
    def ts(self) -> float:
        return 1.0 / self.fs
