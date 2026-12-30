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
WAVEFORM_CHIRP = "chirp"
WAVEFORM_PULSE = "pulse train"
WAVEFORM_DECAY = "exponential decay"
WAVEFORM_GAUSSIAN = "Gaussian pulse"
WAVEFORM_DAMPED = "damped sinusoid"
WAVEFORMS = (
    WAVEFORM_SINE,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
    WAVEFORM_SAWTOOTH,
    WAVEFORM_NOISE,
    WAVEFORM_CHIRP,
    WAVEFORM_PULSE,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_DAMPED,
)
PERIODIC_WAVEFORMS = (
    WAVEFORM_SINE,
    WAVEFORM_SQUARE,
    WAVEFORM_TRIANGLE,
    WAVEFORM_SAWTOOTH,
    WAVEFORM_PULSE,
)
WAVEFORM_DEFAULT = WAVEFORM_SINE

COMBINE_ADD = "add"
COMBINE_SUBTRACT = "subtract"
COMBINE_MULTIPLY = "multiply"
COMBINE_MODES = (COMBINE_ADD, COMBINE_SUBTRACT, COMBINE_MULTIPLY)
MAX_SOURCES = 4

CHIRP_END_DEFAULT = 40.0
DUTY_DEFAULT = 0.20
DUTY_MIN = 0.05
DUTY_MAX = 0.95
DUTY_STEP = 0.01
DECAY_DEFAULT = 3.0
DECAY_MIN = 0.1
DECAY_MAX = 20.0
DECAY_STEP = 0.1
CENTER_DEFAULT = 0.5
CENTER_MIN = 0.0
CENTER_MAX = 1.0
CENTER_STEP = 0.01
WIDTH_DEFAULT = 0.05
WIDTH_MIN = 0.01
WIDTH_MAX = 0.30
WIDTH_STEP = 0.01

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
    "Frequency sets how many cycles occur each second. Phase shifts the waveform in time. "
    "Each source has its own enable control and parameters."
)

NOISE_NOTE = (
    "Noise is not periodic. Amplitude sets the scale of the random samples. "
    "The seed repeats the same noise pattern. Fourier series does not apply to noise."
)

PLOT_NOTE = (
    "This plot shows the sampled signal for each enabled source and for the composite: "
    "amplitude versus time. The sample rate is 1000 Hz, so there are 1000 samples in 1 second."
)

FREQUENCY_NOTE = (
    "This view is the FFT spectrum of each enabled source and of the composite signal. "
    "The horizontal axis is frequency in hertz, from 0 to half the sample rate. "
    "Magnitude is scaled so a sine on an FFT bin shows a peak near its amplitude."
)

SOURCE_COLORS = ("#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd")
COMPOSITE_COLOR = "#f2f2f2"

FOURIER_NOTE = (
    "Fourier series describes a periodic signal by harmonics of its fundamental. "
    "A pure sine has one harmonic. Square, triangle, sawtooth, and pulse trains have several harmonics. "
    "The FFT spectrum is the frequency view of the finite sampled record and is shown for every signal."
)

FOURIER_UNAVAILABLE_NOTE = (
    "Fourier series is not applicable. Use it when one enabled source is periodic. "
    "Noise, chirps, decaying pulses, and a composite of several sources are read in the FFT view."
)

CHIRP_NOTE = (
    "A linear chirp starts at one frequency and moves steadily to an end frequency "
    "across the 1 second record. The FFT shows energy spread across that band."
)

PULSE_NOTE = (
    "A pulse train repeats on and off pulses. Frequency sets how often a pulse starts. "
    "Duty cycle sets the fraction of each period that stays high."
)

DECAY_NOTE = (
    "Exponential decay falls from its starting amplitude. A larger decay rate reaches "
    "a small value sooner. The spectrum is broad because the signal is not periodic."
)

GAUSSIAN_NOTE = (
    "A Gaussian pulse is a smooth bump. Center sets where the peak occurs. "
    "Width sets how wide the bump is in seconds."
)

DAMPED_NOTE = (
    "A damped sinusoid is a sine wave multiplied by an exponential envelope. "
    "Frequency sets the oscillation. Decay sets how quickly the envelope shrinks."
)

COMPOSITE_NOTE = (
    "Enable the sources you want. Add sums them, subtract removes later sources "
    "from the first enabled source, and multiply forms a sample-by-sample product. "
    "Colored traces are the individual sources. The black trace is the composite."
)

VIEW_TIME = "Time domain"
VIEW_FREQUENCY = "Frequency domain"
VIEW_FOURIER = "Fourier series"

TIME_MEASUREMENT_NOTE = (
    "Mean is the average sample. RMS is the square root of the mean square. "
    "Energy is the sum of squares. Crest factor is peak / RMS."
)

FREQUENCY_MEASUREMENT_NOTE = (
    "Dominant frequency is the strongest non-DC FFT bin. Harmonics use one periodic "
    "source frequency when available; otherwise the dominant frequency. THD compares "
    "higher harmonics with the fundamental."
)

CURSOR_NOTE = (
    "Drag cursors A and B. Readouts use the nearest sample or FFT bin. "
    "Delta is B minus A."
)

TIME_CURSOR_A_POS = 0.20
TIME_CURSOR_B_POS = 0.40
FREQUENCY_CURSOR_A_POS = 5.0
FREQUENCY_CURSOR_B_POS = 50.0
TIME_CURSOR_A_COLOR = "#e377c2"
TIME_CURSOR_B_COLOR = "#17becf"
FREQUENCY_CURSOR_A_COLOR = "#e377c2"
FREQUENCY_CURSOR_B_COLOR = "#17becf"
