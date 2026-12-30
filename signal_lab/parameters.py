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
    PERIODIC_WAVEFORMS,
    PHASE_DEFAULT,
    PHASE_MAX,
    PHASE_MIN,
    SEED_DEFAULT,
    SEED_MAX,
    SEED_MIN,
    WAVEFORM_DEFAULT,
    WAVEFORMS,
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
    waveform: str = WAVEFORM_DEFAULT
    amplitude: float = AMPLITUDE_DEFAULT
    frequency: float = FREQUENCY_DEFAULT
    phase: float = PHASE_DEFAULT
    seed: int = SEED_DEFAULT

    def clamp_all(self) -> None:
        if self.waveform not in WAVEFORMS:
            self.waveform = WAVEFORM_DEFAULT
        self.amplitude = clamp(self.amplitude, AMPLITUDE_MIN, AMPLITUDE_MAX)
        self.frequency = clamp(self.frequency, FREQUENCY_MIN, FREQUENCY_MAX)
        self.phase = clamp(self.phase, PHASE_MIN, PHASE_MAX)
        self.seed = int(clamp(float(self.seed), SEED_MIN, SEED_MAX))

    def reset(self) -> None:
        self.waveform = WAVEFORM_DEFAULT
        self.amplitude = AMPLITUDE_DEFAULT
        self.frequency = FREQUENCY_DEFAULT
        self.phase = PHASE_DEFAULT
        self.seed = SEED_DEFAULT

    @property
    def is_periodic(self) -> bool:
        return self.waveform in PERIODIC_WAVEFORMS

    def live_clause(self) -> str:
        if self.waveform == "noise":
            return (
                f"Now: noise, A = {self.amplitude:.2f}, seed = {self.seed}."
            )
        return (
            f"Now: {self.waveform}, A = {self.amplitude:.2f}, "
            f"f = {self.frequency:.2f} Hz, phase = {self.phase:.2f} rad."
        )
