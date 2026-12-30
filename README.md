# Signal Analysis Lab

Desktop teaching app for undergraduate signals. The lab builds one or more independent sources, combines them by addition, subtraction, or multiplication, passes the result through the distortion block, and shows each enabled source and the composite in the time domain and the FFT frequency domain.

Waveforms are sine, square, triangle, sawtooth, noise, linear chirp, pulse train, exponential decay, Gaussian pulse, and damped sinusoid. Each source has its own parameters and an enable control. A Fourier series view is available when one enabled source is periodic.

The chain is generator → distortion pass-through → analyzer. Sample rate is fixed at 1000 Hz, duration at 1.0 s, and the record length at 1000 samples. Measurements and cursors always describe the composite analyzer input.

## License

This project is released under the MIT License. See `LICENSE`.

## Requirements

- Python 3.10 or later
- A desktop session (Windows, macOS, or Linux)

## Install

```bash
python -m pip install -r requirements.txt
```

On Windows, if `python` opens the Microsoft Store instead of a real interpreter, use the Python launcher:

```bash
py -3 -m pip install -r requirements.txt
```

On Linux, Qt also needs system libraries such as `libEGL`. If `PySide6` fails to import with `libEGL.so.1`, or the window fails to start because the xcb plugin cannot load, install the distribution packages for EGL, OpenGL, and xcb (for example `libegl1`, `libgl1`, `libxkbcommon0`, `libxkbcommon-x11-0`, `libxcb-cursor0`, and `libxcb-xkb1` on Debian/Ubuntu).

## Run

From the project root:

```bash
python -m signal_lab
```

On Windows, if needed:

```bash
py -3 -m signal_lab
```

Each source has a waveform list and live controls. Enable or disable a source, then choose **add**, **subtract**, or **multiply**. Up to four sources can be used. Periodic waves use amplitude, frequency, and phase. Noise uses amplitude and a seed. A chirp uses start frequency, end frequency, amplitude, and phase. A pulse train uses repeat rate, duty cycle, amplitude, and phase. Exponential decay uses amplitude and decay rate. A Gaussian pulse uses amplitude, center, and width. A damped sinusoid uses amplitude, frequency, phase, and decay rate.

The time and frequency plots draw a colored trace for each enabled source and a separate composite trace. Use the Analyzer view list to switch among **Time domain**, **Frequency domain**, and **Fourier series**. **Reset** restores one enabled 5 Hz sine and a second disabled source.

The analyzer also shows measurements of the composite signal and two draggable cursors on the time plot and on the frequency plot.

## Measurement definitions

Time-domain values use the sampled composite sequence `x[n]`, `n = 0 .. N-1`:

- **Mean:** `(1/N) * sum x[n]`
- **RMS:** `sqrt( (1/N) * sum x[n]^2 )`
- **Variance:** `(1/N) * sum (x[n] - mean)^2`
- **Peak-to-peak:** `max(x) - min(x)`
- **Energy:** `sum x[n]^2`, the discrete-time energy of the finite record
- **Crest factor:** `max(|x[n]|) / RMS`. If RMS is 0, crest factor is undefined.

Frequency-domain values use the existing single-sided FFT magnitude of the composite:

- **Dominant frequency:** frequency of the largest non-DC magnitude bin. If the signal is all zeros, dominant frequency is not applicable.
- **Spectral peaks:** local maxima whose magnitude is at least 5% of the dominant peak, keeping the strongest 8 peaks and sorting them by magnitude. Each peak lists frequency and magnitude.
- **Harmonic amplitudes:** when exactly one enabled source is periodic, the fundamental is that source frequency. Otherwise the fundamental is the dominant frequency when it is positive. Harmonic amplitudes come from the Fourier-series helper at integer multiples of the fundamental. If no fundamental applies, harmonic amplitudes are not applicable.
- **THD:** `sqrt(A2^2 + A3^2 + ... + AK^2) / A1`, using harmonics 2 through the last available harmonic up to Nyquist. The lab shows THD as a ratio and as a percentage. If the fundamental amplitude is 0 or harmonics are not applicable, THD is not applicable.

Time cursors snap to the nearest sample and show time, amplitude, delta time, and delta amplitude. Frequency cursors snap to the nearest FFT bin and show frequency, magnitude, delta frequency, and delta magnitude. Delta is cursor B minus cursor A.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

GUI tests use the offscreen Qt platform when no display is required.
