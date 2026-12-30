"""Fixed sampling constants, generator limits, and on-screen teaching notes."""

from __future__ import annotations

import math

# Sampling model (spec section 5). Not user-editable in step 1.
FS_HZ = 1000.0
DURATION_S = 1.0
N_SAMPLES = int(round(FS_HZ * DURATION_S))  # 1000

# Generator defaults and ranges (spec section 6.3).
AMPLITUDE_DEFAULT = 1.0
AMPLITUDE_MIN = 0.0
AMPLITUDE_MAX = 5.0
AMPLITUDE_STEP = 0.01

FREQUENCY_DEFAULT = 5.0
FREQUENCY_MIN = 0.5
FREQUENCY_MAX = 50.0
FREQUENCY_STEP = 0.1

PHASE_DEFAULT = 0.0
PHASE_MIN = -math.pi
PHASE_MAX = math.pi
PHASE_STEP = 0.01

WAVEFORM_SINE = "sine"
WAVEFORM_SQUARE = "square"
WAVEFORM_TRIANGLE = "triangle"
WAVEFORM_SAWTOOTH = "sawtooth"
WAVEFORM_NOISE = "noise"
WAVEFORMS = (
    WAVEFORM_SINE,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
    WAVEFORM_SAWTOOTH,
    WAVEFORM_NOISE,
)
PERIODIC_WAVEFORMS = (
    WAVEFORM_SINE,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
    WAVEFORM_SAWTOOTH,
)
WAVEFORM_DEFAULT = WAVEFORM_SINE

SEED_DEFAULT = 1
SEED_MIN = 0
SEED_MAX = 9999
SEED_STEP = 1

# Display precision (spec assumption A17). Phase limits use extra digits
# so the slider can reach ±π rather than a rounded ±3.14.
DISPLAY_DECIMALS = 2
PHASE_DISPLAY_DECIMALS = 4

# Vertical plot band used when amplitude is zero (spec section 6.4).
ZERO_AMPLITUDE_Y_MIN = -1.0
ZERO_AMPLITUDE_Y_MAX = 1.0
Y_MARGIN_FRACTION = 0.1

APP_TITLE = "Signal Analysis Lab"

GENERATOR_NOTE = (
    "A periodic waveform is set by amplitude, frequency, and phase. Amplitude sets height. "
    "Frequency sets how many cycles occur each second. Phase shifts the waveform in time."
)

NOISE_NOTE = (
    "Noise is not periodic. Amplitude sets the scale of the random samples. "
    "The seed repeats the same noise pattern. Fourier series does not apply to noise."
)

PLOT_NOTE = (
    "This plot shows the sampled signal: amplitude versus time. "
    "The sample rate is 1000 Hz, so there are 1000 samples in 1 second."
)

FREQUENCY_NOTE = (
    "This view is the FFT spectrum of the sampled signal. "
    "The horizontal axis is frequency in hertz, from 0 to half the sample rate. "
    "Magnitude is scaled so a sine on an FFT bin shows a peak near its amplitude."
)

FOURIER_NOTE = (
    "Fourier series describes a periodic signal by harmonics of its fundamental. "
    "A pure sine has one harmonic. Square, triangle, and sawtooth waves have several harmonics. "
    "The FFT spectrum is the frequency view of the finite sampled record and is shown for every signal."
)

FOURIER_UNAVAILABLE_NOTE = (
    "Fourier series is not applicable to noise, because noise is not periodic. "
    "Use the FFT spectrum as the frequency view for this signal."
)

VIEW_TIME = "Time domain"
VIEW_FREQUENCY = "Frequency domain"
VIEW_FOURIER = "Fourier series"
