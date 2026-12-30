# Signal Analysis Lab

Desktop teaching app for undergraduate signals. The lab builds one or more independent sources, combines them by addition, subtraction, or multiplication, passes the result through a filter stage, and shows the filter input and output in the time domain and the FFT frequency domain.

Waveforms are sine, square, triangle, sawtooth, noise, linear chirp, pulse train, exponential decay, Gaussian pulse, and damped sinusoid. Each source has its own parameters and an enable control. A Fourier series view is available when one enabled source is periodic.

The chain is generator → filter → analyzer. Sample rate is fixed at 1000 Hz. On launch and after Reset the default teaching window is 0 to 1 s with 1000 samples when that span is a good fit. Auto zoom may open a shorter or longer initial window. Scrolling or panning the time plot regenerates the signal for the visible range, including times before 0 and after 1 s. Measurements and cursors describe the filter output in the visible time window.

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

The time and frequency plots draw a colored trace for each enabled source, a gray input trace for the composite generator signal, and a separate output trace after the filter. Use the Analyzer view list to switch among **Time domain**, **Frequency domain**, **Fourier series**, **Magnitude response**, and **Phase response**. **Reset** restores one enabled 5 Hz sine, a second disabled source, bypass filtering, and the initial time zoom for that sine.

On launch, Reset, and Load, the time plot opens on a readable window: 0 to 1 s when that span already shows a few cycles, a shorter or longer span when a periodic wave would otherwise be a crowd or a fragment, and the occupied interval for a Gaussian pulse, exponential decay, or damped sinusoid. After that opening zoom, scrolling still continues the signal before 0 and after 1 s, and a later refresh does not snap the time axis back.

The frequency, Fourier, magnitude, and phase plots open zoomed to the occupied band, with a small margin. A 5 Hz sine spectrum is shown around that peak rather than across the whole 0 to 500 Hz axis. A narrow filter response is shown around its transition. Bypass stays on the full band. Broadband signals such as noise may still use most of the band. Manual pan or zoom is kept while the occupied band stays about the same. A large change, such as a new source frequency, applies auto zoom again.

The analyzer also shows measurements of the filtered output and two draggable cursors on the time plot and on the frequency plot.

## Experiments

The Experiments panel saves the current lab state: sources and seeds, combine mode, sampling settings, filter settings, analyzer view, and cursor positions. Saved experiments live in a SQLite file in the standard user data folder for the app, not in the git repository. On Linux that folder is typically `~/.local/share/Signal Analysis Lab/` when Qt reports the application data location, or the same folder name under the platform user-data directory.

Load restores the controls, view, and cursors, then applies the same initial time zoom used on launch. Samples are regenerated from the restored controls; the previous scroll window is not stored. **Export CSV** writes the samples currently visible in the time plot: time, each enabled source, the composite input, and the filter output.

**Import JSON** rejects an invalid file as a whole and leaves the database unchanged. Unknown waveforms, unknown filter types, missing fields, wrong types, out-of-range values, and more than four sources are rejected.

## Time scrolling

The sample clock stays at 1000 Hz. When the time plot is panned or zoomed, the lab evaluates each waveform at the absolute sample times `t = n / 1000` that cover the visible window.

- Periodic waves keep the same formula at the new times, so a sine continues without restarting.
- Noise is a deterministic function of the seed and the integer sample index. Scrolling back to the same time redraws the same samples, including times before 0.
- Chirp, exponential decay, Gaussian pulse, and damped sinusoid keep their defining formulas at the requested times.
- A chirp keeps the same start frequency, end frequency, and 1 second sweep rate. Instantaneous frequency is `f(t) = f_start + (f_end - f_start) * t / 1 s`, including times outside 0 to 1 s.
- Frequency plots, Fourier series, measurements, and cursors use the samples currently shown in the time window, so the readouts match the screen.

A very wide zoom is limited to 20000 samples so the window stays responsive.

## Filters

The middle block is a filter stage. **Bypass** is pass-through and keeps the previous behavior.

| Filter | Responses | Main controls | Defaults |
| --- | --- | --- | --- |
| Bypass | none | none | selected on launch and Reset |
| Moving average | low-pass only | length 1 to 101 | length 11 |
| FIR window method | low-pass, high-pass, band-pass, band-stop | cutoff or band edges, length 5 to 201, window rectangular / Hann / Hamming | low-pass, 40 Hz, length 51, Hamming |
| Butterworth IIR | low-pass, high-pass, band-pass, band-stop | cutoff or band edges, order 1 to 8 | low-pass, 40 Hz, order 4 |

Cutoff and band edges stay between 1 Hz and 490 Hz, below the 500 Hz Nyquist frequency. Band edges default to 20 Hz and 80 Hz. A moving average is a low-pass smoother; high-pass, band-pass, and band-stop are hidden or disabled for that type, and the window says so.

The filter is applied to the composite generator output. The analyzer input is the filter output. Time and frequency comparison plots show both input and output. Magnitude and phase responses are plotted from 0 to 500 Hz.

Filters start from zero initial conditions. Before filtering the visible samples, the lab generates a short lead-in before the visible window, filters that longer record, and then discards the lead-in. The start of the view is therefore not only the startup transient. Bypass uses no lead-in.

Filter design uses numpy only. SciPy is not required.

Magnitude and phase response plots use the same frequency zoom. Bypass stays on 0 to 500 Hz.

## Measurement definitions

Time-domain values use the sampled filter-output sequence currently shown in the time window:

- **Mean:** `(1/N) * sum x[n]`
- **RMS:** `sqrt( (1/N) * sum x[n]^2 )`
- **Variance:** `(1/N) * sum (x[n] - mean)^2`
- **Peak-to-peak:** `max(x) - min(x)`
- **Energy:** `sum x[n]^2`, the discrete-time energy of the finite record
- **Crest factor:** `max(|x[n]|) / RMS`. If RMS is 0, crest factor is undefined.

Frequency-domain values use the existing single-sided FFT magnitude of the visible filter output:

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
