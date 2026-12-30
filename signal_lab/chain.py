"""Three-block chain: generator → distortion pass-through → analyzer input."""

from __future__ import annotations

from signal_lab.composite import combine_records, silence_like
from signal_lab.constants import FS_HZ
from signal_lab.distortion import pass_through
from signal_lab.generator import generate_from_parameters, sample_times
from signal_lab.parameters import CompositeParameters, GeneratorParameters
from signal_lab.signal_record import SignalRecord


def run_chain(params: GeneratorParameters) -> SignalRecord:
    """Recompute the chain from one generator source.

    Distortion remains a pass-through, so the analyzer input matches the
    generator sequence. Computation stays on the caller thread.
    """
    generated = generate_from_parameters(params)
    return pass_through(generated)


def run_composite(
    composite: CompositeParameters,
) -> tuple[list[tuple[int, SignalRecord]], SignalRecord]:
    """Generate every enabled source and the combined analyzer input.

    Each source is passed through the distortion block on its own. The composite
    is then formed from those pass-through records, so the analyzer still sees
    the output of the chain.
    """
    composite.clamp_all()
    sources: list[tuple[int, SignalRecord]] = []
    for index, params in composite.enabled_sources():
        sources.append((index, pass_through(generate_from_parameters(params))))

    if not sources:
        times = sample_times()
        blank = SignalRecord(samples=times * 0.0, fs=FS_HZ, t=times)
        return sources, silence_like(blank)

    combined = combine_records([record for _, record in sources], composite.mode)
    return sources, pass_through(combined)
