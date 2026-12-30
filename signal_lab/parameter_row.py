"""Slider and numeric field kept in sync for one generator parameter."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QLabel, QSlider

from signal_lab.parameters import clamp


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
