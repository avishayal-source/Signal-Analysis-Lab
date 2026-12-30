"""Fixed sampling constants, generator limits, and on-screen teaching notes."""

from __future__ import annotations

import math

# Sampling model (spec section 5). Not user-editable in step 1.
FS_HZ = 1000.0
DURATION_S = 1.0
N_SAMPLES = int(round(FS_HZ * DURATION_S))  # 1000
NYQUIST_HZ = FS_HZ / 2.0
MAX_VIEW_SAMPLES = 20000
CHIRP_SWEEP_S = 1.0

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
    "This plot shows the sampled signal: amplitude versus time. Scroll or pan left "
    "or right and the waveform continues at 1000 Hz. The opening window shows a "
    "readable stretch of a periodic wave, or the part of the record where a pulse "
    "or decay is present. The gray trace is the filter input. The light trace is "
    "the filter output that the analyzer measures."
)

FREQUENCY_NOTE = (
    "This view is the FFT spectrum of the samples currently shown in the time window. "
    "The gray trace is the filter input. The red trace is the filter output. "
    "The horizontal axis is frequency in hertz. The view opens on the band that "
    "contains the signal energy, with a small margin."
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
    "over 1 second. Scrolling keeps that same sweep rate, so the frequency continues "
    "past the launch window. The FFT shows energy spread across the visible band."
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
VIEW_MAGNITUDE = "Magnitude response"
VIEW_PHASE = "Phase response"

FILTER_BYPASS = "bypass"
FILTER_MOVING_AVERAGE = "moving average"
FILTER_FIR = "FIR window"
FILTER_BUTTERWORTH = "Butterworth"
FILTER_TYPES = (
    FILTER_BYPASS,
    FILTER_MOVING_AVERAGE,
    FILTER_FIR,
    FILTER_BUTTERWORTH,
)
FILTER_TYPE_DEFAULT = FILTER_BYPASS

RESPONSE_LOWPASS = "low-pass"
RESPONSE_HIGHPASS = "high-pass"
RESPONSE_BANDPASS = "band-pass"
RESPONSE_BANDSTOP = "band-stop"
RESPONSE_TYPES = (
    RESPONSE_LOWPASS,
    RESPONSE_HIGHPASS,
    RESPONSE_BANDPASS,
    RESPONSE_BANDSTOP,
)
RESPONSE_DEFAULT = RESPONSE_LOWPASS

WINDOW_RECTANGULAR = "rectangular"
WINDOW_HANN = "Hann"
WINDOW_HAMMING = "Hamming"
FIR_WINDOWS = (WINDOW_RECTANGULAR, WINDOW_HANN, WINDOW_HAMMING)
FIR_WINDOW_DEFAULT = WINDOW_HAMMING

CUTOFF_DEFAULT = 40.0
CUTOFF_MIN = 1.0
CUTOFF_MAX = 490.0
CUTOFF_STEP = 1.0
BAND_LOW_DEFAULT = 20.0
BAND_HIGH_DEFAULT = 80.0
BAND_EDGE_MIN_GAP = 1.0

FIR_LENGTH_DEFAULT = 51
FIR_LENGTH_MIN = 5
FIR_LENGTH_MAX = 201
FIR_LENGTH_STEP = 2

BUTTERWORTH_ORDER_DEFAULT = 4
BUTTERWORTH_ORDER_MIN = 1
BUTTERWORTH_ORDER_MAX = 8
BUTTERWORTH_ORDER_STEP = 1

MOVING_AVERAGE_LENGTH_DEFAULT = 11
MOVING_AVERAGE_LENGTH_MIN = 1
MOVING_AVERAGE_LENGTH_MAX = 101
MOVING_AVERAGE_LENGTH_STEP = 1

FILTER_LEAD_IN_MIN = 256
FILTER_LEAD_IN_MAX = 4000

INPUT_COLOR = "#bbbbbb"
OUTPUT_COLOR = "#f2f2f2"
MAGNITUDE_COLOR = "#ff7f0e"
PHASE_COLOR = "#17becf"

TIME_MEASUREMENT_NOTE = (
    "Measurements use the filter output currently shown in the time window. "
    "Mean is the average sample. RMS is the square root of the mean square. "
    "Energy is the sum of squares. Crest factor is peak / RMS."
)

FREQUENCY_MEASUREMENT_NOTE = (
    "Frequency measurements use the filter output in the visible time window. "
    "Dominant frequency is the strongest non-DC FFT bin. Harmonics use one periodic "
    "source frequency when available; otherwise the dominant frequency. THD compares "
    "higher harmonics with the fundamental."
)

CURSOR_NOTE = (
    "Drag cursors A and B. Readouts use the nearest visible sample or FFT bin of "
    "the filter output. Delta is B minus A."
)

FILTER_NOTE = (
    "The filter stage shapes the composite generator output. Bypass leaves the "
    "signal unchanged. A moving average is a low-pass smoother. FIR and Butterworth "
    "filters can be low-pass, high-pass, band-pass, or band-stop."
)

MOVING_AVERAGE_NOTE = (
    "A moving average replaces each sample with the mean of the last few samples. "
    "It is a low-pass smoother. High-pass, band-pass, and band-stop do not apply."
)

BYPASS_NOTE = (
    "Bypass is pass-through: the filter output equals the composite input. "
    "Magnitude is 1 and phase is 0 at every frequency."
)

MAGNITUDE_NOTE = (
    "Magnitude response shows how strongly the current filter passes each frequency. "
    "A value near 1 means that frequency is kept. A value near 0 means it is removed. "
    "A narrow filter opens zoomed to the transition and the nearby pass and stop bands."
)

PHASE_NOTE = (
    "Phase response shows the phase shift, in radians, that the current filter "
    "applies at each frequency. Bypass has phase 0. The frequency axis follows the "
    "same zoom as the magnitude response."
)

RESPONSE_UNAVAILABLE_NOTE = (
    "This filter type does not use that response. Choose FIR or Butterworth to "
    "select high-pass, band-pass, or band-stop."
)

TIME_CURSOR_A_POS = 0.20
TIME_CURSOR_B_POS = 0.40
FREQUENCY_CURSOR_A_POS = 5.0
FREQUENCY_CURSOR_B_POS = 50.0
TIME_CURSOR_A_COLOR = "#e377c2"
TIME_CURSOR_B_COLOR = "#17becf"
FREQUENCY_CURSOR_A_COLOR = "#e377c2"
FREQUENCY_CURSOR_B_COLOR = "#17becf"
