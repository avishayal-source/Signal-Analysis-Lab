"""Checks for extra waveforms and multi-source composite signals."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.chain import run_composite
from signal_lab.composite import combine_records
from signal_lab.constants import (
    COMBINE_ADD,
    COMBINE_MULTIPLY,
    COMBINE_SUBTRACT,
    VIEW_FOURIER,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_PULSE,
    WAVEFORM_SINE,
)
from signal_lab.generator import (
    generate_chirp,
    generate_damped_sinusoid,
    generate_exponential_decay,
    generate_gaussian_pulse,
    generate_pulse_train,
    generate_sine,
)
from signal_lab.parameters import CompositeParameters, GeneratorParameters, default_source
from signal_lab.spectrum import single_sided_spectrum

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def test_chirp_starts_near_the_start_frequency() -> None:
    record = generate_chirp(1.0, 5.0, 40.0, 0.0)
    assert record.samples[0] == pytest.approx(0.0, abs=1e-12)
    early = record.samples[:80]
    late = record.samples[-80:]
    early_zeros = np.count_nonzero(np.diff(np.signbit(early)))
    late_zeros = np.count_nonzero(np.diff(np.signbit(late)))
    assert late_zeros > early_zeros


def test_pulse_train_duty_cycle() -> None:
    record = generate_pulse_train(1.0, 5.0, 0.0, 0.25)
    high = np.mean(record.samples > 0.5)
    assert high == pytest.approx(0.25, abs=0.03)
    assert record.samples[0] == pytest.approx(1.0)


def test_exponential_decay_falls() -> None:
    record = generate_exponential_decay(2.0, 3.0)
    assert record.samples[0] == pytest.approx(2.0)
    assert record.samples[-1] < record.samples[0]
    assert np.all(np.diff(record.samples) < 0.0)


def test_gaussian_pulse_peaks_at_center() -> None:
    record = generate_gaussian_pulse(1.5, 0.5, 0.05)
    peak_index = int(np.argmax(record.samples))
    assert record.t[peak_index] == pytest.approx(0.5, abs=0.002)
    assert record.samples[peak_index] == pytest.approx(1.5, abs=0.02)


def test_damped_sinusoid_envelope_shrinks() -> None:
    record = generate_damped_sinusoid(1.0, 8.0, 0.0, 2.0)
    early_peak = float(np.max(np.abs(record.samples[:200])))
    late_peak = float(np.max(np.abs(record.samples[-200:])))
    assert late_peak < early_peak


def test_combine_add_subtract_and_multiply() -> None:
    first = generate_sine(1.0, 5.0, 0.0)
    second = generate_sine(0.5, 5.0, 0.0)
    added = combine_records([first, second], COMBINE_ADD)
    subtracted = combine_records([first, second], COMBINE_SUBTRACT)
    multiplied = combine_records([first, second], COMBINE_MULTIPLY)
    np.testing.assert_allclose(added.samples, first.samples + second.samples)
    np.testing.assert_allclose(subtracted.samples, first.samples - second.samples)
    np.testing.assert_allclose(multiplied.samples, first.samples * second.samples)


def test_disabled_source_is_left_out_of_the_composite() -> None:
    composite = CompositeParameters(
        sources=[
            GeneratorParameters(waveform=WAVEFORM_SINE, amplitude=1.0, frequency=5.0, enabled=True),
            GeneratorParameters(waveform=WAVEFORM_SINE, amplitude=1.0, frequency=12.0, enabled=False),
        ],
        mode=COMBINE_ADD,
    )
    sources, record = run_composite(composite)
    assert len(sources) == 1
    expected = generate_sine(1.0, 5.0, 0.0)
    np.testing.assert_allclose(record.samples, expected.samples, atol=1e-12)


def test_composite_fft_shows_both_source_peaks() -> None:
    composite = CompositeParameters(
        sources=[
            GeneratorParameters(amplitude=1.0, frequency=5.0, enabled=True),
            GeneratorParameters(amplitude=0.8, frequency=12.0, enabled=True),
        ],
        mode=COMBINE_ADD,
    )
    _sources, record = run_composite(composite)
    frequencies, magnitude = single_sided_spectrum(record)
    five = magnitude[np.isclose(frequencies, 5.0)][0]
    twelve = magnitude[np.isclose(frequencies, 12.0)][0]
    assert five == pytest.approx(1.0, abs=0.05)
    assert twelve == pytest.approx(0.8, abs=0.05)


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


def test_enabling_second_source_adds_its_trace(window: MainWindow) -> None:
    assert len(window.source_editors) == 2
    second = window.source_editors[1]
    second.enable_box.setChecked(True)
    first = generate_sine(1.0, 5.0, 0.0)
    other = generate_sine(1.0, 12.0, 0.0)
    np.testing.assert_allclose(window.source_curves[0].yData, first.samples, atol=1e-12)
    np.testing.assert_allclose(window.source_curves[1].yData, other.samples, atol=1e-12)
    np.testing.assert_allclose(
        window.curve.yData,
        first.samples + other.samples,
        atol=1e-12,
    )
    spectrum = window.spectrum_curve.yData
    freqs = window.spectrum_curve.xData
    assert spectrum[int(np.argmin(np.abs(freqs - 5.0)))] == pytest.approx(1.0, abs=0.05)
    assert spectrum[int(np.argmin(np.abs(freqs - 12.0)))] == pytest.approx(1.0, abs=0.05)


def test_multiply_mode_and_new_waveforms_in_the_window(window: MainWindow) -> None:
    window.source_editors[1].enable_box.setChecked(True)
    window.combine_selector.setCurrentText(COMBINE_MULTIPLY)
    first = generate_sine(1.0, 5.0, 0.0)
    other = generate_sine(1.0, 12.0, 0.0)
    np.testing.assert_allclose(window.curve.yData, first.samples * other.samples, atol=1e-12)

    window.source_editors[1].enable_box.setChecked(False)
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_CHIRP)
    assert window.curve.yData[0] == pytest.approx(0.0, abs=1e-12)
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_PULSE)
    assert window.curve.yData[0] == pytest.approx(1.0)
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_DECAY)
    assert window.curve.yData[0] == pytest.approx(1.0)
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_GAUSSIAN)
    window.view_selector.setCurrentText(VIEW_FOURIER)
    assert "not applicable" in window.plot_note.text()
    window.set_generator(1.0, 8.0, 0.0, waveform=WAVEFORM_DAMPED)
    assert "not applicable" in window.plot_note.text()


def test_default_source_two_starts_disabled() -> None:
    second = default_source(1)
    assert second.enabled is False
    assert second.frequency == 12.0
