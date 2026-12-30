# Signal Analysis Lab

Desktop teaching app for undergraduate signals. Step 1 generates a sampled sine and draws it in the time domain.

The chain is generator → distortion pass-through → analyzer. Sample rate is fixed at 1000 Hz, duration at 1.0 s, and the record length at 1000 samples.

## Requirements

- Python 3.10 or later
- A desktop session (Windows, macOS, or Linux)

## Install

```bash
python -m pip install -r requirements.txt
```

On Linux, Qt also needs system libraries such as `libEGL`. If `PySide6` fails to import with `libEGL.so.1`, or the window fails to start because the xcb plugin cannot load, install the distribution packages for EGL, OpenGL, and xcb (for example `libegl1`, `libgl1`, `libxkbcommon0`, `libxkbcommon-x11-0`, `libxcb-cursor0`, and `libxcb-xkb1` on Debian/Ubuntu).

## Run

From the project root:

```bash
python -m signal_lab
```

Amplitude, frequency, and phase each have a slider and a numeric field. Either control updates the plot immediately. **Reset** restores the defaults: amplitude 1.0, frequency 5.0 Hz, phase 0.0 rad.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

GUI tests use the offscreen Qt platform when no display is required.
