"""Controls for one independent generator source."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from signal_lab.constants import (
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    AMPLITUDE_STEP,
    CENTER_MAX,
    CENTER_MIN,
    CENTER_STEP,
    DECAY_MAX,
    DECAY_MIN,
    DECAY_STEP,
    DISPLAY_DECIMALS,
    DUTY_MAX,
    DUTY_MIN,
    DUTY_STEP,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    FREQUENCY_STEP,
    PHASE_DISPLAY_DECIMALS,
    PHASE_MAX,
    PHASE_MIN,
    PHASE_STEP,
    SEED_MAX,
    SEED_MIN,
    SOURCE_COLORS,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
    WAVEFORM_PULSE,
    WAVEFORMS,
    WIDTH_MAX,
    WIDTH_MIN,
    WIDTH_STEP,
)
from signal_lab.parameter_row import ParameterRow
from signal_lab.parameters import GeneratorParameters, apply_numeric_input


def _row_widget(row: ParameterRow) -> QWidget:
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(row.slider, stretch=3)
    layout.addWidget(row.spin, stretch=1)
    return holder


class SourceEditor(QGroupBox):
    """Enable control and live parameters for one source."""

    changed = Signal()

    def __init__(self, index: int, params: GeneratorParameters, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.index = index
        color = SOURCE_COLORS[index % len(SOURCE_COLORS)]
        self.setTitle(f"Source {index + 1}")
        self.setStyleSheet(f"QGroupBox {{ font-weight: bold; }} QGroupBox::title {{ color: {color}; }}")

        self.enable_box = QCheckBox("Enabled")
        self.enable_box.setChecked(params.enabled)

        self.waveform_selector = QComboBox()
        self.waveform_selector.addItems(list(WAVEFORMS))
        self.waveform_selector.setCurrentText(params.waveform)

        self.amplitude = ParameterRow(
            "Amplitude",
            AMPLITUDE_MIN,
            AMPLITUDE_MAX,
            AMPLITUDE_STEP,
            params.amplitude,
            DISPLAY_DECIMALS,
        )
        self.frequency = ParameterRow(
            "Frequency",
            FREQUENCY_MIN,
            FREQUENCY_MAX,
            FREQUENCY_STEP,
            params.frequency,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.phase = ParameterRow(
            "Phase",
            PHASE_MIN,
            PHASE_MAX,
            PHASE_STEP,
            params.phase,
            PHASE_DISPLAY_DECIMALS,
            suffix=" rad",
        )
        self.end_frequency = ParameterRow(
            "End frequency",
            FREQUENCY_MIN,
            FREQUENCY_MAX,
            FREQUENCY_STEP,
            params.end_frequency,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.duty = ParameterRow(
            "Duty cycle",
            DUTY_MIN,
            DUTY_MAX,
            DUTY_STEP,
            params.duty,
            DISPLAY_DECIMALS,
        )
        self.decay = ParameterRow(
            "Decay",
            DECAY_MIN,
            DECAY_MAX,
            DECAY_STEP,
            params.decay,
            DISPLAY_DECIMALS,
            suffix=" 1/s",
        )
        self.center = ParameterRow(
            "Center",
            CENTER_MIN,
            CENTER_MAX,
            CENTER_STEP,
            params.center,
            DISPLAY_DECIMALS,
            suffix=" s",
        )
        self.width = ParameterRow(
            "Width",
            WIDTH_MIN,
            WIDTH_MAX,
            WIDTH_STEP,
            params.width,
            DISPLAY_DECIMALS,
            suffix=" s",
        )
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(SEED_MIN, SEED_MAX)
        self.seed_spin.setValue(params.seed)
        self.seed_label = QLabel("Seed")

        form = QFormLayout()
        self.form = form
        form.addRow(self.enable_box)
        self.waveform_label = QLabel("Waveform")
        form.addRow(self.waveform_label, self.waveform_selector)
        self._rows = {
            "amplitude": (self.amplitude, _row_widget(self.amplitude)),
            "frequency": (self.frequency, _row_widget(self.frequency)),
            "end_frequency": (self.end_frequency, _row_widget(self.end_frequency)),
            "phase": (self.phase, _row_widget(self.phase)),
            "duty": (self.duty, _row_widget(self.duty)),
            "decay": (self.decay, _row_widget(self.decay)),
            "center": (self.center, _row_widget(self.center)),
            "width": (self.width, _row_widget(self.width)),
        }
        for name, (row, widget) in self._rows.items():
            form.addRow(row.label, widget)
            setattr(self, f"_{name}_widget", widget)
        form.addRow(self.seed_label, self.seed_spin)

        layout = QVBoxLayout()
        layout.addLayout(form)
        self.setLayout(layout)

        self.enable_box.toggled.connect(self._on_enabled_changed)
        self.waveform_selector.currentTextChanged.connect(self._on_waveform_changed)
        self.seed_spin.valueChanged.connect(self._emit_changed)
        for row, _widget in self._rows.values():
            row.slider.valueChanged.connect(lambda tick, current=row: self._on_slider(current, tick))
            row.spin.editingFinished.connect(lambda current=row: self._on_spin_committed(current))

        self.update_visible_controls()

    def _emit_changed(self, *_args: object) -> None:
        self.changed.emit()

    def _on_enabled_changed(self, _enabled: bool) -> None:
        self.update_visible_controls()
        self.changed.emit()

    def _on_waveform_changed(self, _waveform: str) -> None:
        self.update_visible_controls()
        self.changed.emit()

    def _on_slider(self, row: ParameterRow, tick: int) -> None:
        row.set_value(row.slider_to_value(tick), emit=False)
        self.changed.emit()

    def _on_spin_committed(self, row: ParameterRow) -> None:
        text = row.spin.cleanText()
        accepted = apply_numeric_input(text, row.previous, row.minimum, row.maximum)
        row.set_value(accepted, emit=False)
        self.changed.emit()

    def update_visible_controls(self) -> None:
        waveform = self.waveform_selector.currentText()
        enabled = self.enable_box.isChecked()
        noise = waveform == WAVEFORM_NOISE
        chirp = waveform == WAVEFORM_CHIRP
        pulse = waveform == WAVEFORM_PULSE
        decay = waveform == WAVEFORM_DECAY
        gaussian = waveform == WAVEFORM_GAUSSIAN
        damped = waveform == WAVEFORM_DAMPED
        show_frequency = enabled and not noise and not decay and not gaussian
        show_phase = show_frequency

        self.waveform_selector.setVisible(enabled)
        self.waveform_label.setVisible(enabled)
        self._set_row_visible("amplitude", enabled)
        self._set_row_visible("frequency", show_frequency)
        self._set_row_visible("phase", show_phase)
        self._set_row_visible("end_frequency", enabled and chirp)
        self._set_row_visible("duty", enabled and pulse)
        self._set_row_visible("decay", enabled and (decay or damped))
        self._set_row_visible("center", enabled and gaussian)
        self._set_row_visible("width", enabled and gaussian)
        self.seed_spin.setVisible(enabled and noise)
        self.seed_label.setVisible(enabled and noise)
        self.seed_spin.setEnabled(enabled and noise)

        if chirp:
            self.frequency.label.setText("Start frequency")
        elif pulse:
            self.frequency.label.setText("Repeat rate")
        else:
            self.frequency.label.setText("Frequency")

    def _set_row_visible(self, name: str, visible: bool) -> None:
        row, widget = self._rows[name]
        row.label.setVisible(visible)
        widget.setVisible(visible)
        row.slider.setEnabled(visible)
        row.spin.setEnabled(visible)

    def read_parameters(self) -> GeneratorParameters:
        params = GeneratorParameters(
            waveform=self.waveform_selector.currentText(),
            amplitude=self.amplitude.value(),
            frequency=self.frequency.value(),
            phase=self.phase.value(),
            seed=int(self.seed_spin.value()),
            enabled=self.enable_box.isChecked(),
            end_frequency=self.end_frequency.value(),
            duty=self.duty.value(),
            decay=self.decay.value(),
            center=self.center.value(),
            width=self.width.value(),
        )
        params.clamp_all()
        return params

    def apply_parameters(self, params: GeneratorParameters) -> None:
        self.enable_box.blockSignals(True)
        self.waveform_selector.blockSignals(True)
        self.seed_spin.blockSignals(True)
        self.enable_box.setChecked(params.enabled)
        self.waveform_selector.setCurrentText(params.waveform)
        self.amplitude.set_value(params.amplitude, emit=False)
        self.frequency.set_value(params.frequency, emit=False)
        self.phase.set_value(params.phase, emit=False)
        self.end_frequency.set_value(params.end_frequency, emit=False)
        self.duty.set_value(params.duty, emit=False)
        self.decay.set_value(params.decay, emit=False)
        self.center.set_value(params.center, emit=False)
        self.width.set_value(params.width, emit=False)
        self.seed_spin.setValue(params.seed)
        self.enable_box.blockSignals(False)
        self.waveform_selector.blockSignals(False)
        self.seed_spin.blockSignals(False)
        self.update_visible_controls()

