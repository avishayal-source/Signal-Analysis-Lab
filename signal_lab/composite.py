"""Combine enabled source records into one composite signal."""

from __future__ import annotations

import numpy as np

from signal_lab.constants import COMBINE_ADD, COMBINE_MULTIPLY, COMBINE_SUBTRACT
from signal_lab.signal_record import SignalRecord


def combine_records(records: list[SignalRecord], mode: str) -> SignalRecord:
    """Combine records that share the same sampling grid.

    Add sums every record. Subtract starts from the first record and removes the
    rest. Multiply forms the sample-by-sample product. An empty list yields zeros
    on the sampling grid of a one-sample placeholder only when called with no
    records; callers pass the first source times when nothing is enabled.
    """
    if not records:
        raise ValueError("combine_records needs at least one record")

    times = records[0].t
    fs = records[0].fs
    samples = np.array(records[0].samples, dtype=float, copy=True)

    if mode == COMBINE_SUBTRACT:
        for record in records[1:]:
            samples = samples - record.samples
    elif mode == COMBINE_MULTIPLY:
        for record in records[1:]:
            samples = samples * record.samples
    elif mode == COMBINE_ADD:
        for record in records[1:]:
            samples = samples + record.samples
    else:
        raise ValueError(f"unknown combine mode: {mode}")

    return SignalRecord(samples=samples, fs=fs, t=times)


def silence_like(record: SignalRecord) -> SignalRecord:
    """Return a zero sequence on the same time grid."""
    return SignalRecord(
        samples=np.zeros_like(record.samples, dtype=float),
        fs=record.fs,
        t=record.t,
    )
