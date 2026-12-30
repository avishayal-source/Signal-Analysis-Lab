"""Three-block chain: generator → filter stage → analyzer input."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from signal_lab.composite import combine_records, silence_like
from signal_lab.constants import FS_HZ
from signal_lab.distortion import pass_through
from signal_lab.filter_parameters import FilterParameters
from signal_lab.filters import apply_filter, lead_in_samples
from signal_lab.generator import generate_from_parameters, sample_times
from signal_lab.parameters import CompositeParameters, GeneratorParameters
from signal_lab.signal_record import SignalRecord
from signal_lab.timebase import times_from_indices


@dataclass(frozen=True)
class ChainResult:
    """Generator sources, filter input, and analyzer output on one time grid."""

    sources: list[tuple[int, SignalRecord]]
    input_record: SignalRecord
    output_record: SignalRecord


def _default_times() -> np.ndarray:
    return sample_times()


def _lead_in_record(
    composite: CompositeParameters,
    visible_times: np.ndarray,
    count: int,
) -> SignalRecord | None:
    if count <= 0 or visible_times.size == 0:
        return None
    first_index = int(np.rint(visible_times[0] * FS_HZ))
    lead_indices = np.arange(first_index - count, first_index, dtype=np.int64)
    lead_times = times_from_indices(lead_indices, fs=FS_HZ)
    _sources, lead_input = _generate_composite(composite, lead_times)
    return lead_input


def _generate_composite(
    composite: CompositeParameters,
    times: np.ndarray,
) -> tuple[list[tuple[int, SignalRecord]], SignalRecord]:
    sources: list[tuple[int, SignalRecord]] = []
    for index, params in composite.enabled_sources():
        sources.append((index, generate_from_parameters(params, times=times)))

    if not sources:
        blank = SignalRecord(samples=np.zeros_like(times), fs=FS_HZ, t=times)
        return sources, silence_like(blank)

    combined = combine_records([record for _, record in sources], composite.mode)
    return sources, combined


def evaluate_chain(
    composite: CompositeParameters,
    filter_params: FilterParameters | None = None,
    times: np.ndarray | None = None,
) -> ChainResult:
    """Generate the visible window, filter the composite, and return both sides."""
    composite.clamp_all()
    filters = FilterParameters() if filter_params is None else filter_params
    filters.clamp_all()
    visible = _default_times() if times is None else np.asarray(times, dtype=float)

    sources, input_record = _generate_composite(composite, visible)
    lead = _lead_in_record(composite, visible, lead_in_samples(filters, fs=FS_HZ))
    output_record = apply_filter(input_record, filters, lead_in=lead)
    return ChainResult(sources=sources, input_record=input_record, output_record=output_record)


def run_chain(params: GeneratorParameters) -> SignalRecord:
    """Recompute the chain from one generator source.

    The default filter is bypass, so the analyzer input matches the generator
    sequence. Computation stays on the caller thread.
    """
    generated = generate_from_parameters(params)
    return pass_through(generated)


def run_composite(
    composite: CompositeParameters,
    filter_params: FilterParameters | None = None,
    times: np.ndarray | None = None,
) -> tuple[list[tuple[int, SignalRecord]], SignalRecord]:
    """Generate every enabled source and the analyzer input.

    The analyzer input is the filter output. With the default bypass filter
    that output matches the composite generator signal.
    """
    result = evaluate_chain(composite, filter_params=filter_params, times=times)
    return result.sources, result.output_record
