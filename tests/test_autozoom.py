"""Axis-range helpers and window auto zoom for analyzer views."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.autozoom import (
    fourier_view_range,
    initial_time_range,
    periodic_time_span,
    response_view_range,
    spectrum_view_range,
)
from signal_lab.constants import (
    FILTER_BUTTERWORTH,
    FILTER_BYPASS,
    NYQUIST_HZ,
    RESPONSE_LOWPASS,
    VIEW_FOURIER,
    VIEW_FREQUENCY,
    VIEW_MAGNITUDE,
    VIEW_PHASE,
    VIEW_TIME,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
    WAVEFORM_SINE,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.filters import response_of
from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.generator import generate_sine
from signal_lab.parameters import CompositeParameters, GeneratorParameters, default_source
from signal_lab.spectrum import single_sided_spectrum

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def test_five_hz_spectrum_zooms_near_the_peak() -> None:
    frequencies, magnitude = single_sided_spectrum(generate_sine(1.0, 5.0, 0.0))
    start, end = spectrum_view_range(frequencies, magnitude)
    assert start <= 5.0 <= end
    assert end - start < 40.0
    assert end < NYQUIST_HZ


def test_noise_spectrum_keeps_most_of_the_band() -> None:
    frequencies = np.linspace(0.0, NYQUIST_HZ, 501)
    magnitude = np.full_like(frequencies, 0.2)
    start, end = spectrum_view_range(frequencies, magnitude)
    assert start == pytest.approx(0.0)
    assert end == pytest.approx(NYQUIST_HZ)


def test_fourier_range_follows_occupied_harmonics() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    frequencies, amplitudes = harmonic_amplitudes(record, 5.0)
    start, end = fourier_view_range(frequencies, amplitudes)
    assert start == pytest.approx(0.0)
    assert end < float(frequencies[-1])
    assert end > 5.0


def test_lowpass_response_zooms_to_the_transition() -> None:
    params = FilterParameters(
        filter_type=FILTER_BUTTERWORTH,
        response=RESPONSE_LOWPASS,
        cutoff_hz=40.0,
        butterworth_order=4,
    )
    frequencies, magnitude, _phase = response_of(params)
    start, end = response_view_range(frequencies, magnitude, params)
    assert start == pytest.approx(0.0)
    assert 40.0 < end < 250.0


def test_bypass_response_stays_full_band() -> None:
    params = FilterParameters(filter_type=FILTER_BYPASS)
    frequencies, magnitude, _phase = response_of(params)
    start, end = response_view_range(frequencies, magnitude, params)
    assert start == pytest.approx(0.0)
    assert end == pytest.approx(NYQUIST_HZ)


def test_default_five_hz_keeps_the_one_second_window() -> None:
    assert periodic_time_span(5.0) == pytest.approx(1.0)
    assert initial_time_range(CompositeParameters()) == (0.0, 1.0)


def test_fast_periodic_wave_opens_on_several_cycles() -> None:
    source = GeneratorParameters(waveform=WAVEFORM_SINE, frequency=50.0, enabled=True)
    composite = CompositeParameters(sources=[source, default_source(1)])
    start, end = initial_time_range(composite)
    assert start == pytest.approx(0.0)
    assert end == pytest.approx(periodic_time_span(50.0))
    assert 4.0 <= 50.0 * (end - start) <= 8.0


def test_gaussian_pulse_window_covers_the_bump() -> None:
    source = GeneratorParameters(
        waveform=WAVEFORM_GAUSSIAN,
        amplitude=1.0,
        center=0.5,
        width=0.05,
        enabled=True,
    )
    start, end = initial_time_range(CompositeParameters(sources=[source]))
    assert start < 0.5 < end
    assert start > 0.2
    assert end < 0.8


@pytest.fixture(scope="module")
def qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def window(qt_app: QApplication) -> MainWindow:
    widget = MainWindow()
    widget.show()
    yield widget
    widget.close()


def test_view_switch_returns_to_time_domain_and_updates_the_plot(window: MainWindow) -> None:
    window.set_time_range(-0.2, 0.8)
    for view in (VIEW_FREQUENCY, VIEW_FOURIER, VIEW_MAGNITUDE, VIEW_PHASE):
        window.view_selector.setCurrentText(view)
        assert window.view_selector.currentText() == view
        assert window.view_stack.currentIndex() == window.view_selector.currentIndex()
        window.view_selector.setCurrentText(VIEW_TIME)
        assert window.view_selector.currentText() == VIEW_TIME
        assert window.view_stack.currentWidget() is window.plot
        assert window.plot.isVisible()
        assert window.visible_time_range()[0] == pytest.approx(-0.2)
        assert window.curve.xData[0] == pytest.approx(-0.2)
    window.set_generator(1.5, 7.0, 0.0)
    times = np.asarray(window.curve.xData)
    samples = np.asarray(window.curve.yData)
    expected = 1.5 * np.sin(2.0 * np.pi * 7.0 * times)
    np.testing.assert_allclose(samples, expected, atol=1e-12)


def test_hidden_time_plot_range_does_not_replace_the_stored_window(window: MainWindow) -> None:
    window.set_time_range(-0.2, 0.8)
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    window.plot.setXRange(4.0, 5.0, padding=0)
    window.refresh()
    assert window.visible_time_range()[0] == pytest.approx(-0.2)
    assert window.visible_time_range()[1] == pytest.approx(0.8)
    window.view_selector.setCurrentText(VIEW_TIME)
    assert window.plot.getViewBox().viewRange()[0][0] == pytest.approx(-0.2)
    assert window.curve.xData[0] == pytest.approx(-0.2)


def test_frequency_view_opens_zoomed_on_a_five_hz_sine(window: MainWindow) -> None:
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    x_range = window.frequency_plot.getViewBox().viewRange()[0]
    assert x_range[0] <= 5.0 <= x_range[1]
    assert x_range[1] - x_range[0] < 40.0
    assert x_range[1] < NYQUIST_HZ


def test_manual_frequency_zoom_survives_an_amplitude_change(window: MainWindow) -> None:
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    window.frequency_plot.setXRange(0.0, 80.0, padding=0)
    window.set_generator(2.0, 5.0, 0.0)
    x_range = window.frequency_plot.getViewBox().viewRange()[0]
    assert x_range[0] == pytest.approx(0.0, abs=0.5)
    assert x_range[1] == pytest.approx(80.0, abs=1.0)


def test_frequency_change_rezooms_the_spectrum(window: MainWindow) -> None:
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    window.set_generator(1.0, 40.0, 0.0)
    x_range = window.frequency_plot.getViewBox().viewRange()[0]
    assert x_range[0] <= 40.0 <= x_range[1]
    assert x_range[1] < NYQUIST_HZ
    assert x_range[1] > 40.0


def test_magnitude_view_zooms_a_narrow_lowpass(window: MainWindow) -> None:
    params = FilterParameters(
        filter_type=FILTER_BUTTERWORTH,
        response=RESPONSE_LOWPASS,
        cutoff_hz=40.0,
    )
    window.filter_editor.apply_parameters(params)
    window.refresh()
    window.view_selector.setCurrentText(VIEW_MAGNITUDE)
    x_range = window.magnitude_plot.getViewBox().viewRange()[0]
    assert x_range[1] < 250.0
    assert x_range[1] > 40.0
    window.view_selector.setCurrentText(VIEW_PHASE)
    phase_range = window.phase_plot.getViewBox().viewRange()[0]
    assert phase_range[1] < 250.0
    assert phase_range[1] > 40.0


def test_fast_sine_opens_on_a_short_time_window(window: MainWindow) -> None:
    window.set_generator(1.0, 50.0, 0.0)
    before = window.visible_time_range()
    assert before[1] == pytest.approx(1.0)
    window._apply_initial_time_zoom()
    window.refresh()
    start, end = window.visible_time_range()
    assert start == pytest.approx(0.0)
    assert end < 0.3
    window.set_time_range(1.5, 1.5 + (end - start))
    times = np.asarray(window.curve.xData)
    samples = np.asarray(window.curve.yData)
    assert times[0] == pytest.approx(1.5)
    assert times[-1] > 1.5
    expected = np.sin(2.0 * np.pi * 50.0 * times)
    np.testing.assert_allclose(samples, expected, atol=1e-12)


def test_gaussian_launch_window_covers_the_pulse(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_GAUSSIAN)
    window._apply_initial_time_zoom()
    window.refresh()
    start, end = window.visible_time_range()
    assert start < 0.5 < end
    assert end - start < 1.0
    window.set_time_range(-0.2, 0.2)
    assert window.curve.xData[0] == pytest.approx(-0.2)


def test_noise_keeps_the_default_time_window(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_NOISE, seed=2)
    window._apply_initial_time_zoom()
    window.refresh()
    start, end = window.visible_time_range()
    assert start == pytest.approx(0.0)
    assert end == pytest.approx(1.0)


def test_refresh_does_not_snap_a_scrolled_time_window(window: MainWindow) -> None:
    window.set_generator(1.0, 50.0, 0.0)
    window._apply_initial_time_zoom()
    window.refresh()
    window.set_time_range(1.5, 1.62)
    window.set_generator(1.2, 50.0, 0.0)
    start, end = window.visible_time_range()
    assert start == pytest.approx(1.5)
    assert end == pytest.approx(1.62)
    assert window.curve.xData[0] == pytest.approx(1.5)


def test_load_applies_initial_time_zoom_for_a_fast_sine(qt_app: QApplication, tmp_path) -> None:
    widget = MainWindow(database_path=str(tmp_path / "autozoom-experiments.sqlite"))
    widget.show()
    try:
        widget.set_generator(1.0, 50.0, 0.0)
        widget.view_selector.setCurrentText(VIEW_FREQUENCY)
        widget.time_cursor_a.setValue(0.03)
        widget.time_cursor_b.setValue(0.06)
        widget.save_experiment("Fast sine")
        widget.set_time_range(2.0, 3.0)
        widget.set_generator(1.0, 5.0, 0.0)
        widget.view_selector.setCurrentText(VIEW_TIME)
        widget.load_selected_experiment("Fast sine")
        assert widget.params.frequency == pytest.approx(50.0)
        assert widget.view_selector.currentText() == VIEW_FREQUENCY
        assert widget.view_stack.currentWidget() is widget.frequency_plot
        start, end = widget.visible_time_range()
        assert start == pytest.approx(0.0)
        assert end < 0.3
        assert widget.curve.xData[0] == pytest.approx(0.0)
        widget.view_selector.setCurrentText(VIEW_TIME)
        assert widget.view_stack.currentWidget() is widget.plot
        assert widget.curve.xData[0] == pytest.approx(0.0)
        widget.set_time_range(-0.3, -0.3 + (end - start))
        assert widget.curve.xData[0] == pytest.approx(-0.3)
    finally:
        widget.close()
