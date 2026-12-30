"""Experiment save, load, JSON, and CSV checks using a temporary database."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from signal_lab.chain import evaluate_chain
from signal_lab.constants import (
    FILTER_FIR,
    RESPONSE_LOWPASS,
    VIEW_FREQUENCY,
    WAVEFORM_NOISE,
    WAVEFORM_SINE,
)
from signal_lab.experiment import (
    CursorPositions,
    ExperimentError,
    composite_from_experiment,
    experiment_from_json,
    experiment_from_lab,
    experiment_to_json,
)
from signal_lab.experiment_csv import chain_result_csv, visible_samples_csv
from signal_lab.experiment_store import ExperimentStore
from signal_lab.filter_parameters import FilterParameters
from signal_lab.parameters import CompositeParameters, GeneratorParameters, default_source
from signal_lab.timebase import times_covering

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from signal_lab.window import MainWindow


def _noise_composite(seed: int = 17, amplitude: float = 1.5) -> CompositeParameters:
    source = GeneratorParameters(
        waveform=WAVEFORM_NOISE,
        amplitude=amplitude,
        seed=seed,
        enabled=True,
    )
    disabled = default_source(1)
    return CompositeParameters(sources=[source, disabled], mode="add")


def _noise_experiment(name: str = "Noise demo", seed: int = 17) -> object:
    composite = _noise_composite(seed=seed)
    filters = FilterParameters(filter_type=FILTER_FIR, response=RESPONSE_LOWPASS, cutoff_hz=40.0)
    return experiment_from_lab(
        name=name,
        composite=composite,
        filter_params=filters,
        analyzer_view=VIEW_FREQUENCY,
        cursors=CursorPositions(time_a=0.25, time_b=0.55, frequency_a=12.0, frequency_b=80.0),
    )


def _valid_payload() -> dict:
    return json.loads(experiment_to_json(_noise_experiment()))


@pytest.fixture
def store(tmp_path: Path) -> ExperimentStore:
    database = ExperimentStore(tmp_path / "lab-experiments.sqlite")
    yield database
    database.close()


def test_save_and_load_reproduces_noise_samples(store: ExperimentStore) -> None:
    experiment = _noise_experiment(seed=23)
    store.save(experiment)
    loaded = store.get("Noise demo")
    times = times_covering(0.0, 1.0)
    original = evaluate_chain(
        composite_from_experiment(experiment),
        experiment.filter,
        times=times,
    )
    restored = evaluate_chain(
        composite_from_experiment(loaded),
        loaded.filter,
        times=times,
    )
    np.testing.assert_array_equal(original.sources[0][1].samples, restored.sources[0][1].samples)
    np.testing.assert_array_equal(original.input_record.samples, restored.input_record.samples)
    np.testing.assert_array_equal(original.output_record.samples, restored.output_record.samples)
    assert loaded.sources[0].seed == 23
    assert loaded.analyzer_view == VIEW_FREQUENCY
    assert loaded.cursors.time_a == pytest.approx(0.25)
    assert loaded.sampling.sample_rate_hz == 1000.0
    assert loaded.sampling.duration_s == 1.0
    assert loaded.sampling.n_samples == 1000


def test_rename_duplicate_and_delete(store: ExperimentStore) -> None:
    store.save(_noise_experiment("Trial"))
    renamed = store.rename("Trial", "Classroom")
    assert renamed.name == "Classroom"
    assert store.list_names() == ["Classroom"]

    copy = store.duplicate("Classroom")
    assert copy.name == "Classroom copy"
    assert store.list_names() == ["Classroom", "Classroom copy"]
    second = store.duplicate("Classroom")
    assert second.name == "Classroom copy 2"

    store.delete("Classroom copy")
    assert store.list_names() == ["Classroom", "Classroom copy 2"]
    store.delete("Classroom")
    store.delete("Classroom copy 2")
    assert store.list_names() == []


def test_json_round_trip(store: ExperimentStore, tmp_path: Path) -> None:
    original = _noise_experiment("JSON demo", seed=9)
    store.save(original)
    exported = store.export_json("JSON demo")
    path = tmp_path / "experiment.json"
    path.write_text(exported, encoding="utf-8")

    other = ExperimentStore(tmp_path / "other.sqlite")
    try:
        imported = other.import_json(path.read_text(encoding="utf-8"))
        restored = experiment_from_json(other.export_json(imported.name))
    finally:
        other.close()

    assert restored.name == original.name
    assert restored.sources[0].waveform == WAVEFORM_NOISE
    assert restored.sources[0].seed == 9
    assert restored.filter.filter_type == FILTER_FIR
    assert restored.analyzer_view == VIEW_FREQUENCY
    times = times_covering(0.0, 1.0)
    first = evaluate_chain(composite_from_experiment(original), original.filter, times=times)
    second = evaluate_chain(composite_from_experiment(restored), restored.filter, times=times)
    np.testing.assert_array_equal(first.output_record.samples, second.output_record.samples)


@pytest.mark.parametrize(
    "payload, expected",
    [
        ("{not json", "Invalid JSON"),
        ({**_valid_payload(), "sources": [{**_valid_payload()["sources"][0], "waveform": "pulse"}]}, "Unknown"),
        ({**_valid_payload(), "filter": {**_valid_payload()["filter"], "filter_type": "chebyshev"}}, "Unknown"),
        ({key: value for key, value in _valid_payload().items() if key != "cursors"}, "missing required"),
        ({**_valid_payload(), "combine_mode": 3}, "must be a string"),
        ({**_valid_payload(), "sources": [{**_valid_payload()["sources"][0], "amplitude": 9.0}]}, "out of range"),
        (
            {
                **_valid_payload(),
                "sources": [_valid_payload()["sources"][0] for _ in range(5)],
            },
            "at most 4",
        ),
    ],
)
def test_invalid_json_is_rejected_and_database_unchanged(
    store: ExperimentStore,
    payload: object,
    expected: str,
) -> None:
    store.save(_noise_experiment("Keep me"))
    before = store.export_json("Keep me")
    text = payload if isinstance(payload, str) else json.dumps(payload)
    with pytest.raises(ExperimentError, match=expected):
        store.import_json(text)
    assert store.list_names() == ["Keep me"]
    assert store.export_json("Keep me") == before


def test_csv_contains_visible_window_columns() -> None:
    composite = CompositeParameters(
        sources=[
            GeneratorParameters(waveform=WAVEFORM_SINE, enabled=True),
            GeneratorParameters(waveform=WAVEFORM_NOISE, seed=4, enabled=True),
        ]
    )
    times = times_covering(1.5, 2.5)
    result = evaluate_chain(composite, FilterParameters(), times=times)
    text = chain_result_csv(result)
    lines = text.strip().splitlines()
    header = lines[0].split(",")
    assert header[0] == "time"
    assert "source_1" in header
    assert "source_2" in header
    assert "input" in header
    assert "output" in header
    assert len(lines) == 1 + len(times)
    first = [float(value) for value in lines[1].split(",")]
    assert first[0] == pytest.approx(times[0])
    np.testing.assert_allclose(first[1], result.sources[0][1].samples[0], atol=5e-10)
    np.testing.assert_allclose(first[-2], result.input_record.samples[0], atol=5e-10)
    np.testing.assert_allclose(first[-1], result.output_record.samples[0], atol=5e-10)

    only_enabled = visible_samples_csv(
        result.output_record.t,
        [(index, record.samples) for index, record in result.sources],
        result.input_record.samples,
        result.output_record.samples,
    )
    assert only_enabled == text


@pytest.fixture(scope="module")
def qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def window(qt_app: QApplication, tmp_path: Path) -> MainWindow:
    widget = MainWindow(database_path=str(tmp_path / "window-experiments.sqlite"))
    yield widget
    widget.close()


def test_window_save_and_load_restores_noise_and_reopens_default_time(
    window: MainWindow,
) -> None:
    window.set_generator(1.2, 5.0, 0.0, waveform=WAVEFORM_NOISE, seed=11)
    window.view_selector.setCurrentText(VIEW_FREQUENCY)
    window.time_cursor_a.setValue(0.30)
    window.time_cursor_b.setValue(0.60)
    window.frequency_cursor_a.setValue(15.0)
    window.frequency_cursor_b.setValue(90.0)
    saved_samples = np.array(
        evaluate_chain(window.composite, window.filter_params, times=times_covering(0.0, 1.0))
        .output_record.samples,
        copy=True,
    )

    window.save_experiment("Lab run")
    assert window.experiment_panel.selected_name() == "Lab run"

    window.set_time_range(1.5, 2.5)
    window.set_generator(2.0, 8.0, 0.0, waveform=WAVEFORM_SINE, seed=1)
    window.load_selected_experiment("Lab run")

    assert window.params.waveform == WAVEFORM_NOISE
    assert window.params.seed == 11
    assert window.params.amplitude == pytest.approx(1.2)
    assert window.view_selector.currentText() == VIEW_FREQUENCY
    view = window.visible_time_range()
    assert view[0] == pytest.approx(0.0)
    assert view[1] == pytest.approx(1.0)
    assert window.curve.xData[0] == pytest.approx(0.0)
    restored = evaluate_chain(
        window.composite,
        window.filter_params,
        times=times_covering(0.0, 1.0),
    )
    np.testing.assert_array_equal(restored.output_record.samples, saved_samples)
    assert float(window.time_cursor_a.value()) == pytest.approx(0.30, abs=0.002)
    assert float(window.frequency_cursor_a.value()) == pytest.approx(15.0, abs=1.0)


def test_window_csv_export_uses_the_visible_window(window: MainWindow, tmp_path: Path) -> None:
    window.set_time_range(0.2, 0.4)
    path = tmp_path / "visible.csv"
    window.export_visible_csv(str(path))
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    header = lines[0].split(",")
    assert header == ["time", "source_1", "input", "output"]
    times = np.asarray(window.curve.xData)
    assert len(lines) == 1 + times.size
    assert float(lines[1].split(",")[0]) == pytest.approx(times[0])
    assert float(lines[-1].split(",")[0]) == pytest.approx(times[-1])
