"""Main window: generator controls, pass-through chain, and analyzer views."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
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
    FOURIER_NOTE,
    FOURIER_UNAVAILABLE_NOTE,
    FREQUENCY_DEFAULT,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    FREQUENCY_NOTE,
    FREQUENCY_STEP,
    FS_HZ,
    GENERATOR_NOTE,
    N_SAMPLES,
    NOISE_NOTE,
    PHASE_DEFAULT,
    PHASE_DISPLAY_DECIMALS,
    PHASE_MAX,
    PHASE_MIN,
    PHASE_STEP,
    PLOT_NOTE,
    SEED_DEFAULT,
    SEED_MAX,
    SEED_MIN,
    VIEW_FOURIER,
    VIEW_FREQUENCY,
    VIEW_TIME,
    WAVEFORM_DEFAULT,
    WAVEFORM_NOISE,
    WAVEFORMS,
    Y_MARGIN_FRACTION,
    ZERO_AMPLITUDE_Y_MAX,
    ZERO_AMPLITUDE_Y_MIN,
)
from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.parameters import GeneratorParameters, apply_numeric_input, clamp
from signal_lab.spectrum import single_sided_spectrum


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

        self.waveform_selector = QComboBox()
        self.waveform_selector.addItems(list(WAVEFORMS))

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
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(SEED_MIN, SEED_MAX)
        self.seed_spin.setValue(SEED_DEFAULT)
        self.seed_label = QLabel("Seed")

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

        self.frequency_plot = pg.PlotWidget()
        self.frequency_plot.setTitle("Frequency domain")
        self.frequency_plot.setLabel("bottom", "Frequency (Hz)")
        self.frequency_plot.setLabel("left", "Magnitude")
        self.frequency_plot.getAxis("left").enableAutoSIPrefix(False)
        self.frequency_plot.showGrid(x=True, y=True, alpha=0.3)
        self.frequency_plot.setXRange(0.0, FS_HZ / 2.0, padding=0)
        self.spectrum_curve = self.frequency_plot.plot(pen=pg.mkPen(color="#d62728", width=2))

        self.fourier_plot = pg.PlotWidget()
        self.fourier_plot.setTitle("Fourier series")
        self.fourier_plot.setLabel("bottom", "Frequency (Hz)")
        self.fourier_plot.setLabel("left", "Harmonic amplitude")
        self.fourier_plot.getAxis("left").enableAutoSIPrefix(False)
        self.fourier_plot.showGrid(x=True, y=True, alpha=0.3)
        self.fourier_stems = self.fourier_plot.plot(
            pen=None,
            symbol="o",
            symbolSize=9,
            symbolBrush="#2ca02c",
        )
        self._fourier_lines: list[pg.PlotDataItem] = []

        self.view_stack = QStackedWidget()
        self.view_stack.addWidget(self.plot)
        self.view_stack.addWidget(self.frequency_plot)
        self.view_stack.addWidget(self.fourier_plot)

        self.view_selector = QComboBox()
        self.view_selector.addItems([VIEW_TIME, VIEW_FREQUENCY, VIEW_FOURIER])

        self.reset_button = QPushButton("Reset")

        self._build_layout()
        self._connect_controls()
        self.refresh()

    def _build_layout(self) -> None:
        generator_box = QGroupBox("Generator")
        generator_form = QFormLayout()
        generator_form.addRow("Waveform", self.waveform_selector)
        for row in (self.amplitude, self.frequency, self.phase):
            controls = QHBoxLayout()
            controls.addWidget(row.slider, stretch=3)
            controls.addWidget(row.spin, stretch=1)
            generator_form.addRow(row.label, controls)
        generator_form.addRow(self.seed_label, self.seed_spin)
        generator_layout = QVBoxLayout()
        generator_layout.addLayout(generator_form)
        generator_layout.addWidget(self.generator_note)
        generator_box.setLayout(generator_layout)

        distortion_box = QGroupBox("Distortion")
        distortion_layout = QVBoxLayout()
        distortion_layout.addWidget(QLabel("Pass-through: y[n] = x[n]. No distortion in this stage."))
        distortion_box.setLayout(distortion_layout)

        analyzer_box = QGroupBox("Analyzer")
        analyzer_layout = QVBoxLayout()
        analyzer_layout.addWidget(QLabel("View"))
        analyzer_layout.addWidget(self.view_selector)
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
        right.addWidget(self.view_stack, stretch=1)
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
        self.view_selector.currentIndexChanged.connect(self._on_view_changed)
        self.waveform_selector.currentTextChanged.connect(self._on_waveform_changed)
        self.seed_spin.valueChanged.connect(self._on_seed_changed)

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

    def _on_waveform_changed(self, waveform: str) -> None:
        self.params.waveform = waveform
        self._update_generator_controls()
        self.refresh()

    def _on_seed_changed(self, seed: int) -> None:
        self.params.seed = seed
        self.refresh()

    def _update_generator_controls(self) -> None:
        noise = self.params.waveform == WAVEFORM_NOISE
        self.frequency.slider.setEnabled(not noise)
        self.frequency.spin.setEnabled(not noise)
        self.phase.slider.setEnabled(not noise)
        self.phase.spin.setEnabled(not noise)
        self.seed_spin.setEnabled(noise)
        self.seed_label.setEnabled(noise)
        self.seed_spin.setVisible(noise)
        self.seed_label.setVisible(noise)

    def _sync_params_from_rows(self) -> None:
        self.params.waveform = self.waveform_selector.currentText()
        self.params.amplitude = self.amplitude.value()
        self.params.frequency = self.frequency.value()
        self.params.phase = self.phase.value()
        self.params.seed = int(self.seed_spin.value())

    def reset(self) -> None:
        self.params.reset()
        self.waveform_selector.blockSignals(True)
        self.waveform_selector.setCurrentText(WAVEFORM_DEFAULT)
        self.waveform_selector.blockSignals(False)
        self.amplitude.set_value(AMPLITUDE_DEFAULT, emit=False)
        self.frequency.set_value(FREQUENCY_DEFAULT, emit=False)
        self.phase.set_value(PHASE_DEFAULT, emit=False)
        self.seed_spin.blockSignals(True)
        self.seed_spin.setValue(SEED_DEFAULT)
        self.seed_spin.blockSignals(False)
        self._update_generator_controls()
        self.refresh()

    def _on_view_changed(self, index: int) -> None:
        self.view_stack.setCurrentIndex(index)
        self._update_view_note()

    def _update_view_note(self) -> None:
        view = self.view_selector.currentText()
        if view == VIEW_FREQUENCY:
            self.plot_note.setText(FREQUENCY_NOTE)
        elif view == VIEW_FOURIER:
            if self.params.is_periodic:
                self.plot_note.setText(FOURIER_NOTE)
            else:
                self.plot_note.setText(FOURIER_UNAVAILABLE_NOTE)
        else:
            self.plot_note.setText(PLOT_NOTE)

    def refresh(self) -> None:
        self._sync_params_from_rows()
        record = run_chain(self.params)
        self.curve.setData(record.t, record.samples)
        self._update_axes(record.samples)
        self._update_frequency_view(record)
        self._update_fourier_view(record)
        note = NOISE_NOTE if self.params.waveform == WAVEFORM_NOISE else GENERATOR_NOTE
        self.generator_note.setText(f"{note} {self.params.live_clause()}")
        self._update_generator_controls()
        self._update_view_note()

    def _update_frequency_view(self, record) -> None:
        frequencies, magnitude = single_sided_spectrum(record)
        self.spectrum_curve.setData(frequencies, magnitude)
        self.frequency_plot.setXRange(0.0, record.fs / 2.0, padding=0)
        peak = float(np.max(magnitude)) if magnitude.size else 0.0
        if peak <= 0.0:
            self.frequency_plot.setYRange(0.0, 1.0, padding=0)
            return
        self.frequency_plot.setYRange(0.0, peak * (1.0 + Y_MARGIN_FRACTION), padding=0)

    def _update_fourier_view(self, record) -> None:
        for line in self._fourier_lines:
            self.fourier_plot.removeItem(line)
        self._fourier_lines.clear()

        if not self.params.is_periodic:
            self.fourier_stems.setData([], [])
            self.fourier_plot.setXRange(0.0, 10.0, padding=0)
            self.fourier_plot.setYRange(0.0, 1.0, padding=0)
            return

        frequencies, amplitudes = harmonic_amplitudes(record, self.params.frequency)
        self.fourier_stems.setData(frequencies, amplitudes)
        for frequency, amplitude in zip(frequencies, amplitudes, strict=True):
            line = self.fourier_plot.plot(
                [frequency, frequency],
                [0.0, amplitude],
                pen=pg.mkPen(color="#2ca02c", width=2),
            )
            self._fourier_lines.append(line)

        right = float(frequencies[-1]) if frequencies.size else 10.0
        self.fourier_plot.setXRange(0.0, max(right * 1.1, 1.0), padding=0)
        peak = float(np.max(amplitudes)) if amplitudes.size else 0.0
        if peak <= 0.0:
            self.fourier_plot.setYRange(0.0, 1.0, padding=0)
            return
        self.fourier_plot.setYRange(0.0, peak * (1.0 + Y_MARGIN_FRACTION), padding=0)

    def _update_axes(self, samples: np.ndarray) -> None:
        self.plot.setXRange(0.0, DURATION_S, padding=0)
        if self.params.amplitude == 0.0 or np.allclose(samples, 0.0):
            self.plot.setYRange(ZERO_AMPLITUDE_Y_MIN, ZERO_AMPLITUDE_Y_MAX, padding=0)
            return
        peak = float(np.max(np.abs(samples)))
        margin = max(Y_MARGIN_FRACTION * peak, 0.05)
        self.plot.setYRange(-peak - margin, peak + margin, padding=0)

    def set_generator(
        self,
        amplitude: float,
        frequency: float,
        phase: float,
        waveform: str | None = None,
        seed: int | None = None,
    ) -> None:
        """Test helper: apply clamped generator values and redraw."""
        if waveform is not None:
            self.waveform_selector.blockSignals(True)
            self.waveform_selector.setCurrentText(waveform)
            self.waveform_selector.blockSignals(False)
        self.amplitude.set_value(amplitude, emit=False)
        self.frequency.set_value(frequency, emit=False)
        self.phase.set_value(phase, emit=False)
        if seed is not None:
            self.seed_spin.blockSignals(True)
            self.seed_spin.setValue(seed)
            self.seed_spin.blockSignals(False)
        self._sync_params_from_rows()
        self.refresh()
