"""Numeric measurements of the analyzed composite signal.

Time-domain values use the sampled sequence x[n], n = 0 .. N-1.
Frequency-domain values use the existing single-sided FFT magnitude spectrum.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.signal_record import SignalRecord
from signal_lab.spectrum import single_sided_spectrum

# Spectral peaks: keep local maxima at least this fraction of the dominant
# non-DC peak, and report at most this many peaks, strongest first.
PEAK_RELATIVE_THRESHOLD = 0.05
MAX_SPECTRAL_PEAKS = 8
# Harmonic readout shown in the lab. THD still uses every harmonic through Nyquist.
DISPLAY_HARMONIC_COUNT = 10


@dataclass(frozen=True)
class TimeMeasurements:
    """Time-domain measurements of one finite sampled record.

    Definitions (N samples):
    - mean: (1/N) * sum x[n]
    - RMS: sqrt( (1/N) * sum x[n]^2 )
    - variance: (1/N) * sum (x[n] - mean)^2
    - peak-to-peak: max(x) - min(x)
    - energy: sum x[n]^2  (discrete-time energy of the finite record)
    - crest factor: max(|x[n]|) / RMS, or None when RMS is 0
    """

    mean: float
    rms: float
    variance: float
    peak_to_peak: float
    energy: float
    crest_factor: float | None


@dataclass(frozen=True)
class SpectralPeak:
    """One reported FFT peak: frequency in Hz and single-sided magnitude."""

    frequency_hz: float
    magnitude: float


@dataclass(frozen=True)
class HarmonicAmplitude:
    """Amplitude of one harmonic of the chosen fundamental."""

    harmonic: int
    frequency_hz: float
    amplitude: float


@dataclass(frozen=True)
class FrequencyMeasurements:
    """Frequency-domain measurements of the composite spectrum.

    Dominant frequency is the bin of the largest non-DC magnitude, unless the
    record is all zeros. Spectral peaks are local maxima above a small fraction
    of that dominant peak. Harmonics use the supplied fundamental when it is
    positive; otherwise they use the dominant frequency when that is positive.
    THD is sqrt(sum_{k>=2} A_k^2) / A_1.
    """

    dominant_frequency_hz: float | None
    peaks: tuple[SpectralPeak, ...]
    fundamental_hz: float | None
    harmonics: tuple[HarmonicAmplitude, ...] | None
    thd_ratio: float | None
    thd_percent: float | None


def time_measurements(samples: np.ndarray) -> TimeMeasurements:
    """Return time-domain measurements of the sampled sequence."""
    x = np.asarray(samples, dtype=float).reshape(-1)
    n_samples = int(x.shape[0])
    if n_samples == 0:
        return TimeMeasurements(
            mean=0.0,
            rms=0.0,
            variance=0.0,
            peak_to_peak=0.0,
            energy=0.0,
            crest_factor=None,
        )

    mean = float(np.mean(x))
    mean_square = float(np.mean(x * x))
    rms = float(np.sqrt(mean_square))
    variance = float(np.mean((x - mean) ** 2))
    peak_to_peak = float(np.max(x) - np.min(x))
    energy = float(np.sum(x * x))
    peak_abs = float(np.max(np.abs(x)))
    crest_factor = None if rms == 0.0 else peak_abs / rms
    return TimeMeasurements(
        mean=mean,
        rms=rms,
        variance=variance,
        peak_to_peak=peak_to_peak,
        energy=energy,
        crest_factor=crest_factor,
    )


def dominant_frequency(
    frequencies: np.ndarray,
    magnitude: np.ndarray,
    samples: np.ndarray | None = None,
) -> float | None:
    """Frequency of the largest non-DC magnitude bin, or None for an all-zero record."""
    frequencies = np.asarray(frequencies, dtype=float)
    magnitude = np.asarray(magnitude, dtype=float)
    if samples is not None and _is_all_zero(samples):
        return None
    if magnitude.size == 0 or frequencies.size == 0:
        return None
    if magnitude.size == 1 or np.all(magnitude == 0.0):
        return None
    non_dc = magnitude[1:]
    if non_dc.size == 0 or float(np.max(non_dc)) == 0.0:
        return None
    peak_index = int(np.argmax(non_dc)) + 1
    return float(frequencies[peak_index])


def spectral_peaks(
    frequencies: np.ndarray,
    magnitude: np.ndarray,
    *,
    relative_threshold: float = PEAK_RELATIVE_THRESHOLD,
    max_peaks: int = MAX_SPECTRAL_PEAKS,
) -> tuple[SpectralPeak, ...]:
    """Return the strongest local-maximum peaks of the single-sided spectrum."""
    frequencies = np.asarray(frequencies, dtype=float)
    magnitude = np.asarray(magnitude, dtype=float)
    if magnitude.size == 0 or float(np.max(magnitude)) == 0.0:
        return ()

    dominant = dominant_frequency(frequencies, magnitude)
    if dominant is None:
        reference = float(magnitude[0]) if magnitude.size else 0.0
    else:
        non_dc_peak = float(np.max(magnitude[1:])) if magnitude.size > 1 else 0.0
        reference = non_dc_peak if non_dc_peak > 0.0 else float(np.max(magnitude))
    if reference <= 0.0:
        return ()

    threshold = relative_threshold * reference
    found: list[SpectralPeak] = []
    last = int(magnitude.size) - 1
    for index, value in enumerate(magnitude):
        amplitude = float(value)
        if amplitude < threshold:
            continue
        if not _is_local_maximum(magnitude, index, last):
            continue
        found.append(SpectralPeak(float(frequencies[index]), amplitude))

    found.sort(key=lambda peak: peak.magnitude, reverse=True)
    return tuple(found[:max_peaks])


def harmonic_amplitude_list(
    record: SignalRecord,
    fundamental_hz: float,
) -> tuple[HarmonicAmplitude, ...]:
    """Harmonic amplitudes from the Fourier-series helper, through Nyquist."""
    nyquist = record.fs / 2.0
    max_harmonic = max(int(np.floor(nyquist / fundamental_hz + 1e-12)), 1)
    frequencies, amplitudes = harmonic_amplitudes(
        record,
        fundamental_hz,
        max_harmonic=max_harmonic,
    )
    harmonics: list[HarmonicAmplitude] = []
    for index, (frequency, amplitude) in enumerate(zip(frequencies, amplitudes, strict=True)):
        harmonics.append(
            HarmonicAmplitude(
                harmonic=index,
                frequency_hz=float(frequency),
                amplitude=float(amplitude),
            )
        )
    return tuple(harmonics)


def total_harmonic_distortion(
    harmonics: tuple[HarmonicAmplitude, ...] | None,
) -> tuple[float | None, float | None]:
    """Return THD as a ratio and as a percentage, or (None, None) if undefined.

    THD = sqrt(A_2^2 + A_3^2 + ... + A_K^2) / A_1, using harmonics 2 through the
    last available harmonic. Undefined when harmonics are missing or A_1 is 0.
    """
    if not harmonics:
        return None, None
    by_index = {item.harmonic: item.amplitude for item in harmonics}
    fundamental = by_index.get(1)
    if fundamental is None or fundamental == 0.0:
        return None, None
    higher = [amplitude for harmonic, amplitude in by_index.items() if harmonic >= 2]
    if not higher:
        ratio = 0.0
    else:
        ratio = float(np.sqrt(np.sum(np.square(higher))) / fundamental)
    return ratio, 100.0 * ratio


def frequency_measurements(
    record: SignalRecord,
    preferred_fundamental_hz: float | None = None,
) -> FrequencyMeasurements:
    """Measure the composite record from its single-sided spectrum."""
    frequencies, magnitude = single_sided_spectrum(record)
    dominant = dominant_frequency(frequencies, magnitude, samples=record.samples)
    peaks = spectral_peaks(frequencies, magnitude)

    fundamental = _choose_fundamental(preferred_fundamental_hz, dominant)
    if fundamental is None:
        harmonics = None
        thd_ratio, thd_percent = None, None
    else:
        harmonics = harmonic_amplitude_list(record, fundamental)
        thd_ratio, thd_percent = total_harmonic_distortion(harmonics)

    return FrequencyMeasurements(
        dominant_frequency_hz=dominant,
        peaks=peaks,
        fundamental_hz=fundamental,
        harmonics=harmonics,
        thd_ratio=thd_ratio,
        thd_percent=thd_percent,
    )


def displayed_harmonics(
    harmonics: tuple[HarmonicAmplitude, ...] | None,
    count: int = DISPLAY_HARMONIC_COUNT,
) -> tuple[HarmonicAmplitude, ...]:
    """Return DC through harmonic `count` for the on-screen readout."""
    if not harmonics:
        return ()
    return tuple(item for item in harmonics if item.harmonic <= count)


def _choose_fundamental(
    preferred_fundamental_hz: float | None,
    dominant_hz: float | None,
) -> float | None:
    if preferred_fundamental_hz is not None and preferred_fundamental_hz > 0.0:
        return float(preferred_fundamental_hz)
    if dominant_hz is not None and dominant_hz > 0.0:
        return float(dominant_hz)
    return None


def _is_all_zero(samples: np.ndarray) -> bool:
    x = np.asarray(samples, dtype=float)
    return x.size == 0 or bool(np.all(x == 0.0))


def _is_local_maximum(magnitude: np.ndarray, index: int, last: int) -> bool:
    value = float(magnitude[index])
    if index == 0:
        return last == 0 or value > float(magnitude[1])
    if index == last:
        return value > float(magnitude[index - 1])
    left = float(magnitude[index - 1])
    right = float(magnitude[index + 1])
    return value >= left and value >= right and (value > left or value > right)
