"""Numpy-only digital filter design, application, and frequency response."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from signal_lab.constants import (
    FILTER_BUTTERWORTH,
    FILTER_BYPASS,
    FILTER_FIR,
    FILTER_LEAD_IN_MAX,
    FILTER_LEAD_IN_MIN,
    FILTER_MOVING_AVERAGE,
    FS_HZ,
    RESPONSE_BANDPASS,
    RESPONSE_BANDSTOP,
    RESPONSE_HIGHPASS,
    RESPONSE_LOWPASS,
    WINDOW_HAMMING,
    WINDOW_HANN,
    WINDOW_RECTANGULAR,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.signal_record import SignalRecord


@dataclass(frozen=True)
class DesignedFilter:
    """Coefficients and a short description of one designed filter."""

    kind: str
    b: np.ndarray
    a: np.ndarray
    fir: bool
    lead_in_samples: int


def _as_1d(values: np.ndarray) -> np.ndarray:
    return np.asarray(values, dtype=float).reshape(-1)


def moving_average_taps(length: int) -> np.ndarray:
    """Return a length-M causal moving-average impulse response."""
    length = max(int(length), 1)
    return np.full(length, 1.0 / length, dtype=float)


def _window(name: str, length: int) -> np.ndarray:
    n = np.arange(length, dtype=float)
    if length == 1:
        return np.ones(1, dtype=float)
    if name == WINDOW_RECTANGULAR:
        return np.ones(length, dtype=float)
    if name == WINDOW_HANN:
        return 0.5 - 0.5 * np.cos(2.0 * np.pi * n / (length - 1))
    if name == WINDOW_HAMMING:
        return 0.54 - 0.46 * np.cos(2.0 * np.pi * n / (length - 1))
    raise ValueError(f"unknown FIR window: {name}")


def _ideal_lowpass(length: int, cutoff_hz: float, fs: float) -> np.ndarray:
    """Linear-phase ideal low-pass impulse response before windowing."""
    midpoint = (length - 1) / 2.0
    n = np.arange(length, dtype=float) - midpoint
    normalized = cutoff_hz / fs
    return 2.0 * normalized * np.sinc(2.0 * normalized * n)


def _normalize_fir(taps: np.ndarray, response: str, params: FilterParameters, fs: float) -> np.ndarray:
    frequencies, magnitude, _phase = frequency_response(taps, np.array([1.0]), fs=fs)
    if response == RESPONSE_LOWPASS:
        scale = magnitude[0]
    elif response == RESPONSE_HIGHPASS:
        scale = magnitude[-1]
    elif response == RESPONSE_BANDPASS:
        center = 0.5 * (params.band_low_hz + params.band_high_hz)
        scale = float(np.interp(center, frequencies, magnitude))
    else:
        scale = max(float(magnitude[0]), float(magnitude[-1]))
    if abs(scale) < 1e-12:
        return taps
    return taps / scale


def design_fir(params: FilterParameters, fs: float = FS_HZ) -> np.ndarray:
    """Design a window-method FIR filter and return its taps."""
    length = int(params.fir_length)
    if params.response == RESPONSE_LOWPASS:
        taps = _ideal_lowpass(length, params.cutoff_hz, fs)
    elif params.response == RESPONSE_HIGHPASS:
        taps = -_ideal_lowpass(length, params.cutoff_hz, fs)
        taps[(length - 1) // 2] += 1.0
    elif params.response == RESPONSE_BANDPASS:
        taps = _ideal_lowpass(length, params.band_high_hz, fs) - _ideal_lowpass(
            length, params.band_low_hz, fs
        )
    elif params.response == RESPONSE_BANDSTOP:
        band = _ideal_lowpass(length, params.band_high_hz, fs) - _ideal_lowpass(
            length, params.band_low_hz, fs
        )
        taps = -band
        taps[(length - 1) // 2] += 1.0
    else:
        raise ValueError(f"unknown FIR response: {params.response}")
    taps = taps * _window(params.fir_window, length)
    return _normalize_fir(taps, params.response, params, fs)


def _butterworth_poles(order: int) -> np.ndarray:
    """Analog prototype poles on the unit circle in the left half-plane."""
    k = np.arange(1, order + 1)
    angles = np.pi * (2 * k + order - 1) / (2.0 * order)
    return np.exp(1j * angles)


def _prewarp(frequency_hz: float, fs: float) -> float:
    limited = min(max(frequency_hz, 1e-6), 0.5 * fs - 1e-6)
    return 2.0 * fs * np.tan(np.pi * limited / fs)


def _bilinear_poles_zeros(
    zeros: np.ndarray,
    poles: np.ndarray,
    gain: float,
    fs: float,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Map analog zeros, poles, and gain through the bilinear transform."""
    scale = 2.0 * fs
    digital_zeros = (scale + zeros) / (scale - zeros)
    digital_poles = (scale + poles) / (scale - poles)
    relative_degree = len(poles) - len(zeros)
    digital_zeros = np.concatenate(
        [digital_zeros, -np.ones(relative_degree, dtype=complex)]
    )
    gain_num = np.prod(scale - zeros) if zeros.size else 1.0
    gain_den = np.prod(scale - poles) if poles.size else 1.0
    digital_gain = gain * np.real(gain_num / gain_den)
    return digital_zeros, digital_poles, float(digital_gain)


def _zpk_to_ba(zeros: np.ndarray, poles: np.ndarray, gain: float) -> tuple[np.ndarray, np.ndarray]:
    b = np.real(gain * np.poly(zeros))
    a = np.real(np.poly(poles))
    return np.asarray(b, dtype=float), np.asarray(a, dtype=float)


def design_butterworth(params: FilterParameters, fs: float = FS_HZ) -> tuple[np.ndarray, np.ndarray]:
    """Design a digital Butterworth filter and return (b, a)."""
    order = int(params.butterworth_order)
    prototype_poles = _butterworth_poles(order)
    prototype_zeros = np.array([], dtype=complex)
    prototype_gain = 1.0

    if params.response == RESPONSE_LOWPASS:
        wc = _prewarp(params.cutoff_hz, fs)
        zeros = prototype_zeros
        poles = prototype_poles * wc
        gain = prototype_gain * wc**order
    elif params.response == RESPONSE_HIGHPASS:
        wc = _prewarp(params.cutoff_hz, fs)
        zeros = np.zeros(order, dtype=complex)
        poles = wc / prototype_poles
        gain = prototype_gain
    elif params.response in (RESPONSE_BANDPASS, RESPONSE_BANDSTOP):
        wl = _prewarp(params.band_low_hz, fs)
        wh = _prewarp(params.band_high_hz, fs)
        bandwidth = wh - wl
        center_sq = wl * wh
        if params.response == RESPONSE_BANDPASS:
            zeros = np.zeros(order, dtype=complex)
            poles = []
            for pole in prototype_poles:
                # (s^2 + w0^2) / (B s) = p  =>  s^2 - p B s + w0^2 = 0
                disc = np.sqrt((pole * bandwidth) ** 2 - 4.0 * center_sq + 0j)
                poles.append(0.5 * (pole * bandwidth + disc))
                poles.append(0.5 * (pole * bandwidth - disc))
            poles = np.asarray(poles, dtype=complex)
            gain = prototype_gain * bandwidth**order
        else:
            zeros = np.concatenate(
                [
                    1j * np.sqrt(center_sq) * np.ones(order),
                    -1j * np.sqrt(center_sq) * np.ones(order),
                ]
            )
            poles = []
            for pole in prototype_poles:
                # B s / (s^2 + w0^2) = p  =>  p s^2 - B s + p w0^2 = 0
                if abs(pole) < 1e-15:
                    continue
                disc = np.sqrt(bandwidth**2 - 4.0 * (pole**2) * center_sq + 0j)
                poles.append((bandwidth + disc) / (2.0 * pole))
                poles.append((bandwidth - disc) / (2.0 * pole))
            poles = np.asarray(poles, dtype=complex)
            gain = prototype_gain
    else:
        raise ValueError(f"unknown Butterworth response: {params.response}")

    digital_zeros, digital_poles, digital_gain = _bilinear_poles_zeros(zeros, poles, gain, fs)
    b, a = _zpk_to_ba(digital_zeros, digital_poles, digital_gain)

    # Match the intended passband gain after the bilinear map.
    frequencies, magnitude, _phase = frequency_response(b, a, fs=fs)
    if params.response == RESPONSE_LOWPASS:
        scale = magnitude[0]
    elif params.response == RESPONSE_HIGHPASS:
        scale = magnitude[-1]
    elif params.response == RESPONSE_BANDPASS:
        center_hz = float(np.sqrt(params.band_low_hz * params.band_high_hz))
        scale = float(np.interp(center_hz, frequencies, magnitude))
    else:
        scale = magnitude[0]
    if abs(scale) > 1e-12:
        b = b / scale
    return b, a


def lead_in_samples(params: FilterParameters, fs: float = FS_HZ) -> int:
    """Samples generated before the visible window so the start is settled."""
    params = _clamped(params)
    if params.is_bypass():
        return 0
    if params.filter_type == FILTER_MOVING_AVERAGE:
        needed = params.moving_average_length + 8
    elif params.filter_type == FILTER_FIR:
        needed = params.fir_length + 8
    else:
        cutoff = params.cutoff_hz
        if params.uses_band_edges():
            cutoff = max(params.band_low_hz, 1.0)
        needed = int(round(fs / max(cutoff, 1.0))) * (params.butterworth_order + 2)
    return int(min(max(needed, FILTER_LEAD_IN_MIN), FILTER_LEAD_IN_MAX))


def _clamped(params: FilterParameters) -> FilterParameters:
    copy = FilterParameters(
        filter_type=params.filter_type,
        response=params.response,
        cutoff_hz=params.cutoff_hz,
        band_low_hz=params.band_low_hz,
        band_high_hz=params.band_high_hz,
        fir_length=params.fir_length,
        fir_window=params.fir_window,
        butterworth_order=params.butterworth_order,
        moving_average_length=params.moving_average_length,
    )
    copy.clamp_all()
    return copy


def design_filter(params: FilterParameters, fs: float = FS_HZ) -> DesignedFilter:
    """Return coefficients for the current filter controls."""
    params = _clamped(params)
    if params.filter_type == FILTER_BYPASS:
        return DesignedFilter(
            kind=FILTER_BYPASS,
            b=np.array([1.0]),
            a=np.array([1.0]),
            fir=True,
            lead_in_samples=0,
        )
    if params.filter_type == FILTER_MOVING_AVERAGE:
        taps = moving_average_taps(params.moving_average_length)
        return DesignedFilter(
            kind=FILTER_MOVING_AVERAGE,
            b=taps,
            a=np.array([1.0]),
            fir=True,
            lead_in_samples=lead_in_samples(params, fs=fs),
        )
    if params.filter_type == FILTER_FIR:
        taps = design_fir(params, fs=fs)
        return DesignedFilter(
            kind=FILTER_FIR,
            b=taps,
            a=np.array([1.0]),
            fir=True,
            lead_in_samples=lead_in_samples(params, fs=fs),
        )
    if params.filter_type == FILTER_BUTTERWORTH:
        b, a = design_butterworth(params, fs=fs)
        return DesignedFilter(
            kind=FILTER_BUTTERWORTH,
            b=b,
            a=a,
            fir=False,
            lead_in_samples=lead_in_samples(params, fs=fs),
        )
    raise ValueError(f"unknown filter type: {params.filter_type}")


def lfilter(b: np.ndarray, a: np.ndarray, samples: np.ndarray) -> np.ndarray:
    """Apply a causal filter with zero initial conditions."""
    b = _as_1d(b)
    a = _as_1d(a)
    x = _as_1d(samples)
    if a.size == 0 or abs(a[0]) < 1e-18:
        raise ValueError("a[0] must be nonzero")
    b = b / a[0]
    a = a / a[0]
    y = np.zeros_like(x)
    for n in range(x.size):
        acc = 0.0
        for k, coeff in enumerate(b):
            if n - k >= 0:
                acc += coeff * x[n - k]
        for k, coeff in enumerate(a[1:], start=1):
            if n - k >= 0:
                acc -= coeff * y[n - k]
        y[n] = acc
    return y


def apply_designed_filter(samples: np.ndarray, designed: DesignedFilter) -> np.ndarray:
    """Filter a sequence. Bypass returns a copy."""
    x = _as_1d(samples)
    if designed.kind == FILTER_BYPASS:
        return x.copy()
    if designed.fir:
        full = np.convolve(x, designed.b, mode="full")
        return full[: x.size]
    return lfilter(designed.b, designed.a, x)


def apply_filter(
    record: SignalRecord,
    params: FilterParameters,
    lead_in: SignalRecord | None = None,
) -> SignalRecord:
    """Filter `record`, optionally using a lead-in that is then discarded.

    The filter starts from zeros at the beginning of the lead-in. Only the
    samples that belong to `record` are returned, so the displayed window is
    not only the startup transient.
    """
    designed = design_filter(params, fs=record.fs)
    if lead_in is None or lead_in.n_samples == 0 or designed.lead_in_samples == 0:
        filtered = apply_designed_filter(record.samples, designed)
        return SignalRecord(samples=filtered, fs=record.fs, t=record.t.copy())

    extended = np.concatenate([lead_in.samples, record.samples])
    filtered = apply_designed_filter(extended, designed)
    visible = filtered[lead_in.n_samples :]
    return SignalRecord(samples=visible, fs=record.fs, t=record.t.copy())


def frequency_response(
    b: np.ndarray,
    a: np.ndarray,
    fs: float = FS_HZ,
    n_points: int = 512,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return frequency in Hz, magnitude, and unwrapped phase in radians."""
    b = _as_1d(b)
    a = _as_1d(a)
    omega = np.linspace(0.0, np.pi, n_points)
    z_inverse = np.exp(-1j * omega)
    # Coefficients are stored low order first: b[0] + b[1] z^{-1} + ...
    numerator = np.polynomial.polynomial.polyval(z_inverse, b)
    denominator = np.polynomial.polynomial.polyval(z_inverse, a)
    response = numerator / denominator
    frequencies = omega * fs / (2.0 * np.pi)
    magnitude = np.abs(response)
    phase = np.unwrap(np.angle(response))
    # Phase is not meaningful where the magnitude is numerically zero.
    # Hold the last defined phase so the returned array stays finite.
    silent = magnitude < 1e-8
    if np.any(silent):
        phase = phase.copy()
        last = 0.0
        for index, hidden in enumerate(silent):
            if hidden:
                phase[index] = last
            else:
                last = float(phase[index])
    return frequencies, magnitude, phase


def response_of(
    params: FilterParameters,
    fs: float = FS_HZ,
    n_points: int = 512,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Magnitude and phase response of the current filter controls."""
    designed = design_filter(params, fs=fs)
    return frequency_response(designed.b, designed.a, fs=fs, n_points=n_points)
