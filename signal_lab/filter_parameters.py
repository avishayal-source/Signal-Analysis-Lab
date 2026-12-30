"""Clamp and reset controls for the filter stage."""

from __future__ import annotations

from dataclasses import dataclass

from signal_lab.constants import (
    BAND_EDGE_MIN_GAP,
    BAND_HIGH_DEFAULT,
    BAND_LOW_DEFAULT,
    BUTTERWORTH_ORDER_DEFAULT,
    BUTTERWORTH_ORDER_MAX,
    BUTTERWORTH_ORDER_MIN,
    CUTOFF_DEFAULT,
    CUTOFF_MAX,
    CUTOFF_MIN,
    FILTER_BUTTERWORTH,
    FILTER_BYPASS,
    FILTER_FIR,
    FILTER_MOVING_AVERAGE,
    FILTER_TYPE_DEFAULT,
    FILTER_TYPES,
    FIR_LENGTH_DEFAULT,
    FIR_LENGTH_MAX,
    FIR_LENGTH_MIN,
    FIR_WINDOW_DEFAULT,
    FIR_WINDOWS,
    MOVING_AVERAGE_LENGTH_DEFAULT,
    MOVING_AVERAGE_LENGTH_MAX,
    MOVING_AVERAGE_LENGTH_MIN,
    RESPONSE_BANDPASS,
    RESPONSE_BANDSTOP,
    RESPONSE_DEFAULT,
    RESPONSE_HIGHPASS,
    RESPONSE_LOWPASS,
    RESPONSE_TYPES,
)
from signal_lab.parameters import clamp


def _odd_length(value: int, minimum: int, maximum: int) -> int:
    clamped = int(clamp(float(value), float(minimum), float(maximum)))
    if clamped % 2 == 0:
        if clamped + 1 <= maximum:
            clamped += 1
        else:
            clamped -= 1
    return clamped


@dataclass
class FilterParameters:
    """User controls for the middle filter stage."""

    filter_type: str = FILTER_TYPE_DEFAULT
    response: str = RESPONSE_DEFAULT
    cutoff_hz: float = CUTOFF_DEFAULT
    band_low_hz: float = BAND_LOW_DEFAULT
    band_high_hz: float = BAND_HIGH_DEFAULT
    fir_length: int = FIR_LENGTH_DEFAULT
    fir_window: str = FIR_WINDOW_DEFAULT
    butterworth_order: int = BUTTERWORTH_ORDER_DEFAULT
    moving_average_length: int = MOVING_AVERAGE_LENGTH_DEFAULT

    def clamp_all(self) -> None:
        if self.filter_type not in FILTER_TYPES:
            self.filter_type = FILTER_TYPE_DEFAULT
        if self.response not in RESPONSE_TYPES:
            self.response = RESPONSE_DEFAULT
        if self.fir_window not in FIR_WINDOWS:
            self.fir_window = FIR_WINDOW_DEFAULT
        if self.filter_type == FILTER_MOVING_AVERAGE:
            self.response = RESPONSE_LOWPASS

        self.cutoff_hz = clamp(self.cutoff_hz, CUTOFF_MIN, CUTOFF_MAX)
        self.band_low_hz = clamp(self.band_low_hz, CUTOFF_MIN, CUTOFF_MAX)
        self.band_high_hz = clamp(self.band_high_hz, CUTOFF_MIN, CUTOFF_MAX)
        if self.band_high_hz < self.band_low_hz + BAND_EDGE_MIN_GAP:
            self.band_high_hz = min(CUTOFF_MAX, self.band_low_hz + BAND_EDGE_MIN_GAP)
            if self.band_high_hz < self.band_low_hz + BAND_EDGE_MIN_GAP:
                self.band_low_hz = max(CUTOFF_MIN, self.band_high_hz - BAND_EDGE_MIN_GAP)

        self.fir_length = _odd_length(self.fir_length, FIR_LENGTH_MIN, FIR_LENGTH_MAX)
        self.butterworth_order = int(
            clamp(float(self.butterworth_order), BUTTERWORTH_ORDER_MIN, BUTTERWORTH_ORDER_MAX)
        )
        self.moving_average_length = int(
            clamp(
                float(self.moving_average_length),
                MOVING_AVERAGE_LENGTH_MIN,
                MOVING_AVERAGE_LENGTH_MAX,
            )
        )

    def reset(self) -> None:
        self.filter_type = FILTER_TYPE_DEFAULT
        self.response = RESPONSE_DEFAULT
        self.cutoff_hz = CUTOFF_DEFAULT
        self.band_low_hz = BAND_LOW_DEFAULT
        self.band_high_hz = BAND_HIGH_DEFAULT
        self.fir_length = FIR_LENGTH_DEFAULT
        self.fir_window = FIR_WINDOW_DEFAULT
        self.butterworth_order = BUTTERWORTH_ORDER_DEFAULT
        self.moving_average_length = MOVING_AVERAGE_LENGTH_DEFAULT

    def uses_response(self) -> bool:
        return self.filter_type in (FILTER_FIR, FILTER_BUTTERWORTH)

    def uses_cutoff(self) -> bool:
        return self.uses_response() and self.response in (RESPONSE_LOWPASS, RESPONSE_HIGHPASS)

    def uses_band_edges(self) -> bool:
        return self.uses_response() and self.response in (RESPONSE_BANDPASS, RESPONSE_BANDSTOP)

    def uses_fir_controls(self) -> bool:
        return self.filter_type == FILTER_FIR

    def uses_butterworth_order(self) -> bool:
        return self.filter_type == FILTER_BUTTERWORTH

    def uses_moving_average_length(self) -> bool:
        return self.filter_type == FILTER_MOVING_AVERAGE

    def is_bypass(self) -> bool:
        return self.filter_type == FILTER_BYPASS
