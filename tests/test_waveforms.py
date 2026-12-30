"""Checks for square, triangle, sawtooth, and noise generators."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.constants import (
    VIEW_FOURIER,
    WAVEFORM_NOISE,
    WAVEFORM_SAWTOOTH,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
)
from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.generator import (
    generate_from_parameters,
    generate_noise,
    generate_sawtooth,
    generate_square,
    generate_triangle,
)
from signal_lab.parameters import GeneratorParameters
from signal_lab.spectrum import single_sided_spectrum

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def test_square_wave_takes_two_levels() -> None:
    record = generate_square(1.0, 5.0, 0.0)
    assert set(np.unique(record.samples)).issubset({-1.0, 1.0})
    assert record.samples[0] == pytest.approx(1.0)
    assert np.max(record.samples) == pytest.approx(1.0)
    assert np.min(record.samples) == pytest.approx(-1.0)


def test_triangle_starts_at_zero_and_rises() -> None:
    record = generate_triangle(1.0, 5.0, 0.0)
    assert record.samples[0] == pytest.approx(0.0, abs=1e-12)
    assert record.samples[1] > 0.0
    assert np.max(record.samples) == pytest.approx(1.0, abs=0.02)
    assert np.min(record.samples) == pytest.approx(-1.0, abs=0.02)


def test_sawtooth_starts_at_negative_amplitude() -> None:
    record = generate_sawtooth(1.5, 5.0, 0.0)
    assert record.samples[0] == pytest.approx(-1.5)
    assert record.samples[1] > record.samples[0]


def test_noise_repeats_for_the_same_seed() -> None:
    first = generate_noise(1.0, 7)
    second = generate_noise(1.0, 7)
    other = generate_noise(1.0, 8)
    np.testing.assert_array_equal(first.samples, second.samples)
    assert not np.array_equal(first.samples, other.samples)
    scaled = generate_noise(2.0, 7)
    np.testing.assert_allclose(scaled.samples, 2.0 * first.samples)


def test_square_has_odd_harmonics() -> None:
    record = generate_square(1.0, 5.0, 0.0)
    frequencies, amplitudes = harmonic_amplitudes(record, 5.0)
    fund = amplitudes[np.isclose(frequencies, 5.0)][0]
    second = amplitudes[np.isclose(frequencies, 10.0)][0]
    third = amplitudes[np.isclose(frequencies, 15.0)][0]
    assert fund > 1.0
    assert third > 0.3
    assert second < 0.05


def test_noise_fft_is_defined() -> None:
    record = generate_from_parameters(
        GeneratorParameters(waveform=WAVEFORM_NOISE, amplitude=1.0, seed=3)
    )
    frequencies, magnitude = single_sided_spectrum(record)
    assert frequencies[-1] == pytest.approx(500.0)
    assert np.max(magnitude) > 0.0


@pytest.fixture(scope="module")
def qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def window(qt_app: QApplication) -> MainWindow:
    widget = MainWindow()
    yield widget
    widget.close()


def test_waveform_selector_changes_the_trace(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_SQUARE)
    assert set(np.unique(np.round(window.curve.yData, decimals=12))).issubset({-1.0, 1.0})
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_TRIANGLE)
    assert window.curve.yData[0] == pytest.approx(0.0, abs=1e-12)
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_SAWTOOTH)
    assert window.curve.yData[0] == pytest.approx(-1.0)


def test_noise_disables_fourier_series(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_NOISE, seed=4)
    assert not window.frequency.slider.isEnabled()
    assert window.seed_spin.isEnabled()
    window.view_selector.setCurrentText(VIEW_FOURIER)
    assert "not applicable" in window.plot_note.text()
    stems = window.fourier_stems.yData
    assert stems is None or len(stems) == 0
