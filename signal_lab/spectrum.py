"""FFT frequency view: amplitude-normalized single-sided magnitude spectrum."""

from __future__ import annotations

import numpy as np

from signal_lab.signal_record import SignalRecord


def single_sided_spectrum(record: SignalRecord) -> tuple[np.ndarray, np.ndarray]:
    """Return frequency bins in Hz and single-sided magnitude.

    Scaling matches the stage 2 spec: divide |FFT| by N, then double every bin
    except DC and, when N is even, the Nyquist bin. A sine whose frequency lands
    on a bin then shows a peak near its amplitude.
    """
    samples = np.asarray(record.samples, dtype=float)
    n_samples = int(samples.shape[0])
    spectrum = np.fft.rfft(samples)
    magnitude = np.abs(spectrum) / n_samples
    if n_samples % 2 == 0:
        magnitude[1:-1] *= 2.0
    else:
        magnitude[1:] *= 2.0
    frequencies = np.fft.rfftfreq(n_samples, d=1.0 / record.fs)
    return frequencies, magnitude
