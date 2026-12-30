# Signal Analysis Lab

Desktop teaching app for undergraduate signals. The lab generates a sampled sine, square, triangle, sawtooth, or noise waveform, passes it through the distortion block, and shows the result in the time domain, the FFT frequency domain, and a Fourier series view.

The chain is generator → distortion pass-through → analyzer. Sample rate is fixed at 1000 Hz, duration at 1.0 s, and the record length at 1000 samples.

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

Choose a waveform, then use the live controls. Amplitude, frequency, and phase each have a slider and a numeric field. Noise uses amplitude and a seed; frequency and phase are disabled for noise. Either control updates the active plot immediately. Use the Analyzer view list to switch among **Time domain**, **Frequency domain**, and **Fourier series**. Fourier series is available for the periodic waveforms and marked not applicable for noise. **Reset** restores the defaults: sine, amplitude 1.0, frequency 5.0 Hz, phase 0.0 rad.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

GUI tests use the offscreen Qt platform when no display is required.
