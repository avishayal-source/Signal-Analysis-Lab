"""Checks for bypass, moving average, FIR, and Butterworth filters."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.chain import evaluate_chain
from signal_lab.constants import (
    FILTER_BUTTERWORTH,
    FILTER_BYPASS,
    FILTER_FIR,
    FILTER_MOVING_AVERAGE,
    RESPONSE_BANDPASS,
    RESPONSE_BANDSTOP,
    RESPONSE_HIGHPASS,
    RESPONSE_LOWPASS,
    VIEW_MAGNITUDE,
    VIEW_PHASE,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.filters import apply_filter, design_filter, response_of
from signal_lab.generator import generate_sine
from signal_lab.parameters import CompositeParameters

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def _rms(samples: np.ndarray, skip: int = 150) -> float:
    values = np.asarray(samples, dtype=float)[skip:]
    return float(np.sqrt(np.mean(values * values)))


def _lowpass(filter_type: str) -> FilterParameters:
    return FilterParameters(
        filter_type=filter_type,
        response=RESPONSE_LOWPASS,
        cutoff_hz=20.0,
        fir_length=51,
        butterworth_order=4,
        moving_average_length=21,
    )


def test_bypass_leaves_the_signal_unchanged() -> None:
    source = generate_sine(1.25, 7.0, 0.3)
    output = apply_filter(source, FilterParameters(filter_type=FILTER_BYPASS))
    np.testing.assert_array_equal(output.samples, source.samples)
    result = evaluate_chain(CompositeParameters(), FilterParameters())
    np.testing.assert_allclose(result.output_record.samples, result.input_record.samples)


@pytest.mark.parametrize(
    "filter_type",
    [FILTER_MOVING_AVERAGE, FILTER_FIR, FILTER_BUTTERWORTH],
)
def test_lowpass_reduces_high_frequency_more_than_low_frequency(filter_type: str) -> None:
    low = generate_sine(1.0, 5.0, 0.0)
    high = generate_sine(1.0, 80.0, 0.0)
    params = _lowpass(filter_type)
    low_out = apply_filter(low, params)
    high_out = apply_filter(high, params)
    low_ratio = _rms(low_out.samples) / _rms(low.samples)
    high_ratio = _rms(high_out.samples) / _rms(high.samples)
    assert low_ratio > 0.6
    assert high_ratio < low_ratio
    assert high_ratio < 0.35


@pytest.mark.parametrize(
    "filter_type",
    [FILTER_BYPASS, FILTER_MOVING_AVERAGE, FILTER_FIR, FILTER_BUTTERWORTH],
)
def test_magnitude_and_phase_arrays_are_returned(filter_type: str) -> None:
    params = FilterParameters(filter_type=filter_type, response=RESPONSE_LOWPASS)
    frequencies, magnitude, phase = response_of(params)
    assert frequencies.shape == magnitude.shape == phase.shape
    assert frequencies.size > 8
    assert frequencies[0] == pytest.approx(0.0)
    assert frequencies[-1] == pytest.approx(500.0)
    assert np.all(np.isfinite(magnitude))
    assert np.all(np.isfinite(phase))
    designed = design_filter(params)
    assert designed.b.size >= 1
    assert designed.a.size >= 1


def test_moving_average_is_lowpass_only() -> None:
    params = FilterParameters(
        filter_type=FILTER_MOVING_AVERAGE,
        response=RESPONSE_HIGHPASS,
        moving_average_length=11,
    )
    params.clamp_all()
    assert params.response == RESPONSE_LOWPASS
    assert params.uses_response() is False
    assert params.uses_cutoff() is False


@pytest.mark.parametrize("response", [RESPONSE_HIGHPASS, RESPONSE_BANDPASS, RESPONSE_BANDSTOP])
@pytest.mark.parametrize("filter_type", [FILTER_FIR, FILTER_BUTTERWORTH])
def test_other_responses_return_finite_curves(filter_type: str, response: str) -> None:
    params = FilterParameters(
        filter_type=filter_type,
        response=response,
        cutoff_hz=40.0,
        band_low_hz=20.0,
        band_high_hz=80.0,
        fir_length=51,
        butterworth_order=4,
    )
    _frequencies, magnitude, phase = response_of(params)
    assert np.all(np.isfinite(magnitude))
    assert np.all(np.isfinite(phase))
    assert float(np.max(magnitude)) > 0.5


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


def test_lowpass_changes_output_and_shows_response_plots(window: MainWindow) -> None:
    window.set_generator(1.0, 40.0, 0.0)
    input_before = np.array(window.input_curve.yData, copy=True)
    output_before = np.array(window.curve.yData, copy=True)
    np.testing.assert_allclose(output_before, input_before, atol=1e-12)

    params = _lowpass(FILTER_BUTTERWORTH)
    window.filter_editor.apply_parameters(params)
    window.refresh()
    output_after = np.asarray(window.curve.yData)
    input_after = np.asarray(window.input_curve.yData)
    np.testing.assert_allclose(input_after, input_before, atol=1e-12)
    assert not np.allclose(output_after, input_after, atol=1e-3)
    assert _rms(output_after) < _rms(input_after)

    window.view_selector.setCurrentText(VIEW_MAGNITUDE)
    assert "Magnitude response" in window.plot_note.text()
    mag = np.asarray(window.magnitude_curve.yData)
    freq = np.asarray(window.magnitude_curve.xData)
    assert mag.size == freq.size
    assert float(np.interp(5.0, freq, mag)) > float(np.interp(80.0, freq, mag))

    window.view_selector.setCurrentText(VIEW_PHASE)
    assert "Phase response" in window.plot_note.text()
    phase = np.asarray(window.phase_curve.yData)
    assert phase.size == freq.size
    assert np.all(np.isfinite(phase))

    assert window.filter_editor.moving_average_length.slider.isEnabled() is False
    window.filter_editor.type_selector.setCurrentText(FILTER_MOVING_AVERAGE)
    assert window.filter_editor.response_selector.isEnabled() is False
    assert window.filter_editor.moving_average_length.slider.isEnabled() is True
