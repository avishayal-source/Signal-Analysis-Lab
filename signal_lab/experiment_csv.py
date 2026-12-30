"""CSV export of the samples currently visible in the time plot."""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence

from signal_lab.chain import ChainResult


def visible_csv_headers(source_indices: Sequence[int]) -> list[str]:
    headers = ["time"]
    headers.extend(f"source_{index + 1}" for index in source_indices)
    headers.extend(["input", "output"])
    return headers


def visible_samples_csv(
    times: Sequence[float],
    sources: Sequence[tuple[int, Sequence[float]]],
    input_samples: Sequence[float],
    output_samples: Sequence[float],
) -> str:
    """Return CSV text for one visible window.

    Columns are time, each enabled source, the composite input, and the
    filter output. Sample counts must match.
    """
    time_values = [float(value) for value in times]
    input_values = [float(value) for value in input_samples]
    output_values = [float(value) for value in output_samples]
    source_columns = [
        (index, [float(value) for value in samples]) for index, samples in sources
    ]
    count = len(time_values)
    if len(input_values) != count or len(output_values) != count:
        raise ValueError("time, input, and output must have the same length")
    for index, samples in source_columns:
        if len(samples) != count:
            raise ValueError(f"source {index + 1} must have the same length as time")

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(visible_csv_headers([index for index, _samples in source_columns]))
    for row_index in range(count):
        row = [f"{time_values[row_index]:.9f}"]
        for _index, samples in source_columns:
            row.append(f"{samples[row_index]:.9f}")
        row.append(f"{input_values[row_index]:.9f}")
        row.append(f"{output_values[row_index]:.9f}")
        writer.writerow(row)
    return buffer.getvalue()


def chain_result_csv(result: ChainResult) -> str:
    """Export a chain result that already covers the visible window."""
    sources = [
        (index, record.samples) for index, record in result.sources
    ]
    return visible_samples_csv(
        result.output_record.t,
        sources,
        result.input_record.samples,
        result.output_record.samples,
    )
