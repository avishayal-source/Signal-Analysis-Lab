"""Unit checks for time-domain, frequency-domain, and cursor measurements."""

from __future__ import annotations

import numpy as np
import pytest

from signal_lab.cursors import pair_readout, snap_cursor
from signal_lab.generator import generate_sine, generate_square
from signal_lab.measurements import (
    HarmonicAmplitude,
    frequency_measurements,
    time_measurements,
    total_harmonic_distortion,
)
from signal_lab.signal_record import SignalRecord
from signal_lab.spectrum import single_sided_spectrum


def test_default_sine_time_measurements() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    values = time_measurements(record.samples)
    assert values.mean == pytest.approx(0.0, abs=1e-12)
    assert values.rms == pytest.approx(1.0 / np.sqrt(2.0), abs=1e-12)
    assert values.variance == pytest.approx(0.5, abs=1e-12)
    assert values.peak_to_peak == pytest.approx(2.0, abs=1e-3)
    assert values.energy == pytest.approx(500.0, abs=1e-9)
    assert values.crest_factor == pytest.approx(np.sqrt(2.0), abs=1e-3)


def test_zero_signal_crest_factor_is_undefined() -> None:
    values = time_measurements(np.zeros(1000))
    assert values.mean == 0.0
    assert values.rms == 0.0
    assert values.energy == 0.0
    assert values.crest_factor is None


def test_energy_is_sum_of_squares() -> None:
    samples = np.array([1.0, -2.0, 3.0])
    values = time_measurements(samples)
    assert values.energy == pytest.approx(14.0)
    assert values.peak_to_peak == pytest.approx(5.0)
    assert values.mean == pytest.approx(2.0 / 3.0)


def test_dominant_frequency_and_peaks_for_default_sine() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    values = frequency_measurements(record, preferred_fundamental_hz=5.0)
    assert values.dominant_frequency_hz == pytest.approx(5.0)
    assert values.peaks
    assert values.peaks[0].frequency_hz == pytest.approx(5.0)
    assert values.peaks[0].magnitude == pytest.approx(1.0, abs=0.02)
    assert len(values.peaks) <= 8


def test_zero_signal_has_no_dominant_frequency() -> None:
    times = np.arange(1000, dtype=float) / 1000.0
    record = SignalRecord(samples=np.zeros(1000), fs=1000.0, t=times)
    values = frequency_measurements(record)
    assert values.dominant_frequency_hz is None
    assert values.peaks == ()
    assert values.harmonics is None
    assert values.thd_ratio is None
    assert values.thd_percent is None


def test_zero_signal_with_periodic_fundamental_has_zero_harmonics_and_no_thd() -> None:
    times = np.arange(1000, dtype=float) / 1000.0
    record = SignalRecord(samples=np.zeros(1000), fs=1000.0, t=times)
    values = frequency_measurements(record, preferred_fundamental_hz=5.0)
    assert values.fundamental_hz == pytest.approx(5.0)
    assert values.harmonics is not None
    assert all(item.amplitude == pytest.approx(0.0) for item in values.harmonics)
    assert values.thd_ratio is None
    assert values.thd_percent is None


def test_sine_harmonics_and_thd_are_near_zero() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    values = frequency_measurements(record, preferred_fundamental_hz=5.0)
    assert values.harmonics is not None
    fundamental = next(item for item in values.harmonics if item.harmonic == 1)
    assert fundamental.amplitude == pytest.approx(1.0, abs=1e-9)
    assert values.thd_ratio is not None
    assert values.thd_ratio < 1e-6
    assert values.thd_percent == pytest.approx(100.0 * values.thd_ratio)


def test_square_wave_thd_uses_odd_harmonics() -> None:
    record = generate_square(1.0, 5.0, 0.0)
    values = frequency_measurements(record, preferred_fundamental_hz=5.0)
    assert values.thd_ratio is not None
    assert values.thd_ratio > 0.3
    assert values.thd_percent is not None
    assert values.thd_percent > 30.0


def test_thd_not_applicable_when_fundamental_amplitude_is_zero() -> None:
    harmonics = (
        HarmonicAmplitude(0, 0.0, 1.0),
        HarmonicAmplitude(1, 5.0, 0.0),
        HarmonicAmplitude(2, 10.0, 0.4),
    )
    ratio, percent = total_harmonic_distortion(harmonics)
    assert ratio is None
    assert percent is None


def test_thd_not_applicable_when_harmonics_are_missing() -> None:
    ratio, percent = total_harmonic_distortion(None)
    assert ratio is None
    assert percent is None


def test_dominant_frequency_is_used_when_no_preferred_fundamental() -> None:
    record = generate_sine(1.0, 8.0, 0.0)
    values = frequency_measurements(record)
    assert values.fundamental_hz == pytest.approx(8.0)
    assert values.harmonics is not None


def test_cursor_snaps_to_nearest_sample_and_reports_delta() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    point = snap_cursor(record.t, record.samples, 0.201)
    assert point.axis == pytest.approx(0.201)
    readout = pair_readout(record.t, record.samples, 0.20, 0.40)
    assert readout.delta_axis == pytest.approx(0.20)
    expected = float(record.samples[400] - record.samples[200])
    assert readout.delta_value == pytest.approx(expected)


def test_frequency_cursor_snaps_to_nearest_fft_bin() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    frequencies, magnitude = single_sided_spectrum(record)
    point = snap_cursor(frequencies, magnitude, 5.4)
    assert point.axis == pytest.approx(5.0)
    assert point.value == pytest.approx(1.0, abs=0.02)
