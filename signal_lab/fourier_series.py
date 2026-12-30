"""Fourier series view for a periodic source: harmonic amplitudes from samples."""

from __future__ import annotations

import numpy as np

from signal_lab.signal_record import SignalRecord

MAX_HARMONIC = 10


def harmonic_amplitudes(
    record: SignalRecord,
    fundamental_hz: float,
    max_harmonic: int = MAX_HARMONIC,
) -> tuple[np.ndarray, np.ndarray]:
    """Return harmonic frequencies in Hz and amplitudes.

    Harmonic 0 is the absolute DC mean. Harmonic k >= 1 uses the magnitude of
    the cosine and sine coefficients at k times the fundamental, estimated from
    the analyzed samples. Harmonics above Nyquist are omitted.
    """
    if fundamental_hz <= 0:
        raise ValueError("fundamental frequency must be positive")

    samples = np.asarray(record.samples, dtype=float)
    times = np.asarray(record.t, dtype=float)
    n_samples = int(samples.shape[0])
    nyquist = record.fs / 2.0

    frequencies = [0.0]
    amplitudes = [float(abs(np.mean(samples)))]

    for harmonic in range(1, max_harmonic + 1):
        frequency = harmonic * fundamental_hz
        if frequency > nyquist + 1e-12:
            break
        angle = 2.0 * np.pi * frequency * times
        cosine_coeff = (2.0 / n_samples) * float(np.dot(samples, np.cos(angle)))
        sine_coeff = (2.0 / n_samples) * float(np.dot(samples, np.sin(angle)))
        frequencies.append(frequency)
        amplitudes.append(float(np.hypot(cosine_coeff, sine_coeff)))

    return np.asarray(frequencies, dtype=float), np.asarray(amplitudes, dtype=float)
