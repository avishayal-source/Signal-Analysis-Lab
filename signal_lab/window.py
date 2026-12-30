"""Main window: generator controls, pass-through chain, and time-domain plot."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from signal_lab.chain import run_chain
from signal_lab.constants import (
    AMPLITUDE_DEFAULT,
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    AMPLITUDE_STEP,
    APP_TITLE,
    DISPLAY_DECIMALS,
    DURATION_S,
    FREQUENCY_DEFAULT,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    FREQUENCY_STEP,
    FS_HZ,
    GENERATOR_NOTE,
    N_SAMPLES,
    PHASE_DEFAULT,
    PHASE_DISPLAY_DECIMALS,
    PHASE_MAX,
    PHASE_MIN,
    PHASE_STEP,
    PLOT_NOTE,
    Y_MARGIN_FRACTION,
    ZERO_AMPLITUDE_Y_MAX,
    ZERO_AMPLITUDE_Y_MIN,
)
from signal_lab.parameters import GeneratorParameters, apply_numeric_input, clamp


def _slider_ticks(minimum: float, maximum: float, step: float) -> int:
    return int(round((maximum - minimum) / step))


class ParameterRow:
    """Slider and numeric field kept in sync for one generator parameter."""

    def __init__(
        self,
        label: str,
        minimum: float,
        maximum: float,
        step: float,
        default: float,
        decimals: int,
        suffix: str = "",
    ) -> None:
        self.minimum = minimum
        self.maximum = maximum
        self.step = step
        self.previous = default

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(_slider_ticks(minimum, maximum, step))
        self.slider.setSingleStep(1)
        self.slider.setPageStep(max(1, _slider_ticks(minimum, maximum, step) // 20))

        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(decimals)
        self.spin.setRange(minimum, maximum)
        self.spin.setSingleStep(step)
        self.spin.setKeyboardTracking(False)
        if suffix:
            self.spin.setSuffix(suffix)

        self.label = QLabel(label)
        self.set_value(default, emit=False)

    def slider_to_value(self, tick: int) -> float:
        maximum_tick = self.slider.maximum()
        if tick <= 0:
            return self.minimum
        if tick >= maximum_tick:
            return self.maximum
        span = self.maximum - self.minimum
        raw = self.minimum + (tick / maximum_tick) * span
        snapped = self.minimum + round((raw - self.minimum) / self.step) * self.step
        return clamp(snapped, self.minimum, self.maximum)

    def value_to_slider(self, value: float) -> int:
        clamped = clamp(value, self.minimum, self.maximum)
        span = self.maximum - self.minimum
        if span == 0:
            return 0
        tick = int(round((clamped - self.minimum) / span * self.slider.maximum()))
        return max(0, min(self.slider.maximum(), tick))

    def value(self) -> float:
        return self.previous

    def set_value(self, value: float, emit: bool = True) -> None:
        clamped = clamp(value, self.minimum, self.maximum)
        self.previous = clamped
        self.slider.blockSignals(True)
        self.spin.blockSignals(True)
        self.slider.setValue(self.value_to_slider(clamped))
        self.spin.setValue(clamped)
        self.slider.blockSignals(False)
        self.spin.blockSignals(False)
        if emit:
            self.previous = clamped


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1100, 640)

        self.params = GeneratorParameters()

        self.amplitude = ParameterRow(
            "Amplitude",
            AMPLITUDE_MIN,
            AMPLITUDE_MAX,
            AMPLITUDE_STEP,
            AMPLITUDE_DEFAULT,
            DISPLAY_DECIMALS,
        )
        self.frequency = ParameterRow(
            "Frequency",
            FREQUENCY_MIN,
            FREQUENCY_MAX,
            FREQUENCY_STEP,
            FREQUENCY_DEFAULT,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.phase = ParameterRow(
            "Phase",
            PHASE_MIN,
            PHASE_MAX,
            PHASE_STEP,
            PHASE_DEFAULT,
            PHASE_DISPLAY_DECIMALS,
            suffix=" rad",
        )

        self.generator_note = QLabel()
        self.generator_note.setWordWrap(True)
        self.plot_note = QLabel(PLOT_NOTE)
        self.plot_note.setWordWrap(True)

        self.plot = pg.PlotWidget()
        self.plot.setTitle("Time domain")
        self.plot.setLabel("bottom", "Time (s)")
        self.plot.setLabel("left", "Amplitude")
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setXRange(0.0, DURATION_S, padding=0)
        self.curve = self.plot.plot(pen=pg.mkPen(color="#1f77b4", width=2))

        self.reset_button = QPushButton("Reset")

        self._build_layout()
        self._connect_controls()
        self.refresh()

    def _build_layout(self) -> None:
        generator_box = QGroupBox("Generator")
        generator_form = QFormLayout()
        for row in (self.amplitude, self.frequency, self.phase):
            controls = QHBoxLayout()
            controls.addWidget(row.slider, stretch=3)
            controls.addWidget(row.spin, stretch=1)
            generator_form.addRow(row.label, controls)
        generator_layout = QVBoxLayout()
        generator_layout.addLayout(generator_form)
        generator_layout.addWidget(self.generator_note)
        generator_box.setLayout(generator_layout)

        distortion_box = QGroupBox("Distortion")
        distortion_layout = QVBoxLayout()
        distortion_layout.addWidget(QLabel("Pass-through: y[n] = x[n]. No distortion in step 1."))
        distortion_box.setLayout(distortion_layout)

        analyzer_box = QGroupBox("Analyzer")
        analyzer_layout = QVBoxLayout()
        analyzer_layout.addWidget(QLabel("View: Time domain"))
        analyzer_box.setLayout(analyzer_layout)

        sampling_box = QGroupBox("Sampling")
        sampling_form = QFormLayout()
        sampling_form.addRow("Sample rate", QLabel(f"{FS_HZ:.0f} Hz"))
        sampling_form.addRow("Duration", QLabel(f"{DURATION_S:.1f} s"))
        sampling_form.addRow("Samples", QLabel(str(N_SAMPLES)))
        sampling_box.setLayout(sampling_form)

        left = QVBoxLayout()
        left.addWidget(generator_box)
        left.addWidget(distortion_box)
        left.addWidget(analyzer_box)
        left.addWidget(sampling_box)
        left.addWidget(self.reset_button)
        left.addStretch(1)

        right = QVBoxLayout()
        right.addWidget(self.plot, stretch=1)
        right.addWidget(self.plot_note)

        root = QHBoxLayout()
        left_widget = QWidget()
        left_widget.setLayout(left)
        left_widget.setMinimumWidth(360)
        right_widget = QWidget()
        right_widget.setLayout(right)
        root.addWidget(left_widget)
        root.addWidget(right_widget, stretch=1)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

    def _connect_controls(self) -> None:
        self.amplitude.slider.valueChanged.connect(
            lambda tick: self._on_slider(self.amplitude, tick)
        )
        self.frequency.slider.valueChanged.connect(
            lambda tick: self._on_slider(self.frequency, tick)
        )
        self.phase.slider.valueChanged.connect(lambda tick: self._on_slider(self.phase, tick))

        self.amplitude.spin.editingFinished.connect(lambda: self._on_spin_committed(self.amplitude))
        self.frequency.spin.editingFinished.connect(lambda: self._on_spin_committed(self.frequency))
        self.phase.spin.editingFinished.connect(lambda: self._on_spin_committed(self.phase))

        self.reset_button.clicked.connect(self.reset)

    def _on_slider(self, row: ParameterRow, tick: int) -> None:
        row.set_value(row.slider_to_value(tick), emit=False)
        self._sync_params_from_rows()
        self.refresh()

    def _on_spin_committed(self, row: ParameterRow) -> None:
        # Keyboard tracking is off, so this fires on Enter or focus loss.
        # QDoubleSpinBox already rejects non-numeric text and restores the last
        # valid displayed value; values outside the range are clamped here as a
        # second line of defense, matching the spec.
        text = row.spin.cleanText()
        accepted = apply_numeric_input(text, row.previous, row.minimum, row.maximum)
        row.set_value(accepted, emit=False)
        self._sync_params_from_rows()
        self.refresh()

    def _sync_params_from_rows(self) -> None:
        self.params.amplitude = self.amplitude.value()
        self.params.frequency = self.frequency.value()
        self.params.phase = self.phase.value()

    def reset(self) -> None:
        self.params.reset()
        self.amplitude.set_value(AMPLITUDE_DEFAULT, emit=False)
        self.frequency.set_value(FREQUENCY_DEFAULT, emit=False)
        self.phase.set_value(PHASE_DEFAULT, emit=False)
        self.refresh()

    def refresh(self) -> None:
        record = run_chain(self.params)
        self.curve.setData(record.t, record.samples)
        self._update_axes(record.samples)
        self.generator_note.setText(f"{GENERATOR_NOTE} {self.params.live_clause()}")

    def _update_axes(self, samples: np.ndarray) -> None:
        self.plot.setXRange(0.0, DURATION_S, padding=0)
        if self.params.amplitude == 0.0 or np.allclose(samples, 0.0):
            self.plot.setYRange(ZERO_AMPLITUDE_Y_MIN, ZERO_AMPLITUDE_Y_MAX, padding=0)
            return
        peak = float(np.max(np.abs(samples)))
        margin = max(Y_MARGIN_FRACTION * peak, 0.05)
        self.plot.setYRange(-peak - margin, peak + margin, padding=0)

    def set_generator(self, amplitude: float, frequency: float, phase: float) -> None:
        """Test helper: apply clamped generator values and redraw."""
        self.amplitude.set_value(amplitude, emit=False)
        self.frequency.set_value(frequency, emit=False)
        self.phase.set_value(phase, emit=False)
        self._sync_params_from_rows()
        self.refresh()
