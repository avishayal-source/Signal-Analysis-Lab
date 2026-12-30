"""Unit and offscreen GUI checks for the FFT and Fourier series views."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.chain import run_chain
from signal_lab.constants import VIEW_FOURIER, VIEW_FREQUENCY, VIEW_TIME
from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.generator import generate_sine
from signal_lab.parameters import GeneratorParameters
from signal_lab.spectrum import single_sided_spectrum

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def test_default_sine_fft_peaks_near_five_hz() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    frequencies, magnitude = single_sided_spectrum(record)
    peak_index = int(np.argmax(magnitude))
    assert frequencies[peak_index] == pytest.approx(5.0)
    assert magnitude[peak_index] == pytest.approx(1.0, abs=0.02)


def test_fft_peak_follows_amplitude_and_frequency() -> None:
    record = generate_sine(2.5, 12.0, 0.4)
    frequencies, magnitude = single_sided_spectrum(record)
    peak_index = int(np.argmax(magnitude))
    assert frequencies[peak_index] == pytest.approx(12.0)
    assert magnitude[peak_index] == pytest.approx(2.5, abs=0.05)


def test_fourier_series_of_default_sine_is_one_harmonic() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    frequencies, amplitudes = harmonic_amplitudes(record, 5.0)
    harmonic_index = int(np.where(np.isclose(frequencies, 5.0))[0][0])
    assert amplitudes[0] == pytest.approx(0.0, abs=1e-12)
    assert amplitudes[harmonic_index] == pytest.approx(1.0, abs=1e-9)
    other = np.delete(amplitudes, [0, harmonic_index])
    assert np.max(other) < 1e-9


def test_chain_spectrum_matches_generator_in_stage_two() -> None:
    params = GeneratorParameters()
    record = run_chain(params)
    frequencies, magnitude = single_sided_spectrum(record)
    peak_index = int(np.argmax(magnitude))
    assert frequencies[peak_index] == pytest.approx(params.frequency)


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


def test_view_selector_switches_notes_and_keeps_live_sine(window: MainWindow) -> None:
    assert window.view_selector.currentText() == VIEW_TIME
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    assert "FFT spectrum" in window.plot_note.text()
    spectrum_x = window.spectrum_curve.xData
    spectrum_y = window.spectrum_curve.yData
    peak_index = int(np.argmax(spectrum_y))
    assert spectrum_x[peak_index] == pytest.approx(5.0)

    window.view_selector.setCurrentText(VIEW_FOURIER)
    assert "Fourier series" in window.plot_note.text()
    harmonic_x = window.fourier_stems.xData
    harmonic_y = window.fourier_stems.yData
    harmonic_index = int(np.where(np.isclose(harmonic_x, 5.0))[0][0])
    assert harmonic_y[harmonic_index] == pytest.approx(1.0, abs=1e-9)

    window.set_generator(1.0, 9.0, 0.0)
    harmonic_x = window.fourier_stems.xData
    harmonic_y = window.fourier_stems.yData
    harmonic_index = int(np.where(np.isclose(harmonic_x, 9.0))[0][0])
    assert harmonic_y[harmonic_index] == pytest.approx(1.0, abs=1e-9)
    spectrum_x = window.spectrum_curve.xData
    spectrum_y = window.spectrum_curve.yData
    assert spectrum_x[int(np.argmax(spectrum_y))] == pytest.approx(9.0)
