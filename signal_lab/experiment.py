"""Experiment record, validation, and JSON serialization.

Validation rejects invalid records as a whole. Values are never clamped
or silently repaired.
"""

from __future__ import annotations

import json
import math
from copy import deepcopy
from dataclasses import dataclass

from signal_lab.constants import (
    AMPLITUDE_MAX,
    AMPLITUDE_MIN,
    BAND_EDGE_MIN_GAP,
    BUTTERWORTH_ORDER_MAX,
    BUTTERWORTH_ORDER_MIN,
    CENTER_MAX,
    CENTER_MIN,
    COMBINE_MODES,
    CUTOFF_MAX,
    CUTOFF_MIN,
    DECAY_MAX,
    DECAY_MIN,
    DURATION_S,
    DUTY_MAX,
    DUTY_MIN,
    FILTER_TYPES,
    FIR_LENGTH_MAX,
    FIR_LENGTH_MIN,
    FIR_WINDOWS,
    FREQUENCY_CURSOR_A_POS,
    FREQUENCY_CURSOR_B_POS,
    FREQUENCY_MAX,
    FREQUENCY_MIN,
    FS_HZ,
    MAX_SOURCES,
    MOVING_AVERAGE_LENGTH_MAX,
    MOVING_AVERAGE_LENGTH_MIN,
    N_SAMPLES,
    PHASE_MAX,
    PHASE_MIN,
    RESPONSE_TYPES,
    SEED_MAX,
    SEED_MIN,
    TIME_CURSOR_A_POS,
    TIME_CURSOR_B_POS,
    VIEW_FOURIER,
    VIEW_FREQUENCY,
    VIEW_MAGNITUDE,
    VIEW_PHASE,
    VIEW_TIME,
    WAVEFORMS,
    WIDTH_MAX,
    WIDTH_MIN,
)
from signal_lab.filter_parameters import FilterParameters
from signal_lab.parameters import CompositeParameters, GeneratorParameters

SCHEMA_VERSION = 1
ANALYZER_VIEWS = (
    VIEW_TIME,
    VIEW_FREQUENCY,
    VIEW_FOURIER,
    VIEW_MAGNITUDE,
    VIEW_PHASE,
)

SOURCE_FIELDS = (
    "waveform",
    "amplitude",
    "frequency",
    "phase",
    "seed",
    "enabled",
    "end_frequency",
    "duty",
    "decay",
    "center",
    "width",
)
FILTER_FIELDS = (
    "filter_type",
    "response",
    "cutoff_hz",
    "band_low_hz",
    "band_high_hz",
    "fir_length",
    "fir_window",
    "butterworth_order",
    "moving_average_length",
)
SAMPLING_FIELDS = ("sample_rate_hz", "duration_s", "n_samples")
CURSOR_FIELDS = ("time_a", "time_b", "frequency_a", "frequency_b")
RECORD_FIELDS = (
    "schema_version",
    "name",
    "sources",
    "combine_mode",
    "sampling",
    "filter",
    "analyzer_view",
    "cursors",
)


class ExperimentError(ValueError):
    """Raised when an experiment record or JSON document is invalid."""


@dataclass
class SamplingSettings:
    sample_rate_hz: float = FS_HZ
    duration_s: float = DURATION_S
    n_samples: int = N_SAMPLES


@dataclass
class CursorPositions:
    time_a: float = TIME_CURSOR_A_POS
    time_b: float = TIME_CURSOR_B_POS
    frequency_a: float = FREQUENCY_CURSOR_A_POS
    frequency_b: float = FREQUENCY_CURSOR_B_POS


@dataclass
class Experiment:
    """Saved lab state that can reproduce the same samples."""

    schema_version: int
    name: str
    sources: list[GeneratorParameters]
    combine_mode: str
    sampling: SamplingSettings
    filter: FilterParameters
    analyzer_view: str
    cursors: CursorPositions

    def copy(self) -> Experiment:
        return Experiment(
            schema_version=self.schema_version,
            name=self.name,
            sources=deepcopy(self.sources),
            combine_mode=self.combine_mode,
            sampling=SamplingSettings(
                sample_rate_hz=self.sampling.sample_rate_hz,
                duration_s=self.sampling.duration_s,
                n_samples=self.sampling.n_samples,
            ),
            filter=deepcopy(self.filter),
            analyzer_view=self.analyzer_view,
            cursors=CursorPositions(
                time_a=self.cursors.time_a,
                time_b=self.cursors.time_b,
                frequency_a=self.cursors.frequency_a,
                frequency_b=self.cursors.frequency_b,
            ),
        )


def default_sampling() -> SamplingSettings:
    return SamplingSettings(
        sample_rate_hz=FS_HZ,
        duration_s=DURATION_S,
        n_samples=N_SAMPLES,
    )


def default_cursors() -> CursorPositions:
    return CursorPositions()


def copy_source(source: GeneratorParameters) -> GeneratorParameters:
    return GeneratorParameters(
        waveform=source.waveform,
        amplitude=source.amplitude,
        frequency=source.frequency,
        phase=source.phase,
        seed=source.seed,
        enabled=source.enabled,
        end_frequency=source.end_frequency,
        duty=source.duty,
        decay=source.decay,
        center=source.center,
        width=source.width,
    )


def copy_filter(params: FilterParameters) -> FilterParameters:
    return FilterParameters(
        filter_type=params.filter_type,
        response=params.response,
        cutoff_hz=params.cutoff_hz,
        band_low_hz=params.band_low_hz,
        band_high_hz=params.band_high_hz,
        fir_length=params.fir_length,
        fir_window=params.fir_window,
        butterworth_order=params.butterworth_order,
        moving_average_length=params.moving_average_length,
    )


def experiment_from_lab(
    name: str,
    composite: CompositeParameters,
    filter_params: FilterParameters,
    analyzer_view: str,
    cursors: CursorPositions,
    sampling: SamplingSettings | None = None,
) -> Experiment:
    """Build a record from the current lab controls."""
    record = Experiment(
        schema_version=SCHEMA_VERSION,
        name=name,
        sources=[copy_source(source) for source in composite.sources],
        combine_mode=composite.mode,
        sampling=default_sampling() if sampling is None else sampling,
        filter=copy_filter(filter_params),
        analyzer_view=analyzer_view,
        cursors=CursorPositions(
            time_a=cursors.time_a,
            time_b=cursors.time_b,
            frequency_a=cursors.frequency_a,
            frequency_b=cursors.frequency_b,
        ),
    )
    validate_experiment(record)
    return record


def composite_from_experiment(experiment: Experiment) -> CompositeParameters:
    return CompositeParameters(
        sources=[copy_source(source) for source in experiment.sources],
        mode=experiment.combine_mode,
    )


def experiment_to_dict(experiment: Experiment) -> dict:
    return {
        "schema_version": experiment.schema_version,
        "name": experiment.name,
        "sources": [_source_to_dict(source) for source in experiment.sources],
        "combine_mode": experiment.combine_mode,
        "sampling": {
            "sample_rate_hz": experiment.sampling.sample_rate_hz,
            "duration_s": experiment.sampling.duration_s,
            "n_samples": experiment.sampling.n_samples,
        },
        "filter": {
            "filter_type": experiment.filter.filter_type,
            "response": experiment.filter.response,
            "cutoff_hz": experiment.filter.cutoff_hz,
            "band_low_hz": experiment.filter.band_low_hz,
            "band_high_hz": experiment.filter.band_high_hz,
            "fir_length": experiment.filter.fir_length,
            "fir_window": experiment.filter.fir_window,
            "butterworth_order": experiment.filter.butterworth_order,
            "moving_average_length": experiment.filter.moving_average_length,
        },
        "analyzer_view": experiment.analyzer_view,
        "cursors": {
            "time_a": experiment.cursors.time_a,
            "time_b": experiment.cursors.time_b,
            "frequency_a": experiment.cursors.frequency_a,
            "frequency_b": experiment.cursors.frequency_b,
        },
    }


def experiment_to_json(experiment: Experiment) -> str:
    validate_experiment(experiment)
    return json.dumps(experiment_to_dict(experiment), indent=2, sort_keys=False) + "\n"


def experiment_from_json(text: str) -> Experiment:
    """Parse JSON and return a validated experiment. Reject the whole document on error."""
    if not isinstance(text, str):
        raise ExperimentError("Experiment JSON must be text.")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ExperimentError(f"Invalid JSON: {exc.msg}.") from exc
    return experiment_from_dict(payload)


def experiment_from_dict(payload: object) -> Experiment:
    data = _require_object(payload, "experiment")
    _require_fields(data, RECORD_FIELDS, "experiment")
    schema_version = _require_int(data["schema_version"], "schema_version")
    if schema_version != SCHEMA_VERSION:
        raise ExperimentError(
            f"Unsupported schema version {schema_version}. Expected {SCHEMA_VERSION}."
        )
    name = _require_name(data["name"])
    sources = _parse_sources(data["sources"])
    combine_mode = _require_choice(data["combine_mode"], COMBINE_MODES, "combine_mode")
    sampling = _parse_sampling(data["sampling"])
    filter_params = _parse_filter(data["filter"])
    analyzer_view = _require_choice(data["analyzer_view"], ANALYZER_VIEWS, "analyzer_view")
    cursors = _parse_cursors(data["cursors"])
    experiment = Experiment(
        schema_version=schema_version,
        name=name,
        sources=sources,
        combine_mode=combine_mode,
        sampling=sampling,
        filter=filter_params,
        analyzer_view=analyzer_view,
        cursors=cursors,
    )
    validate_experiment(experiment)
    return experiment


def validate_experiment(experiment: Experiment) -> None:
    """Reject an invalid record. Do not clamp or repair fields."""
    if experiment.schema_version != SCHEMA_VERSION:
        raise ExperimentError(
            f"Unsupported schema version {experiment.schema_version}. Expected {SCHEMA_VERSION}."
        )
    _require_name(experiment.name)
    if not isinstance(experiment.sources, list) or not experiment.sources:
        raise ExperimentError("sources must be a non-empty list.")
    if len(experiment.sources) > MAX_SOURCES:
        raise ExperimentError(f"An experiment can contain at most {MAX_SOURCES} sources.")
    for index, source in enumerate(experiment.sources):
        _validate_source_object(source, index)
    if experiment.combine_mode not in COMBINE_MODES:
        raise ExperimentError(f"Unknown combine mode {experiment.combine_mode!r}.")
    _validate_sampling_object(experiment.sampling)
    _validate_filter_object(experiment.filter)
    if experiment.analyzer_view not in ANALYZER_VIEWS:
        raise ExperimentError(f"Unknown analyzer view {experiment.analyzer_view!r}.")
    _validate_cursors_object(experiment.cursors)


def _source_to_dict(source: GeneratorParameters) -> dict:
    return {
        "waveform": source.waveform,
        "amplitude": source.amplitude,
        "frequency": source.frequency,
        "phase": source.phase,
        "seed": source.seed,
        "enabled": source.enabled,
        "end_frequency": source.end_frequency,
        "duty": source.duty,
        "decay": source.decay,
        "center": source.center,
        "width": source.width,
    }


def _parse_sources(value: object) -> list[GeneratorParameters]:
    if not isinstance(value, list):
        raise ExperimentError("sources must be a list.")
    if not value:
        raise ExperimentError("sources must contain at least one source.")
    if len(value) > MAX_SOURCES:
        raise ExperimentError(f"An experiment can contain at most {MAX_SOURCES} sources.")
    sources: list[GeneratorParameters] = []
    for index, item in enumerate(value):
        data = _require_object(item, f"sources[{index}]")
        _require_fields(data, SOURCE_FIELDS, f"sources[{index}]")
        source = GeneratorParameters(
            waveform=_require_choice(data["waveform"], WAVEFORMS, f"sources[{index}].waveform"),
            amplitude=_require_float(
                data["amplitude"],
                f"sources[{index}].amplitude",
                AMPLITUDE_MIN,
                AMPLITUDE_MAX,
            ),
            frequency=_require_float(
                data["frequency"],
                f"sources[{index}].frequency",
                FREQUENCY_MIN,
                FREQUENCY_MAX,
            ),
            phase=_require_float(
                data["phase"],
                f"sources[{index}].phase",
                PHASE_MIN,
                PHASE_MAX,
            ),
            seed=_require_int(
                data["seed"],
                f"sources[{index}].seed",
                SEED_MIN,
                SEED_MAX,
            ),
            enabled=_require_bool(data["enabled"], f"sources[{index}].enabled"),
            end_frequency=_require_float(
                data["end_frequency"],
                f"sources[{index}].end_frequency",
                FREQUENCY_MIN,
                FREQUENCY_MAX,
            ),
            duty=_require_float(
                data["duty"],
                f"sources[{index}].duty",
                DUTY_MIN,
                DUTY_MAX,
            ),
            decay=_require_float(
                data["decay"],
                f"sources[{index}].decay",
                DECAY_MIN,
                DECAY_MAX,
            ),
            center=_require_float(
                data["center"],
                f"sources[{index}].center",
                CENTER_MIN,
                CENTER_MAX,
            ),
            width=_require_float(
                data["width"],
                f"sources[{index}].width",
                WIDTH_MIN,
                WIDTH_MAX,
            ),
        )
        sources.append(source)
    return sources


def _parse_sampling(value: object) -> SamplingSettings:
    data = _require_object(value, "sampling")
    _require_fields(data, SAMPLING_FIELDS, "sampling")
    sample_rate_hz = _require_float(data["sample_rate_hz"], "sampling.sample_rate_hz")
    duration_s = _require_float(data["duration_s"], "sampling.duration_s")
    n_samples = _require_int(data["n_samples"], "sampling.n_samples")
    sampling = SamplingSettings(
        sample_rate_hz=sample_rate_hz,
        duration_s=duration_s,
        n_samples=n_samples,
    )
    _validate_sampling_object(sampling)
    return sampling


def _parse_filter(value: object) -> FilterParameters:
    data = _require_object(value, "filter")
    _require_fields(data, FILTER_FIELDS, "filter")
    params = FilterParameters(
        filter_type=_require_choice(data["filter_type"], FILTER_TYPES, "filter.filter_type"),
        response=_require_choice(data["response"], RESPONSE_TYPES, "filter.response"),
        cutoff_hz=_require_float(data["cutoff_hz"], "filter.cutoff_hz", CUTOFF_MIN, CUTOFF_MAX),
        band_low_hz=_require_float(data["band_low_hz"], "filter.band_low_hz", CUTOFF_MIN, CUTOFF_MAX),
        band_high_hz=_require_float(
            data["band_high_hz"], "filter.band_high_hz", CUTOFF_MIN, CUTOFF_MAX
        ),
        fir_length=_require_int(
            data["fir_length"], "filter.fir_length", FIR_LENGTH_MIN, FIR_LENGTH_MAX
        ),
        fir_window=_require_choice(data["fir_window"], FIR_WINDOWS, "filter.fir_window"),
        butterworth_order=_require_int(
            data["butterworth_order"],
            "filter.butterworth_order",
            BUTTERWORTH_ORDER_MIN,
            BUTTERWORTH_ORDER_MAX,
        ),
        moving_average_length=_require_int(
            data["moving_average_length"],
            "filter.moving_average_length",
            MOVING_AVERAGE_LENGTH_MIN,
            MOVING_AVERAGE_LENGTH_MAX,
        ),
    )
    _validate_filter_object(params)
    return params


def _parse_cursors(value: object) -> CursorPositions:
    data = _require_object(value, "cursors")
    _require_fields(data, CURSOR_FIELDS, "cursors")
    cursors = CursorPositions(
        time_a=_require_float(data["time_a"], "cursors.time_a"),
        time_b=_require_float(data["time_b"], "cursors.time_b"),
        frequency_a=_require_float(data["frequency_a"], "cursors.frequency_a"),
        frequency_b=_require_float(data["frequency_b"], "cursors.frequency_b"),
    )
    _validate_cursors_object(cursors)
    return cursors


def _validate_source_object(source: object, index: int) -> None:
    if not isinstance(source, GeneratorParameters):
        raise ExperimentError(f"sources[{index}] must be a generator source.")
    label = f"sources[{index}]"
    _require_choice(source.waveform, WAVEFORMS, f"{label}.waveform")
    _require_float(source.amplitude, f"{label}.amplitude", AMPLITUDE_MIN, AMPLITUDE_MAX)
    _require_float(source.frequency, f"{label}.frequency", FREQUENCY_MIN, FREQUENCY_MAX)
    _require_float(source.phase, f"{label}.phase", PHASE_MIN, PHASE_MAX)
    _require_int(source.seed, f"{label}.seed", SEED_MIN, SEED_MAX)
    _require_bool(source.enabled, f"{label}.enabled")
    _require_float(source.end_frequency, f"{label}.end_frequency", FREQUENCY_MIN, FREQUENCY_MAX)
    _require_float(source.duty, f"{label}.duty", DUTY_MIN, DUTY_MAX)
    _require_float(source.decay, f"{label}.decay", DECAY_MIN, DECAY_MAX)
    _require_float(source.center, f"{label}.center", CENTER_MIN, CENTER_MAX)
    _require_float(source.width, f"{label}.width", WIDTH_MIN, WIDTH_MAX)


def _validate_sampling_object(sampling: object) -> None:
    if not isinstance(sampling, SamplingSettings):
        raise ExperimentError("sampling must contain sample rate, duration, and sample count.")
    rate = _require_float(sampling.sample_rate_hz, "sampling.sample_rate_hz")
    duration = _require_float(sampling.duration_s, "sampling.duration_s")
    count = _require_int(sampling.n_samples, "sampling.n_samples")
    if rate != FS_HZ:
        raise ExperimentError(f"sampling.sample_rate_hz must be {FS_HZ:.0f}.")
    if duration != DURATION_S:
        raise ExperimentError(f"sampling.duration_s must be {DURATION_S:.1f}.")
    if count != N_SAMPLES:
        raise ExperimentError(f"sampling.n_samples must be {N_SAMPLES}.")


def _validate_filter_object(params: object) -> None:
    if not isinstance(params, FilterParameters):
        raise ExperimentError("filter must contain the filter settings.")
    _require_choice(params.filter_type, FILTER_TYPES, "filter.filter_type")
    _require_choice(params.response, RESPONSE_TYPES, "filter.response")
    _require_float(params.cutoff_hz, "filter.cutoff_hz", CUTOFF_MIN, CUTOFF_MAX)
    low = _require_float(params.band_low_hz, "filter.band_low_hz", CUTOFF_MIN, CUTOFF_MAX)
    high = _require_float(params.band_high_hz, "filter.band_high_hz", CUTOFF_MIN, CUTOFF_MAX)
    if high < low + BAND_EDGE_MIN_GAP:
        raise ExperimentError(
            "filter.band_high_hz must be at least "
            f"{BAND_EDGE_MIN_GAP:.0f} Hz above filter.band_low_hz."
        )
    length = _require_int(params.fir_length, "filter.fir_length", FIR_LENGTH_MIN, FIR_LENGTH_MAX)
    if length % 2 == 0:
        raise ExperimentError("filter.fir_length must be odd.")
    _require_choice(params.fir_window, FIR_WINDOWS, "filter.fir_window")
    _require_int(
        params.butterworth_order,
        "filter.butterworth_order",
        BUTTERWORTH_ORDER_MIN,
        BUTTERWORTH_ORDER_MAX,
    )
    _require_int(
        params.moving_average_length,
        "filter.moving_average_length",
        MOVING_AVERAGE_LENGTH_MIN,
        MOVING_AVERAGE_LENGTH_MAX,
    )


def _validate_cursors_object(cursors: object) -> None:
    if not isinstance(cursors, CursorPositions):
        raise ExperimentError("cursors must contain time and frequency positions.")
    _require_float(cursors.time_a, "cursors.time_a")
    _require_float(cursors.time_b, "cursors.time_b")
    _require_float(cursors.frequency_a, "cursors.frequency_a")
    _require_float(cursors.frequency_b, "cursors.frequency_b")


def _require_object(value: object, label: str) -> dict:
    if not isinstance(value, dict):
        raise ExperimentError(f"{label} must be an object.")
    return value


def _require_fields(data: dict, fields: tuple[str, ...], label: str) -> None:
    missing = [field for field in fields if field not in data]
    if missing:
        joined = ", ".join(missing)
        raise ExperimentError(f"{label} is missing required field(s): {joined}.")


def _require_name(value: object) -> str:
    if not isinstance(value, str):
        raise ExperimentError("name must be a string.")
    name = value.strip()
    if not name:
        raise ExperimentError("name must not be empty.")
    return name


def _require_choice(value: object, choices: tuple[str, ...], label: str) -> str:
    if not isinstance(value, str):
        raise ExperimentError(f"{label} must be a string.")
    if value not in choices:
        raise ExperimentError(f"Unknown {label} {value!r}.")
    return value


def _require_bool(value: object, label: str) -> bool:
    if not isinstance(value, bool):
        raise ExperimentError(f"{label} must be true or false.")
    return value


def _require_float(
    value: object,
    label: str,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExperimentError(f"{label} must be a number.")
    number = float(value)
    if not math.isfinite(number):
        raise ExperimentError(f"{label} must be a finite number.")
    if minimum is not None and number < minimum:
        raise ExperimentError(f"{label} is out of range.")
    if maximum is not None and number > maximum:
        raise ExperimentError(f"{label} is out of range.")
    return number


def _require_int(
    value: object,
    label: str,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExperimentError(f"{label} must be an integer.")
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ExperimentError(f"{label} must be an integer.")
        number = int(value)
    else:
        number = int(value)
    if minimum is not None and number < minimum:
        raise ExperimentError(f"{label} is out of range.")
    if maximum is not None and number > maximum:
        raise ExperimentError(f"{label} is out of range.")
    return number
