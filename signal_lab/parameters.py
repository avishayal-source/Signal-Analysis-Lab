"""Clamp, parse, and format generator parameters."""

from __future__ import annotations

from dataclasses import dataclass

from signal_lab.constants import (
    AMPLITUDE_DEFAULT,
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    FREQUENCY_DEFAULT,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    PHASE_DEFAULT,
    PHASE_MAX,
    PHASE_MIN,
)


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Return value limited to [minimum, maximum]."""
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value


def parse_numeric(text: str) -> float | None:
    """Parse a numeric field. Return None when the text is not a real number."""
    stripped = text.strip()
    if not stripped:
        return None
    try:
        value = float(stripped)
    except ValueError:
        return None
    if value != value:  # NaN
        return None
    return value


def apply_numeric_input(text: str, previous: float, minimum: float, maximum: float) -> float:
    """Clamp out-of-range numbers; keep the previous value for non-numeric input."""
    parsed = parse_numeric(text)
    if parsed is None:
        return previous
    return clamp(parsed, minimum, maximum)


@dataclass
class GeneratorParameters:
    amplitude: float = AMPLITUDE_DEFAULT
    frequency: float = FREQUENCY_DEFAULT
    phase: float = PHASE_DEFAULT

    def clamp_all(self) -> None:
        self.amplitude = clamp(self.amplitude, AMPLITUDE_MIN, AMPLITUDE_MAX)
        self.frequency = clamp(self.frequency, FREQUENCY_MIN, FREQUENCY_MAX)
        self.phase = clamp(self.phase, PHASE_MIN, PHASE_MAX)

    def reset(self) -> None:
        self.amplitude = AMPLITUDE_DEFAULT
        self.frequency = FREQUENCY_DEFAULT
        self.phase = PHASE_DEFAULT

    def live_clause(self) -> str:
        return (
            f"Now: A = {self.amplitude:.2f}, "
            f"f = {self.frequency:.2f} Hz, "
            f"phase = {self.phase:.2f} rad."
        )
