"""Waveform generator: the source block of the three-block chain."""

from __future__ import annotations

import numpy as np

from signal_lab.constants import (
    CHIRP_SWEEP_S,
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
from signal_lab.timebase import default_sample_times


def sample_times(fs: float = FS_HZ, n_samples: int = N_SAMPLES) -> np.ndarray:
    """Return t[n] = n / fs for n = 0 .. N-1."""
    return default_sample_times(fs=fs, n_samples=n_samples)


def _resolve_times(
    times: np.ndarray | None,
    fs: float,
    n_samples: int,
) -> np.ndarray:
    if times is None:
        return sample_times(fs=fs, n_samples=n_samples)
    values = np.asarray(times, dtype=float)
    if values.ndim != 1:
        raise ValueError("times must be one-dimensional")
    return values


def _sample_indices(times: np.ndarray, fs: float) -> np.ndarray:
    """Map absolute times back to the integer sample grid."""
    return np.rint(np.asarray(times, dtype=float) * fs).astype(np.int64)


def _cycles(frequency: float, phase: float, times: np.ndarray) -> np.ndarray:
    """Return cycle position, including phase in radians."""
    return frequency * times + phase / (2.0 * np.pi)


def _splitmix64(values: np.ndarray) -> np.ndarray:
    """Deterministic 64-bit mix used as a counter-based noise source."""
    z = np.asarray(values, dtype=np.uint64)
    z = z + np.uint64(0x9E3779B97F4A7C15)
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))


def _uniform_from_hash(hashed: np.ndarray) -> np.ndarray:
    """Map a 64-bit hash to (0, 1), excluding the endpoints."""
    unit = (hashed >> np.uint64(11)).astype(np.float64) * (1.0 / 9007199254740992.0)
    return np.clip(unit, 1e-12, 1.0 - 1e-12)


def deterministic_gaussian(seed: int, indices: np.ndarray) -> np.ndarray:
    """Gaussian samples that depend only on seed and absolute sample index.

    Scrolling back to the same time therefore redraws the same noise values.
    Negative indices are supported so the plot can continue left of t = 0.
    """
    index_bits = np.asarray(indices, dtype=np.int64).view(np.uint64)
    seed_mix = np.uint64((int(seed) * 0xD1B54A32D192ED03) & 0xFFFFFFFFFFFFFFFF)
    mixed = index_bits ^ seed_mix
    first = _uniform_from_hash(_splitmix64(mixed))
    second = _uniform_from_hash(_splitmix64(mixed ^ np.uint64(0xA0761D6478BD642F)))
    radius = np.sqrt(-2.0 * np.log(first))
    return radius * np.cos(2.0 * np.pi * second)


def generate_sine(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce x[n] = A * sin(2 * pi * f * t[n] + phi)."""
    times = _resolve_times(times, fs, n_samples)
    samples = amplitude * np.sin(2.0 * np.pi * frequency * times + phase)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_square(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a square wave that follows the sign of the matching sine."""
    times = _resolve_times(times, fs, n_samples)
    sine = np.sin(2.0 * np.pi * frequency * times + phase)
    samples = amplitude * np.where(sine >= 0.0, 1.0, -1.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_triangle(
    amplitude: float,
    frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a triangle wave that starts at 0 and rises when phase is 0."""
    times = _resolve_times(times, fs, n_samples)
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
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a rising sawtooth that starts at -A when phase is 0."""
    times = _resolve_times(times, fs, n_samples)
    fraction = np.mod(_cycles(frequency, phase, times), 1.0)
    samples = amplitude * (2.0 * fraction - 1.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_noise(
    amplitude: float,
    seed: int,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce Gaussian noise as a function of seed and sample index."""
    times = _resolve_times(times, fs, n_samples)
    indices = _sample_indices(times, fs)
    samples = amplitude * deterministic_gaussian(seed, indices)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_chirp(
    amplitude: float,
    start_frequency: float,
    end_frequency: float,
    phase: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a linear chirp that keeps the 1 second sweep rate.

    Instantaneous frequency is f(t) = f0 + (f1 - f0) * t / 1 s, including
    times before 0 and after 1. The sweep therefore continues past the
    launch window instead of restarting.
    """
    times = _resolve_times(times, fs, n_samples)
    rate = (end_frequency - start_frequency) / CHIRP_SWEEP_S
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
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a unipolar pulse train. A pulse starts high at phase 0."""
    times = _resolve_times(times, fs, n_samples)
    fraction = np.mod(_cycles(frequency, phase, times), 1.0)
    samples = amplitude * np.where(fraction < duty, 1.0, 0.0)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_exponential_decay(
    amplitude: float,
    decay: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce x[n] = A * exp(-decay * t[n]) at the requested absolute times."""
    times = _resolve_times(times, fs, n_samples)
    samples = amplitude * np.exp(-decay * times)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_gaussian_pulse(
    amplitude: float,
    center: float,
    width: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce a Gaussian pulse centered at `center` with standard deviation `width`."""
    times = _resolve_times(times, fs, n_samples)
    samples = amplitude * np.exp(-0.5 * ((times - center) / width) ** 2)
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_damped_sinusoid(
    amplitude: float,
    frequency: float,
    phase: float,
    decay: float,
    fs: float = FS_HZ,
    n_samples: int = N_SAMPLES,
    times: np.ndarray | None = None,
) -> SignalRecord:
    """Produce x[n] = A * exp(-decay * t[n]) * sin(2 * pi * f * t[n] + phi)."""
    times = _resolve_times(times, fs, n_samples)
    envelope = np.exp(-decay * times)
    carrier = np.sin(2.0 * np.pi * frequency * times + phase)
    samples = amplitude * envelope * carrier
    return SignalRecord(samples=samples, fs=fs, t=times)


def generate_from_parameters(
    params: GeneratorParameters,
    times: np.ndarray | None = None,
) -> SignalRecord:
    params.clamp_all()
    if params.waveform == WAVEFORM_SQUARE:
        return generate_square(params.amplitude, params.frequency, params.phase, times=times)
    if params.waveform == WAVEFORM_TRIANGLE:
        return generate_triangle(params.amplitude, params.frequency, params.phase, times=times)
    if params.waveform == WAVEFORM_SAWTOOTH:
        return generate_sawtooth(params.amplitude, params.frequency, params.phase, times=times)
    if params.waveform == WAVEFORM_NOISE:
        return generate_noise(params.amplitude, params.seed, times=times)
    if params.waveform == WAVEFORM_CHIRP:
        return generate_chirp(
            params.amplitude,
            params.frequency,
            params.end_frequency,
            params.phase,
            times=times,
        )
    if params.waveform == WAVEFORM_PULSE:
        return generate_pulse_train(
            params.amplitude, params.frequency, params.phase, params.duty, times=times
        )
    if params.waveform == WAVEFORM_DECAY:
        return generate_exponential_decay(params.amplitude, params.decay, times=times)
    if params.waveform == WAVEFORM_GAUSSIAN:
        return generate_gaussian_pulse(
            params.amplitude, params.center, params.width, times=times
        )
    if params.waveform == WAVEFORM_DAMPED:
        return generate_damped_sinusoid(
            params.amplitude, params.frequency, params.phase, params.decay, times=times
        )
    return generate_sine(params.amplitude, params.frequency, params.phase, times=times)


# Duration is part of the sampling contract even though N is derived from it.
assert N_SAMPLES == int(round(FS_HZ * DURATION_S))
_ = WAVEFORM_SINE
