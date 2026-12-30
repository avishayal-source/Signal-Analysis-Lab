"""Clamp, parse, and format generator parameters."""

from __future__ import annotations

from dataclasses import dataclass, field

from signal_lab.constants import (
    AMPLITUDE_DEFAULT,
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    CENTER_DEFAULT,
    CENTER_MAX,
    CENTER_MIN,
    CHIRP_END_DEFAULT,
    COMBINE_ADD,
    COMBINE_MODES,
    DECAY_DEFAULT,
    DECAY_MAX,
    DECAY_MIN,
    DUTY_DEFAULT,
    DUTY_MAX,
    DUTY_MIN,
    FREQUENCY_DEFAULT,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    MAX_SOURCES,
    PERIODIC_WAVEFORMS,
    PHASE_DEFAULT,
    PHASE_MAX,
    PHASE_MIN,
    SEED_DEFAULT,
    SEED_MAX,
    SEED_MIN,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_DEFAULT,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
    WAVEFORM_PULSE,
    WAVEFORMS,
    WIDTH_DEFAULT,
    WIDTH_MAX,
    WIDTH_MIN,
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
    enabled: bool = True
    end_frequency: float = CHIRP_END_DEFAULT
    duty: float = DUTY_DEFAULT
    decay: float = DECAY_DEFAULT
    center: float = CENTER_DEFAULT
    width: float = WIDTH_DEFAULT

    def clamp_all(self) -> None:
        if self.waveform not in WAVEFORMS:
            self.waveform = WAVEFORM_DEFAULT
        self.amplitude = clamp(self.amplitude, AMPLITUDE_MIN, AMPLITUDE_MAX)
        self.frequency = clamp(self.frequency, FREQUENCY_MIN, FREQUENCY_MAX)
        self.phase = clamp(self.phase, PHASE_MIN, PHASE_MAX)
        self.seed = int(clamp(float(self.seed), SEED_MIN, SEED_MAX))
        self.end_frequency = clamp(self.end_frequency, FREQUENCY_MIN, FREQUENCY_MAX)
        self.duty = clamp(self.duty, DUTY_MIN, DUTY_MAX)
        self.decay = clamp(self.decay, DECAY_MIN, DECAY_MAX)
        self.center = clamp(self.center, CENTER_MIN, CENTER_MAX)
        self.width = clamp(self.width, WIDTH_MIN, WIDTH_MAX)
        self.enabled = bool(self.enabled)

    def reset(self) -> None:
        self.waveform = WAVEFORM_DEFAULT
        self.amplitude = AMPLITUDE_DEFAULT
        self.frequency = FREQUENCY_DEFAULT
        self.phase = PHASE_DEFAULT
        self.seed = SEED_DEFAULT
        self.enabled = True
        self.end_frequency = CHIRP_END_DEFAULT
        self.duty = DUTY_DEFAULT
        self.decay = DECAY_DEFAULT
        self.center = CENTER_DEFAULT
        self.width = WIDTH_DEFAULT

    @property
    def is_periodic(self) -> bool:
        return self.waveform in PERIODIC_WAVEFORMS

    def uses_frequency(self) -> bool:
        return self.waveform not in (WAVEFORM_NOISE, WAVEFORM_DECAY, WAVEFORM_GAUSSIAN)

    def uses_phase(self) -> bool:
        return self.waveform not in (WAVEFORM_NOISE, WAVEFORM_DECAY, WAVEFORM_GAUSSIAN)

    def live_clause(self) -> str:
        if self.waveform == WAVEFORM_NOISE:
            return f"Now: noise, A = {self.amplitude:.2f}, seed = {self.seed}."
        if self.waveform == WAVEFORM_CHIRP:
            return (
                f"Now: chirp, A = {self.amplitude:.2f}, "
                f"f = {self.frequency:.2f} to {self.end_frequency:.2f} Hz, "
                f"phase = {self.phase:.2f} rad."
            )
        if self.waveform == WAVEFORM_PULSE:
            return (
                f"Now: pulse train, A = {self.amplitude:.2f}, "
                f"f = {self.frequency:.2f} Hz, duty = {self.duty:.2f}, "
                f"phase = {self.phase:.2f} rad."
            )
        if self.waveform == WAVEFORM_DECAY:
            return (
                f"Now: exponential decay, A = {self.amplitude:.2f}, "
                f"decay = {self.decay:.2f} 1/s."
            )
        if self.waveform == WAVEFORM_GAUSSIAN:
            return (
                f"Now: Gaussian pulse, A = {self.amplitude:.2f}, "
                f"center = {self.center:.2f} s, width = {self.width:.2f} s."
            )
        if self.waveform == WAVEFORM_DAMPED:
            return (
                f"Now: damped sinusoid, A = {self.amplitude:.2f}, "
                f"f = {self.frequency:.2f} Hz, decay = {self.decay:.2f} 1/s, "
                f"phase = {self.phase:.2f} rad."
            )
        return (
            f"Now: {self.waveform}, A = {self.amplitude:.2f}, "
            f"f = {self.frequency:.2f} Hz, phase = {self.phase:.2f} rad."
        )


def default_source(index: int) -> GeneratorParameters:
    """Return defaults for a newly added source. Later sources start disabled."""
    params = GeneratorParameters()
    if index == 0:
        params.enabled = True
        params.frequency = FREQUENCY_DEFAULT
    else:
        params.enabled = False
        params.frequency = 12.0 if index == 1 else FREQUENCY_DEFAULT + 3.0 * index
    return params


@dataclass
class CompositeParameters:
    sources: list[GeneratorParameters] = field(
        default_factory=lambda: [default_source(0), default_source(1)]
    )
    mode: str = COMBINE_ADD

    def clamp_all(self) -> None:
        if self.mode not in COMBINE_MODES:
            self.mode = COMBINE_ADD
        if not self.sources:
            self.sources = [default_source(0)]
        if len(self.sources) > MAX_SOURCES:
            self.sources = self.sources[:MAX_SOURCES]
        for source in self.sources:
            source.clamp_all()

    def reset(self) -> None:
        self.sources = [default_source(0), default_source(1)]
        self.mode = COMBINE_ADD

    def enabled_sources(self) -> list[tuple[int, GeneratorParameters]]:
        return [(index, source) for index, source in enumerate(self.sources) if source.enabled]
