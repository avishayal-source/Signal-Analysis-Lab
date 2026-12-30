"""Waveform generator: the source block of the three-block chain."""

from __future__ import annotations

import numpy as np

from signal_lab.constants import (
    DURATION_S,
    FS_HZ,
    N_SAMPLES,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
    WAVEFORM_PULSE,
    WAVEFORM_SAWTOOTH,
    WAVEFORM_SINE,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
)
from signal_lab.parameters import GeneratorParameters
from signal_lab.signal_record import SignalRecord


def sample_times(fs: float = FS_HZ, n_samples: int = N_SAMPLES) -> np.ndarray:
    """Return t[n] = n / fs for n = 0 .. N-1."""
    return np.arange(n_samples, dtype=float) / fs


def _cycles(frequency: float, phase: float, times: np.ndarray) -> np.ndarray:
    """Return cycle position, including phase in radians."""
    return frequency * times + phase / (2.0 * np.pi)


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


def generate_square(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a square wave that follows the sign of the matching sine."""
    times = sample_times(fs=fs, n_samples=n_samples)
    sine = np.sin(2.0 * np.pi * frequency * times + phase)
    samples = amplitude * np.where(sine >= 0.0, 1.0, -1.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_triangle(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a triangle wave that starts at 0 and rises when phase is 0."""
    times = sample_times(fs=fs, n_samples=n_samples)
    fraction = np.mod(_cycles(frequency, phase, times), 1.0)
    wave = np.empty_like(fraction)
    rising = fraction < 0.25
    falling = (fraction >= 0.25) & (fraction < 0.75)
    wave[rising] = 4.0 * fraction[rising]
    wave[falling] = 2.0 - 4.0 * fraction[falling]
    wave[~(rising | falling)] = 4.0 * fraction[~(rising | falling)] - 4.0
    return SignalRecord(samples=amplitude * wave, fs=fs, t=times)


def generate_sawtooth(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a rising sawtooth that starts at -A when phase is 0."""
    times = sample_times(fs=fs, n_samples=n_samples)
    fraction = np.mod(_cycles(frequency, phase, times), 1.0)
    samples = amplitude * (2.0 * fraction - 1.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_noise(
    amplitude: float,
    seed: int,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce Gaussian noise with standard deviation equal to amplitude."""
    times = sample_times(fs=fs, n_samples=n_samples)
    rng = np.random.default_rng(int(seed))
    samples = amplitude * rng.standard_normal(n_samples)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_chirp(
    amplitude: float,
    start_frequency: float,
    end_frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a linear chirp whose frequency moves from f0 to f1 over the record."""
    times = sample_times(fs=fs, n_samples=n_samples)
    duration = (n_samples - 1) / fs if n_samples > 1 else 1.0 / fs
    rate = (end_frequency - start_frequency) / duration
    phase_rad = 2.0 * np.pi * (start_frequency * times + 0.5 * rate * times * times) + phase
    samples = amplitude * np.sin(phase_rad)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_pulse_train(
    amplitude: float,
    frequency: float,
    phase: float,
    duty: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a unipolar pulse train. A pulse starts high at phase 0."""
    times = sample_times(fs=fs, n_samples=n_samples)
    fraction = np.mod(_cycles(frequency, phase, times), 1.0)
    samples = amplitude * np.where(fraction < duty, 1.0, 0.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_exponential_decay(
    amplitude: float,
    decay: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce x[n] = A * exp(-decay * t[n])."""
    times = sample_times(fs=fs, n_samples=n_samples)
    samples = amplitude * np.exp(-decay * times)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_gaussian_pulse(
    amplitude: float,
    center: float,
    width: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce a Gaussian pulse centered at `center` with standard deviation `width`."""
    times = sample_times(fs=fs, n_samples=n_samples)
    samples = amplitude * np.exp(-0.5 * ((times - center) / width) ** 2)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_damped_sinusoid(
    amplitude: float,
    frequency: float,
    phase: float,
    decay: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
) -> SignalRecord:
    """Produce x[n] = A * exp(-decay * t[n]) * sin(2 * pi * f * t[n] + phi)."""
    times = sample_times(fs=fs, n_samples=n_samples)
    envelope = np.exp(-decay * times)
    carrier = np.sin(2.0 * np.pi * frequency * times + phase)
    samples = amplitude * envelope * carrier
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_from_parameters(params: GeneratorParameters) -> SignalRecord:
    params.clamp_all()
    if params.waveform == WAVEFORM_SQUARE:
        return generate_square(params.amplitude, params.frequency, params.phase)
    if params.waveform == WAVEFORM_TRIANGLE:
        return generate_triangle(params.amplitude, params.frequency, params.phase)
    if params.waveform == WAVEFORM_SAWTOOTH:
        return generate_sawtooth(params.amplitude, params.frequency, params.phase)
    if params.waveform == WAVEFORM_NOISE:
        return generate_noise(params.amplitude, params.seed)
    if params.waveform == WAVEFORM_CHIRP:
        return generate_chirp(
            params.amplitude, params.frequency, params.end_frequency, params.phase
        )
    if params.waveform == WAVEFORM_PULSE:
        return generate_pulse_train(
            params.amplitude, params.frequency, params.phase, params.duty
        )
    if params.waveform == WAVEFORM_DECAY:
        return generate_exponential_decay(params.amplitude, params.decay)
    if params.waveform == WAVEFORM_GAUSSIAN:
        return generate_gaussian_pulse(params.amplitude, params.center, params.width)
    if params.waveform == WAVEFORM_DAMPED:
        return generate_damped_sinusoid(
            params.amplitude, params.frequency, params.phase, params.decay
        )
    return generate_sine(params.amplitude, params.frequency, params.phase)


# Duration is part of the sampling contract even though N is derived from it.
assert N_SAMPLES == int(round(FS_HZ * DURATION_S))
_ = WAVEFORM_SINE
