"""Offscreen GUI checks for measurement labels and cursor readouts."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.constants import VIEW_FREQUENCY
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


def test_measurement_labels_update_with_the_generator(window: MainWindow) -> None:
    assert window.time_measurement_values["rms"].text() != "—"
    first_rms = float(window.time_measurement_values["rms"].text())
    first_energy = float(window.time_measurement_values["energy"].text())
    assert first_rms == pytest.approx(0.7071, abs=0.01)
    assert "5.000 Hz" in window.frequency_measurement_values["dominant_frequency"].text()
    assert window.frequency_measurement_values["thd"].text() != "not applicable"

    window.set_generator(2.0, 5.0, 0.0)
    second_rms = float(window.time_measurement_values["rms"].text())
    second_energy = float(window.time_measurement_values["energy"].text())
    assert second_rms > first_rms
    assert second_energy > first_energy
    assert window.time_measurement_values["crest_factor"].text() != "undefined"


def test_zero_amplitude_shows_undefined_crest_and_inapplicable_thd(window: MainWindow) -> None:
    window.set_generator(0.0, 5.0, 0.0)
    assert window.time_measurement_values["crest_factor"].text() == "undefined"
    assert window.frequency_measurement_values["dominant_frequency"].text() == "not applicable"
    # One enabled periodic source still supplies a fundamental, but A1 is 0.
    assert "f0 = 5.000 Hz" in window.frequency_measurement_values["harmonic_amplitudes"].text()
    assert window.frequency_measurement_values["thd"].text() == "not applicable"


def test_cursor_readouts_exist_and_follow_cursor_moves(window: MainWindow) -> None:
    assert window.time_cursor_a is not None
    assert window.time_cursor_b is not None
    assert window.frequency_cursor_a is not None
    assert window.frequency_cursor_b is not None
    assert "Cursor A" in window.time_cursor_readout.text()
    assert "Delta" in window.time_cursor_readout.text()
    assert "Cursor A" in window.frequency_cursor_readout.text()
    assert "Δf" in window.frequency_cursor_readout.text()

    first_time = window.time_cursor_readout.text()
    window.time_cursor_a.setValue(0.25)
    window.time_cursor_b.setValue(0.50)
    moved_time = window.time_cursor_readout.text()
    assert moved_time != first_time
    assert "0.250 s" in moved_time
    assert "0.500 s" in moved_time

    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    first_frequency = window.frequency_cursor_readout.text()
    window.frequency_cursor_a.setValue(12.0)
    window.frequency_cursor_b.setValue(80.0)
    moved_frequency = window.frequency_cursor_readout.text()
    assert moved_frequency != first_frequency
    assert "12.000 Hz" in moved_frequency
    assert "80.000 Hz" in moved_frequency
