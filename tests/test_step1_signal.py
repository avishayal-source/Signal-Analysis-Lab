"""Unit checks for the step 1 sine, pass-through chain, and parameter clamp."""

from __future__ import annotations

import math

import numpy as np
import pytest

from signal_lab.chain import run_chain
from signal_lab.constants import (
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    DURATION_S,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    FS_HZ,
    N_SAMPLES,
    PHASE_MAX,
    PHASE_MIN,
)
from signal_lab.distortion import pass_through
from signal_lab.generator import generate_sine
from signal_lab.parameters import (
    GeneratorParameters,
    apply_numeric_input,
    clamp,
    parse_numeric,
)


def test_default_sine_length_and_sampling() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    assert record.fs == FS_HZ
    assert record.n_samples == N_SAMPLES
    assert record.t[0] == 0.0
    assert record.t[-1] == pytest.approx((N_SAMPLES - 1) / FS_HZ)
    assert record.t[-1] < DURATION_S


def test_default_sine_starts_at_zero_and_rises() -> None:
    record = generate_sine(1.0, 5.0, 0.0)
    assert record.samples[0] == pytest.approx(0.0, abs=1e-12)
    assert record.samples[1] > 0.0
    expected = np.sin(2.0 * np.pi * 5.0 * record.t)
    np.testing.assert_allclose(record.samples, expected, atol=1e-12)
    # Five cycles in 1 s: peaks near amplitude 1.
    assert np.max(record.samples) == pytest.approx(1.0, abs=1e-3)
    assert np.min(record.samples) == pytest.approx(-1.0, abs=1e-3)


def test_amplitude_zero_is_flat_zero() -> None:
    record = generate_sine(0.0, 5.0, 0.0)
    np.testing.assert_allclose(record.samples, 0.0, atol=0.0)
    chained = run_chain(GeneratorParameters(amplitude=0.0, frequency=5.0, phase=0.0))
    np.testing.assert_allclose(chained.samples, 0.0, atol=0.0)


def test_phase_pi_over_two_is_cosine() -> None:
    amplitude = 1.0
    frequency = 5.0
    record = generate_sine(amplitude, frequency, math.pi / 2.0)
    cosine = amplitude * np.cos(2.0 * np.pi * frequency * record.t)
    np.testing.assert_allclose(record.samples, cosine, atol=1e-12)
    assert record.samples[0] == pytest.approx(amplitude, abs=1e-12)


def test_pass_through_preserves_generator_output() -> None:
    source = generate_sine(1.5, 7.0, 0.3)
    output = pass_through(source)
    np.testing.assert_array_equal(output.samples, source.samples)
    np.testing.assert_array_equal(output.t, source.t)
    assert output.fs == source.fs
    chained = run_chain(GeneratorParameters(amplitude=1.5, frequency=7.0, phase=0.3))
    np.testing.assert_allclose(chained.samples, source.samples, atol=1e-12)


def test_clamp_limits() -> None:
    assert clamp(-1.0, AMPLITUDE_MIN, AMPLITUDE_MAX) == AMPLITUDE_MIN
    assert clamp(9.0, AMPLITUDE_MIN, AMPLITUDE_MAX) == AMPLITUDE_MAX
    assert clamp(0.4, FREQUENCY_MIN, FREQUENCY_MAX) == FREQUENCY_MIN
    assert clamp(80.0, FREQUENCY_MIN, FREQUENCY_MAX) == FREQUENCY_MAX
    assert clamp(-10.0, PHASE_MIN, PHASE_MAX) == PHASE_MIN
    assert clamp(10.0, PHASE_MIN, PHASE_MAX) == PHASE_MAX
    assert clamp(1.25, AMPLITUDE_MIN, AMPLITUDE_MAX) == 1.25


def test_out_of_range_numeric_input_clamps() -> None:
    assert apply_numeric_input("-3", 1.0, AMPLITUDE_MIN, AMPLITUDE_MAX) == AMPLITUDE_MIN
    assert apply_numeric_input("12.5", 1.0, AMPLITUDE_MIN, AMPLITUDE_MAX) == AMPLITUDE_MAX
    assert apply_numeric_input("0.1", 5.0, FREQUENCY_MIN, FREQUENCY_MAX) == FREQUENCY_MIN
    assert apply_numeric_input("99", 5.0, FREQUENCY_MIN, FREQUENCY_MAX) == FREQUENCY_MAX
    assert apply_numeric_input("-4", 0.0, PHASE_MIN, PHASE_MAX) == PHASE_MIN
    assert apply_numeric_input("4", 0.0, PHASE_MIN, PHASE_MAX) == PHASE_MAX


def test_non_numeric_input_keeps_previous_value() -> None:
    assert parse_numeric("abc") is None
    assert parse_numeric("") is None
    assert apply_numeric_input("not a number", 1.25, AMPLITUDE_MIN, AMPLITUDE_MAX) == 1.25
    assert apply_numeric_input("  ", 5.0, FREQUENCY_MIN, FREQUENCY_MAX) == 5.0


def test_generator_parameters_clamp_and_reset() -> None:
    params = GeneratorParameters(amplitude=20.0, frequency=0.0, phase=8.0)
    params.clamp_all()
    assert params.amplitude == AMPLITUDE_MAX
    assert params.frequency == FREQUENCY_MIN
    assert params.phase == PHASE_MAX
    params.reset()
    assert params.amplitude == 1.0
    assert params.frequency == 5.0
    assert params.phase == 0.0
