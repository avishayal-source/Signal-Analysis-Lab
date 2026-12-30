"""Distortion block. Step 1 is a pass-through with no controls."""

from __future__ import annotations

from signal_lab.signal_record import SignalRecord


def pass_through(source: SignalRecord) -> SignalRecord:
    """Return y[n] = x[n] with the same fs and t[n]."""
    return SignalRecord(samples=source.samples.copy(), fs=source.fs, t=source.t.copy())
