"""Sine generator: the source block of the three-block chain."""

from __future__ import annotations

import numpy as np

from signal_lab.constants import DURATION_S, FS_HZ, N_SAMPLES
from signal_lab.parameters import GeneratorParameters
from signal_lab.signal_record import SignalRecord


def sample_times(fs: float = FS_HZ, n_samples: int = N_SAMPLES) -> np.ndarray:
    """Return t[n] = n / fs for n = 0 .. N-1."""
    return np.arange(n_samples, dtype=float) / fs


def generate_sine(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce x[n] = A * sin(2 * pi * f * t[n] + phi)."""
    times = sample_times(fs=fs, n_samples=n_samples)
    samples = amplitude * np.sin(2.0 * np.pi * frequency * times + phase)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_from_parameters(params: GeneratorParameters) -> SignalRecord:
    params.clamp_all()
    return generate_sine(params.amplitude, params.frequency, params.phase)


# Duration is part of the sampling contract even though N is derived from it.
assert N_SAMPLES == int(round(FS_HZ * DURATION_S))
