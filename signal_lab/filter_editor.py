"""Controls for the filter stage that replaced the pass-through distortion block."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from signal_lab.constants import (
    BUTTERWORTH_ORDER_MAX,
    BUTTERWORTH_ORDER_MIN,
    BUTTERWORTH_ORDER_STEP,
    BYPASS_NOTE,
    CUTOFF_MAX,
    CUTOFF_MIN,
    CUTOFF_STEP,
    DISPLAY_DECIMALS,
    FILTER_BUTTERWORTH,
    FILTER_BYPASS,
    FILTER_FIR,
    FILTER_MOVING_AVERAGE,
    FILTER_NOTE,
    FILTER_TYPES,
    FIR_LENGTH_MAX,
    FIR_LENGTH_MIN,
    FIR_LENGTH_STEP,
    FIR_WINDOWS,
    MOVING_AVERAGE_LENGTH_MAX,
    MOVING_AVERAGE_LENGTH_MIN,
    MOVING_AVERAGE_LENGTH_STEP,
    MOVING_AVERAGE_NOTE,
    RESPONSE_LOWPASS,
    RESPONSE_TYPES,
    RESPONSE_UNAVAILABLE_NOTE,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.parameter_row import ParameterRow
from signal_lab.parameters import apply_numeric_input


def _row_widget(row: ParameterRow) -> QWidget:
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(row.slider, stretch=3)
    layout.addWidget(row.spin, stretch=1)
    return holder


class FilterEditor(QGroupBox):
    """Filter type and the parameters that apply to the selected family."""

    changed = Signal()

    def __init__(self, params: FilterParameters, parent: QWidget | None = None) -> None:
        super().__init__("Filter", parent)
        self.type_selector = QComboBox()
        self.type_selector.addItems(list(FILTER_TYPES))
        self.type_selector.setCurrentText(params.filter_type)

        self.response_selector = QComboBox()
        self.response_selector.addItems(list(RESPONSE_TYPES))
        self.response_selector.setCurrentText(params.response)

        self.window_selector = QComboBox()
        self.window_selector.addItems(list(FIR_WINDOWS))
        self.window_selector.setCurrentText(params.fir_window)

        self.cutoff = ParameterRow(
            "Cutoff",
            CUTOFF_MIN,
            CUTOFF_MAX,
            CUTOFF_STEP,
            params.cutoff_hz,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.band_low = ParameterRow(
            "Band low",
            CUTOFF_MIN,
            CUTOFF_MAX,
            CUTOFF_STEP,
            params.band_low_hz,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.band_high = ParameterRow(
            "Band high",
            CUTOFF_MIN,
            CUTOFF_MAX,
            CUTOFF_STEP,
            params.band_high_hz,
            DISPLAY_DECIMALS,
            suffix=" Hz",
        )
        self.fir_length = ParameterRow(
            "FIR length",
            FIR_LENGTH_MIN,
            FIR_LENGTH_MAX,
            FIR_LENGTH_STEP,
            params.fir_length,
            0,
        )
        self.butterworth_order = ParameterRow(
            "Butterworth order",
            BUTTERWORTH_ORDER_MIN,
            BUTTERWORTH_ORDER_MAX,
            BUTTERWORTH_ORDER_STEP,
            params.butterworth_order,
            0,
        )
        self.moving_average_length = ParameterRow(
            "Average length",
            MOVING_AVERAGE_LENGTH_MIN,
            MOVING_AVERAGE_LENGTH_MAX,
            MOVING_AVERAGE_LENGTH_STEP,
            params.moving_average_length,
            0,
        )

        self.note = QLabel(FILTER_NOTE)
        self.note.setWordWrap(True)
        self.response_note = QLabel()
        self.response_note.setWordWrap(True)

        form = QFormLayout()
        self.form = form
        self.type_label = QLabel("Filter type")
        self.response_label = QLabel("Response")
        self.window_label = QLabel("Window")
        form.addRow(self.type_label, self.type_selector)
        form.addRow(self.response_label, self.response_selector)
        self._rows = {
            "cutoff": (self.cutoff, _row_widget(self.cutoff)),
            "band_low": (self.band_low, _row_widget(self.band_low)),
            "band_high": (self.band_high, _row_widget(self.band_high)),
            "fir_length": (self.fir_length, _row_widget(self.fir_length)),
            "butterworth_order": (self.butterworth_order, _row_widget(self.butterworth_order)),
            "moving_average_length": (
                self.moving_average_length,
                _row_widget(self.moving_average_length),
            ),
        }
        for name, (row, widget) in self._rows.items():
            form.addRow(row.label, widget)
            setattr(self, f"_{name}_widget", widget)
        form.addRow(self.window_label, self.window_selector)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(self.response_note)
        layout.addWidget(self.note)
        self.setLayout(layout)

        self.type_selector.currentTextChanged.connect(self._on_changed)
        self.response_selector.currentTextChanged.connect(self._on_changed)
        self.window_selector.currentTextChanged.connect(self._on_changed)
        for row, _widget in self._rows.values():
            row.slider.valueChanged.connect(lambda tick, current=row: self._on_slider(current, tick))
            row.spin.editingFinished.connect(lambda current=row: self._on_spin_committed(current))

        self.update_visible_controls()

    def _on_changed(self, *_args: object) -> None:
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

    def _set_row_visible(self, name: str, visible: bool) -> None:
        row, widget = self._rows[name]
        row.label.setVisible(visible)
        widget.setVisible(visible)
        row.slider.setEnabled(visible)
        row.spin.setEnabled(visible)

    def update_visible_controls(self) -> None:
        params = self.read_parameters()
        bypass = params.filter_type == FILTER_BYPASS
        moving = params.filter_type == FILTER_MOVING_AVERAGE
        fir = params.filter_type == FILTER_FIR
        butter = params.filter_type == FILTER_BUTTERWORTH

        self.response_selector.setVisible(not bypass)
        self.response_label.setVisible(not bypass)
        self.response_selector.setEnabled(params.uses_response())
        if moving:
            self.response_selector.blockSignals(True)
            self.response_selector.setCurrentText(RESPONSE_LOWPASS)
            self.response_selector.blockSignals(False)

        self._set_row_visible("cutoff", params.uses_cutoff())
        self._set_row_visible("band_low", params.uses_band_edges())
        self._set_row_visible("band_high", params.uses_band_edges())
        self._set_row_visible("fir_length", fir)
        self._set_row_visible("butterworth_order", butter)
        self._set_row_visible("moving_average_length", moving)
        self.window_selector.setVisible(fir)
        self.window_label.setVisible(fir)
        self.window_selector.setEnabled(fir)

        if bypass:
            self.response_note.setText(BYPASS_NOTE)
        elif moving:
            self.response_note.setText(MOVING_AVERAGE_NOTE)
        elif not params.uses_response():
            self.response_note.setText(RESPONSE_UNAVAILABLE_NOTE)
        else:
            self.response_note.setText(
                "Cutoff and band edges stay below the 500 Hz Nyquist frequency."
            )

    def read_parameters(self) -> FilterParameters:
        params = FilterParameters(
            filter_type=self.type_selector.currentText(),
            response=self.response_selector.currentText(),
            cutoff_hz=self.cutoff.value(),
            band_low_hz=self.band_low.value(),
            band_high_hz=self.band_high.value(),
            fir_length=int(round(self.fir_length.value())),
            fir_window=self.window_selector.currentText(),
            butterworth_order=int(round(self.butterworth_order.value())),
            moving_average_length=int(round(self.moving_average_length.value())),
        )
        params.clamp_all()
        return params

    def apply_parameters(self, params: FilterParameters) -> None:
        params.clamp_all()
        widgets = (
            self.type_selector,
            self.response_selector,
            self.window_selector,
        )
        for widget in widgets:
            widget.blockSignals(True)
        self.type_selector.setCurrentText(params.filter_type)
        self.response_selector.setCurrentText(params.response)
        self.window_selector.setCurrentText(params.fir_window)
        self.cutoff.set_value(params.cutoff_hz, emit=False)
        self.band_low.set_value(params.band_low_hz, emit=False)
        self.band_high.set_value(params.band_high_hz, emit=False)
        self.fir_length.set_value(params.fir_length, emit=False)
        self.butterworth_order.set_value(params.butterworth_order, emit=False)
        self.moving_average_length.set_value(params.moving_average_length, emit=False)
        for widget in widgets:
            widget.blockSignals(False)
        self.update_visible_controls()

    def reset(self) -> None:
        params = FilterParameters()
        params.reset()
        self.apply_parameters(params)
