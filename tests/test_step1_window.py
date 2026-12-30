"""Offscreen GUI checks for live controls, clamp, and reset."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.constants import AMPLITUDE_MAX, FREQUENCY_MIN, PHASE_MAX
from signal_lab.window import MainWindow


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


def test_window_title_and_default_sine(window: MainWindow) -> None:
    assert window.windowTitle() == "Signal Analysis Lab"
    samples = window.curve.yData
    times = window.curve.xData
    assert samples is not None and times is not None
    assert len(samples) == 1000
    expected = np.sin(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(samples, expected, atol=1e-12)
    assert "sampled signal" in window.plot_note.text()
    assert "amplitude, frequency, and phase" in window.generator_note.text()


def test_amplitude_zero_flat_line(window: MainWindow) -> None:
    window.set_generator(0.0, 5.0, 0.0)
    np.testing.assert_allclose(window.curve.yData, 0.0, atol=0.0)


def test_phase_pi_over_two_redraws_cosine(window: MainWindow) -> None:
    window.set_generator(1.0, 5.0, math.pi / 2.0)
    times = window.curve.xData
    expected = np.cos(2.0 * np.pi * 5.0 * times)
    np.testing.assert_allclose(window.curve.yData, expected, atol=1e-12)


def test_controls_clamp_out_of_range_values(window: MainWindow) -> None:
    window.set_generator(12.0, 0.1, 9.0)
    assert window.params.amplitude == AMPLITUDE_MAX
    assert window.params.frequency == FREQUENCY_MIN
    assert window.params.phase == PHASE_MAX
    assert window.amplitude.spin.value() == pytest.approx(AMPLITUDE_MAX)
    assert window.frequency.spin.value() == pytest.approx(FREQUENCY_MIN)


def test_reset_restores_defaults(window: MainWindow) -> None:
    window.set_generator(2.5, 12.0, 1.0)
    window.reset()
    assert window.params.amplitude == 1.0
    assert window.params.frequency == 5.0
    assert window.params.phase == 0.0
    expected = np.sin(2.0 * np.pi * 5.0 * window.curve.xData)
    np.testing.assert_allclose(window.curve.yData, expected, atol=1e-12)
