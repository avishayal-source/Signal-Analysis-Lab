"""Continuation of generated signals outside the launch window."""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.chain import evaluate_chain
from signal_lab.constants import WAVEFORM_NOISE
from signal_lab.generator import generate_from_parameters, generate_noise, generate_sine
from signal_lab.parameters import CompositeParameters, GeneratorParameters
from signal_lab.timebase import times_covering

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def test_sine_outside_launch_window_matches_formula() -> None:
    times = times_covering(-0.4, 1.6)
    record = generate_sine(1.0, 5.0, 0.0, times=times)
    expected = np.sin(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(record.samples, expected, atol=1e-12)
    assert times[0] < 0.0
    assert times[-1] > 1.0
    left = generate_sine(1.0, 5.0, 0.0, times=times_covering(-1.0, -0.5))
    right = generate_sine(1.0, 5.0, 0.0, times=times_covering(1.5, 2.0))
    np.testing.assert_allclose(
        left.samples, np.sin(2.0 * np.pi * 5.0 * left.t), atol=1e-12
    )
    np.testing.assert_allclose(
        right.samples, np.sin(2.0 * np.pi * 5.0 * right.t), atol=1e-12
    )


def test_noise_repeats_when_returning_to_the_same_times() -> None:
    first = generate_noise(1.0, 7, times=times_covering(1.2, 1.5))
    second = generate_noise(1.0, 7, times=times_covering(1.2, 1.5))
    np.testing.assert_array_equal(first.samples, second.samples)
    earlier = generate_noise(1.0, 7, times=times_covering(-0.3, 0.0))
    again = generate_noise(1.0, 7, times=times_covering(-0.3, 0.0))
    np.testing.assert_array_equal(earlier.samples, again.samples)


def test_chain_sine_continues_outside_zero_to_one() -> None:
    composite = CompositeParameters()
    times = times_covering(2.0, 2.4)
    result = evaluate_chain(composite, times=times)
    expected = np.sin(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(result.output_record.samples, expected, atol=1e-12)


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


def test_changing_visible_time_range_redraws_continued_sine(window: MainWindow) -> None:
    assert window.curve.xData[0] == pytest.approx(0.0)
    assert window.curve.xData[-1] == pytest.approx(0.999)

    window.set_time_range(1.5, 2.5)
    times = np.asarray(window.curve.xData)
    samples = np.asarray(window.curve.yData)
    assert times[0] == pytest.approx(1.5)
    assert times[-1] == pytest.approx(2.499)
    assert times.size == 1000
    expected = np.sin(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(samples, expected, atol=1e-12)

    window.set_time_range(-0.5, 0.5)
    times = np.asarray(window.curve.xData)
    samples = np.asarray(window.curve.yData)
    assert times[0] == pytest.approx(-0.5)
    assert times[-1] < 0.5
    expected = np.sin(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(samples, expected, atol=1e-12)

    window.reset()
    assert window.curve.xData[0] == pytest.approx(0.0)
    assert window.curve.xData[-1] == pytest.approx(0.999)
    view = window.visible_time_range()
    assert view[0] == pytest.approx(0.0)
    assert view[1] == pytest.approx(1.0)


def test_cursors_still_read_after_scrolling(window: MainWindow) -> None:
    window.set_time_range(1.5, 2.5)
    window.time_cursor_a.setValue(1.70)
    window.time_cursor_b.setValue(1.90)
    text = window.time_cursor_readout.text()
    assert "1.700 s" in text
    assert "1.900 s" in text
    expected = float(np.sin(2.0 * np.pi * 5.0 * 1.70))
    assert f"{expected:.4f}" in text or "amplitude" in text


def test_noise_window_redraw_is_deterministic(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, 0.0, waveform=WAVEFORM_NOISE, seed=4)
    window.set_time_range(1.0, 1.3)
    first = np.array(window.curve.yData, copy=True)
    window.set_time_range(-0.2, 0.2)
    window.set_time_range(1.0, 1.3)
    np.testing.assert_array_equal(window.curve.yData, first)
    params = GeneratorParameters(waveform=WAVEFORM_NOISE, amplitude=1.0, seed=4)
    expected = generate_from_parameters(params, times=np.asarray(window.curve.xData))
    np.testing.assert_allclose(window.input_curve.yData, expected.samples, atol=1e-12)
