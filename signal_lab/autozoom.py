"""Axis ranges that keep the occupied part of a teaching plot in view."""

from __future__ import annotations

import math

import numpy as np

from signal_lab.constants import (
    DURATION_S,
    FILTER_BYPASS,
    NYQUIST_HZ,
    RESPONSE_BANDPASS,
    RESPONSE_BANDSTOP,
    RESPONSE_HIGHPASS,
    RESPONSE_LOWPASS,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.parameters import CompositeParameters, GeneratorParameters

TIME_CYCLES_MIN = 2.0
TIME_CYCLES_MAX = 12.0
TIME_CYCLES_TARGET = 6.0
TIME_MIN_SPAN_S = 0.04
LOCALIZED_FLOOR = 0.02
SPECTRUM_RELATIVE_FLOOR = 0.02
SPECTRUM_ENERGY_FRACTION = 0.995
HARMONIC_RELATIVE_FLOOR = 0.05
BROADBAND_FRACTION = 0.70
RANGE_CHANGE_FRACTION = 0.25


def clamp_range(
    start: float,
    end: float,
    lower: float,
    upper: float,
    minimum_span: float,
) -> tuple[float, float]:
    """Return a finite interval inside [lower, upper] with at least minimum_span."""
    if not math.isfinite(start) or not math.isfinite(end):
        return lower, upper
    if end < start:
        start, end = end, start
    span = max(end - start, minimum_span)
    if span >= upper - lower:
        return lower, upper
    if start < lower:
        start = lower
        end = start + span
    if end > upper:
        end = upper
        start = end - span
    if start < lower:
        start = lower
    return float(start), float(end)


def ranges_changed_substantially(
    previous: tuple[float, float] | None,
    current: tuple[float, float],
    fraction: float = RANGE_CHANGE_FRACTION,
) -> bool:
    """True when the occupied interval moved or resized enough to need a new zoom."""
    if previous is None:
        return True
    prev_start, prev_end = previous
    start, end = current
    prev_span = max(prev_end - prev_start, 1e-12)
    span = max(end - start, 1e-12)
    if abs(span - prev_span) / prev_span >= fraction:
        return True
    if abs(start - prev_start) / prev_span >= fraction:
        return True
    if abs(end - prev_end) / prev_span >= fraction:
        return True
    overlap = min(prev_end, end) - max(prev_start, start)
    return overlap < 0.5 * min(prev_span, span)


def spectrum_view_range(
    frequencies: np.ndarray,
    magnitude: np.ndarray,
    nyquist_hz: float = NYQUIST_HZ,
) -> tuple[float, float]:
    """Frequency window around the bins that carry the spectrum energy."""
    freqs = np.asarray(frequencies, dtype=float)
    mag = np.asarray(magnitude, dtype=float)
    nyquist = float(nyquist_hz)
    full = (0.0, nyquist)
    if freqs.size == 0 or mag.size == 0 or freqs.size != mag.size:
        return full
    peak = float(np.max(mag))
    if peak <= 0.0:
        return full

    floor = max(SPECTRUM_RELATIVE_FLOOR * peak, 1e-12)
    occupied = mag >= floor
    energy = mag * mag
    total = float(np.sum(energy))
    if total > 0.0:
        order = np.argsort(energy)[::-1]
        cumulative = np.cumsum(energy[order])
        keep = order[cumulative <= SPECTRUM_ENERGY_FRACTION * total]
        if keep.size == 0:
            keep = order[:1]
        elif cumulative[keep.size - 1] < SPECTRUM_ENERGY_FRACTION * total and keep.size < order.size:
            keep = order[: keep.size + 1]
        occupied = occupied.copy()
        occupied[keep] = True

    indices = np.flatnonzero(occupied)
    if indices.size == 0:
        return full
    left = float(freqs[int(indices[0])])
    right = float(freqs[int(indices[-1])])
    span = max(right - left, nyquist / max(freqs.size - 1, 1) * 4.0, 8.0)
    margin = max(0.12 * span, 2.0)
    start, end = clamp_range(left - margin, right + margin, 0.0, nyquist, 8.0)
    if (end - start) >= BROADBAND_FRACTION * nyquist:
        return full
    return start, end


def fourier_view_range(
    frequencies: np.ndarray,
    amplitudes: np.ndarray,
) -> tuple[float, float]:
    """Window that shows DC through the last occupied harmonic."""
    freqs = np.asarray(frequencies, dtype=float)
    amps = np.asarray(amplitudes, dtype=float)
    if freqs.size == 0 or amps.size == 0:
        return 0.0, 10.0
    peak = float(np.max(amps))
    right_limit = float(freqs[-1])
    if peak <= 0.0:
        return 0.0, max(right_limit * 1.1, 1.0)
    occupied = np.flatnonzero(amps >= HARMONIC_RELATIVE_FLOOR * peak)
    last = float(freqs[int(occupied[-1])]) if occupied.size else right_limit
    end = max(last * 1.15, last + 1.0, 1.0)
    return 0.0, end


def response_view_range(
    frequencies: np.ndarray,
    magnitude: np.ndarray,
    params: FilterParameters,
    nyquist_hz: float = NYQUIST_HZ,
) -> tuple[float, float]:
    """Frequency window around a filter's transition and nearby pass/stop bands."""
    nyquist = float(nyquist_hz)
    full = (0.0, nyquist)
    if params.filter_type == FILTER_BYPASS:
        return full

    freqs = np.asarray(frequencies, dtype=float)
    mag = np.asarray(magnitude, dtype=float)
    if freqs.size < 3 or mag.size != freqs.size:
        return _response_range_from_controls(params, nyquist)

    peak = float(np.max(mag))
    if peak <= 0.0:
        return full
    normalized = mag / peak
    slope = np.abs(np.gradient(normalized, freqs))
    slope_floor = max(0.15 * float(np.max(slope)), 1e-4)
    transition = slope >= slope_floor
    skirts = (normalized >= 0.05) & (normalized <= 0.95)
    interesting = transition | skirts
    indices = np.flatnonzero(interesting)
    if indices.size == 0:
        return _response_range_from_controls(params, nyquist)

    left = float(freqs[int(indices[0])])
    right = float(freqs[int(indices[-1])])
    # Keep a stretch of the neighbouring passband or stopband visible.
    left = min(left, _control_left_edge(params))
    right = max(right, _control_right_edge(params))
    span = max(right - left, 8.0)
    margin = max(0.20 * span, 4.0)
    start, end = clamp_range(left - margin, right + margin, 0.0, nyquist, 12.0)
    if (end - start) >= BROADBAND_FRACTION * nyquist:
        return full
    return start, end


def _control_left_edge(params: FilterParameters) -> float:
    if params.response in (RESPONSE_BANDPASS, RESPONSE_BANDSTOP):
        return float(params.band_low_hz)
    if params.response == RESPONSE_HIGHPASS:
        return 0.0
    return 0.0


def _control_right_edge(params: FilterParameters) -> float:
    if params.response in (RESPONSE_BANDPASS, RESPONSE_BANDSTOP):
        return float(params.band_high_hz)
    if params.uses_cutoff():
        return float(params.cutoff_hz)
    return 0.0


def _response_range_from_controls(
    params: FilterParameters,
    nyquist: float,
) -> tuple[float, float]:
    if params.filter_type == FILTER_BYPASS:
        return 0.0, nyquist
    if params.response in (RESPONSE_BANDPASS, RESPONSE_BANDSTOP):
        left = float(params.band_low_hz)
        right = float(params.band_high_hz)
        margin = max(0.5 * (right - left), 8.0)
        return clamp_range(left - margin, right + margin, 0.0, nyquist, 12.0)
    cutoff = float(params.cutoff_hz) if params.uses_cutoff() else 40.0
    if params.response == RESPONSE_HIGHPASS:
        return clamp_range(0.0, max(3.0 * cutoff, cutoff + 20.0), 0.0, nyquist, 12.0)
    return clamp_range(0.0, max(2.5 * cutoff, cutoff + 20.0), 0.0, nyquist, 12.0)


def periodic_time_span(frequency_hz: float) -> float:
    """Seconds that show about several cycles of a periodic wave."""
    frequency = max(float(frequency_hz), 1e-6)
    cycles = frequency * DURATION_S
    if TIME_CYCLES_MIN <= cycles <= TIME_CYCLES_MAX:
        return DURATION_S
    return max(TIME_CYCLES_TARGET / frequency, TIME_MIN_SPAN_S)


def localized_time_range(source: GeneratorParameters) -> tuple[float, float] | None:
    """Time interval that covers a pulse, decay, or damped oscillation."""
    if source.waveform == WAVEFORM_GAUSSIAN:
        half = 4.0 * float(source.width)
        margin = max(0.5 * float(source.width), 0.01)
        return float(source.center) - half - margin, float(source.center) + half + margin
    if source.waveform == WAVEFORM_DECAY:
        decay = max(float(source.decay), 1e-6)
        end = -math.log(LOCALIZED_FLOOR) / decay
        return -0.02, max(end, 0.05) + 0.02
    if source.waveform == WAVEFORM_DAMPED:
        decay = max(float(source.decay), 1e-6)
        end = -math.log(LOCALIZED_FLOOR) / decay
        period = 1.0 / max(float(source.frequency), 1e-6)
        return -0.02, max(end, 3.0 * period) + 0.02
    return None


def initial_time_range(composite: CompositeParameters) -> tuple[float, float]:
    """Launch, Reset, and Load time window for the current sources."""
    enabled = [source for _index, source in composite.enabled_sources()]
    if not enabled:
        return 0.0, DURATION_S

    localized = [localized_time_range(source) for source in enabled]
    if all(item is not None for item in localized):
        start = min(item[0] for item in localized if item is not None)
        end = max(item[1] for item in localized if item is not None)
        if end <= start:
            return 0.0, DURATION_S
        return float(start), float(end)

    periodic = [source for source in enabled if source.is_periodic]
    broadband = [
        source
        for source in enabled
        if source.waveform in (WAVEFORM_NOISE, WAVEFORM_CHIRP)
    ]
    if periodic and not broadband and not any(item is not None for item in localized):
        span = max(periodic_time_span(source.frequency) for source in periodic)
        if abs(span - DURATION_S) < 1e-12:
            return 0.0, DURATION_S
        return 0.0, float(span)

    return 0.0, DURATION_S


