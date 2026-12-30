"""Main window: composite generator, filter stage, and analyzer views."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from signal_lab.autozoom import (
    fourier_view_range,
    initial_time_range,
    ranges_changed_substantially,
    response_view_range,
    spectrum_view_range,
)
from signal_lab.chain import evaluate_chain
from signal_lab.constants import (
    APP_TITLE,
    CHIRP_NOTE,
    COMPOSITE_NOTE,
    CURSOR_NOTE,
    DAMPED_NOTE,
    DECAY_NOTE,
    DURATION_S,
    FOURIER_NOTE,
    FOURIER_UNAVAILABLE_NOTE,
    FREQUENCY_CURSOR_A_COLOR,
    FREQUENCY_CURSOR_A_POS,
    FREQUENCY_CURSOR_B_COLOR,
    FREQUENCY_CURSOR_B_POS,
    FREQUENCY_MEASUREMENT_NOTE,
    FREQUENCY_NOTE,
    FS_HZ,
    GAUSSIAN_NOTE,
    GENERATOR_NOTE,
    INPUT_COLOR,
    MAGNITUDE_COLOR,
    MAGNITUDE_NOTE,
    MAX_SOURCES,
    N_SAMPLES,
    NOISE_NOTE,
    OUTPUT_COLOR,
    PHASE_COLOR,
    PHASE_NOTE,
    PLOT_NOTE,
    PULSE_NOTE,
    SOURCE_COLORS,
    TIME_CURSOR_A_COLOR,
    TIME_CURSOR_A_POS,
    TIME_CURSOR_B_COLOR,
    TIME_CURSOR_B_POS,
    TIME_MEASUREMENT_NOTE,
    VIEW_FOURIER,
    VIEW_FREQUENCY,
    VIEW_MAGNITUDE,
    VIEW_PHASE,
    VIEW_TIME,
    WAVEFORM_CHIRP,
    WAVEFORM_DAMPED,
    WAVEFORM_DECAY,
    WAVEFORM_GAUSSIAN,
    WAVEFORM_NOISE,
    WAVEFORM_PULSE,
    Y_MARGIN_FRACTION,
    ZERO_AMPLITUDE_Y_MAX,
    ZERO_AMPLITUDE_Y_MIN,
)
from signal_lab.cursors import pair_readout
from signal_lab.experiment import (
    CursorPositions,
    Experiment,
    ExperimentError,
    composite_from_experiment,
    copy_filter,
    experiment_from_lab,
)
from signal_lab.experiment_csv import visible_samples_csv
from signal_lab.experiment_panel import ExperimentPanel
from signal_lab.experiment_store import ExperimentStore
from signal_lab.filter_editor import FilterEditor
from signal_lab.filter_parameters import FilterParameters
from signal_lab.filters import response_of
from signal_lab.fourier_series import harmonic_amplitudes
from signal_lab.measurements import (
    displayed_harmonics,
    frequency_measurements,
    time_measurements,
)
from signal_lab.parameter_row import ParameterRow
from signal_lab.parameters import CompositeParameters, GeneratorParameters, default_source
from signal_lab.source_editor import SourceEditor
from signal_lab.spectrum import single_sided_spectrum
from signal_lab.timebase import times_covering


class MainWindow(QMainWindow):
    def __init__(self, database_path: str | None = None) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1520, 980)

        self.composite = CompositeParameters()
        self.filter_params = FilterParameters()
        self.source_editors: list[SourceEditor] = []
        self.filter_editor = FilterEditor(self.filter_params)
        self._database_path = database_path
        self.experiment_store: ExperimentStore | None = None
        self.experiment_panel = ExperimentPanel()
        self._active_experiment_name: str | None = None
        self._setting_range = False
        self._refreshing = False
        self._last_time_indices: tuple[int, int] | None = None
        self._time_range = (0.0, DURATION_S)
        self._shown_views: set[str] = set()
        self._occupied_x: dict[str, tuple[float, float]] = {}
        self._applied_x: dict[str, tuple[float, float]] = {}
        self._zoom_basis: dict[str, tuple[float, float]] = {}

        self.combine_selector = QComboBox()
        self.combine_selector.addItems(["add", "subtract", "multiply"])
        self.add_source_button = QPushButton("Add source")
        self.remove_source_button = QPushButton("Remove source")

        self.generator_note = QLabel()
        self.generator_note.setWordWrap(True)
        self.plot_note = QLabel(PLOT_NOTE)
        self.plot_note.setWordWrap(True)

        self.plot = pg.PlotWidget()
        self.plot.setTitle("Time domain")
        self.plot.setLabel("bottom", "Time (s)")
        self.plot.setLabel("left", "Amplitude")
        self.plot.getAxis("left").enableAutoSIPrefix(False)
        self.plot.getAxis("bottom").enableAutoSIPrefix(False)
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.disableAutoRange()
        self.plot.setXRange(0.0, DURATION_S, padding=0)
        self.time_legend = self.plot.addLegend(offset=(8, 8))
        self.source_curves = [
            self.plot.plot(pen=pg.mkPen(color=color, width=1.5))
            for color in SOURCE_COLORS
        ]
        self.input_curve = self.plot.plot(pen=pg.mkPen(color=INPUT_COLOR, width=1.6))
        self.curve = self.plot.plot(pen=pg.mkPen(color=OUTPUT_COLOR, width=2.5))
        self.time_cursor_a = self._make_cursor(TIME_CURSOR_A_POS, TIME_CURSOR_A_COLOR, "A")
        self.time_cursor_b = self._make_cursor(TIME_CURSOR_B_POS, TIME_CURSOR_B_COLOR, "B")
        self.plot.addItem(self.time_cursor_a)
        self.plot.addItem(self.time_cursor_b)
        self._cursor_updating = False
        self._time_axis = np.array([], dtype=float)
        self._time_samples = np.array([], dtype=float)
        self._spectrum_frequencies = np.array([], dtype=float)
        self._spectrum_magnitude = np.array([], dtype=float)

        self.frequency_plot = pg.PlotWidget()
        self.frequency_plot.setTitle("Frequency domain")
        self.frequency_plot.setLabel("bottom", "Frequency (Hz)")
        self.frequency_plot.setLabel("left", "Magnitude")
        self.frequency_plot.getAxis("left").enableAutoSIPrefix(False)
        self.frequency_plot.showGrid(x=True, y=True, alpha=0.3)
        self.frequency_plot.disableAutoRange()
        self.frequency_plot.setXRange(0.0, FS_HZ / 2.0, padding=0)
        self.frequency_legend = self.frequency_plot.addLegend(offset=(8, 8))
        self.source_spectra = [
            self.frequency_plot.plot(pen=pg.mkPen(color=color, width=1.5))
            for color in SOURCE_COLORS
        ]
        self.input_spectrum = self.frequency_plot.plot(
            pen=pg.mkPen(color=INPUT_COLOR, width=1.6)
        )
        self.spectrum_curve = self.frequency_plot.plot(
            pen=pg.mkPen(color="#d62728", width=2.5)
        )
        self.frequency_cursor_a = self._make_cursor(
            FREQUENCY_CURSOR_A_POS, FREQUENCY_CURSOR_A_COLOR, "A"
        )
        self.frequency_cursor_b = self._make_cursor(
            FREQUENCY_CURSOR_B_POS, FREQUENCY_CURSOR_B_COLOR, "B"
        )
        self.frequency_plot.addItem(self.frequency_cursor_a)
        self.frequency_plot.addItem(self.frequency_cursor_b)

        self.fourier_plot = pg.PlotWidget()
        self.fourier_plot.setTitle("Fourier series")
        self.fourier_plot.setLabel("bottom", "Frequency (Hz)")
        self.fourier_plot.setLabel("left", "Harmonic amplitude")
        self.fourier_plot.getAxis("left").enableAutoSIPrefix(False)
        self.fourier_plot.showGrid(x=True, y=True, alpha=0.3)
        self.fourier_plot.disableAutoRange()
        self.fourier_stems = self.fourier_plot.plot(
            pen=None,
            symbol="o",
            symbolSize=9,
            symbolBrush="#2ca02c",
        )
        self._fourier_lines: list[pg.PlotDataItem] = []

        self.magnitude_plot = pg.PlotWidget()
        self.magnitude_plot.setTitle("Magnitude response")
        self.magnitude_plot.setLabel("bottom", "Frequency (Hz)")
        self.magnitude_plot.setLabel("left", "Magnitude")
        self.magnitude_plot.getAxis("left").enableAutoSIPrefix(False)
        self.magnitude_plot.showGrid(x=True, y=True, alpha=0.3)
        self.magnitude_plot.disableAutoRange()
        self.magnitude_plot.setXRange(0.0, FS_HZ / 2.0, padding=0)
        self.magnitude_curve = self.magnitude_plot.plot(
            pen=pg.mkPen(color=MAGNITUDE_COLOR, width=2.2)
        )

        self.phase_plot = pg.PlotWidget()
        self.phase_plot.setTitle("Phase response")
        self.phase_plot.setLabel("bottom", "Frequency (Hz)")
        self.phase_plot.setLabel("left", "Phase (rad)")
        self.phase_plot.getAxis("left").enableAutoSIPrefix(False)
        self.phase_plot.showGrid(x=True, y=True, alpha=0.3)
        self.phase_plot.disableAutoRange()
        self.phase_plot.setXRange(0.0, FS_HZ / 2.0, padding=0)
        self.phase_curve = self.phase_plot.plot(pen=pg.mkPen(color=PHASE_COLOR, width=2.2))

        self.view_stack = QStackedWidget()
        self.view_stack.addWidget(self.plot)
        self.view_stack.addWidget(self.frequency_plot)
        self.view_stack.addWidget(self.fourier_plot)
        self.view_stack.addWidget(self.magnitude_plot)
        self.view_stack.addWidget(self.phase_plot)
        self.view_stack.setMinimumHeight(340)

        self.view_selector = QComboBox()
        self.view_selector.addItems(
            [VIEW_TIME, VIEW_FREQUENCY, VIEW_FOURIER, VIEW_MAGNITUDE, VIEW_PHASE]
        )

        self.duration_label = QLabel(f"{DURATION_S:.1f} s")
        self.samples_label = QLabel(str(N_SAMPLES))

        self.reset_button = QPushButton("Reset")
        self.source_holder = QWidget()
        self.source_layout = QVBoxLayout(self.source_holder)
        self.source_layout.setContentsMargins(0, 0, 0, 0)

        self.time_measurement_values = {
            "mean": QLabel("—"),
            "rms": QLabel("—"),
            "variance": QLabel("—"),
            "peak_to_peak": QLabel("—"),
            "energy": QLabel("—"),
            "crest_factor": QLabel("—"),
        }
        self.frequency_measurement_values = {
            "dominant_frequency": QLabel("—"),
            "spectral_peaks": QLabel("—"),
            "harmonic_amplitudes": QLabel("—"),
            "thd": QLabel("—"),
        }
        self.frequency_measurement_values["spectral_peaks"].setWordWrap(True)
        self.frequency_measurement_values["harmonic_amplitudes"].setWordWrap(True)
        self.time_cursor_readout = QLabel()
        self.time_cursor_readout.setWordWrap(True)
        self.frequency_cursor_readout = QLabel()
        self.frequency_cursor_readout.setWordWrap(True)

        self._rebuild_source_editors()
        self._build_layout()
        self._connect_controls()
        self._apply_initial_time_zoom()
        self.refresh()
        self._keep_time_cursors_visible()
        self.plot.getViewBox().sigXRangeChanged.connect(self._on_time_x_range_changed)
        self._shown_views.add(VIEW_TIME)
        self._ensure_experiment_store()
        self._refresh_experiment_list()

    @property
    def params(self) -> GeneratorParameters:
        """First source, kept for existing single-source tests."""
        return self.composite.sources[0]

    @property
    def waveform_selector(self):
        return self.source_editors[0].waveform_selector

    @property
    def amplitude(self) -> ParameterRow:
        return self.source_editors[0].amplitude

    @property
    def frequency(self) -> ParameterRow:
        return self.source_editors[0].frequency

    @property
    def phase(self) -> ParameterRow:
        return self.source_editors[0].phase

    @property
    def seed_spin(self):
        return self.source_editors[0].seed_spin

    def _rebuild_source_editors(self) -> None:
        while self.source_layout.count():
            item = self.source_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.source_editors = []
        for index, params in enumerate(self.composite.sources):
            editor = SourceEditor(index, params)
            editor.changed.connect(self.refresh)
            self.source_layout.addWidget(editor)
            self.source_editors.append(editor)
        self.source_layout.addStretch(1)
        self.add_source_button.setEnabled(len(self.source_editors) < MAX_SOURCES)
        self.remove_source_button.setEnabled(len(self.source_editors) > 1)

    def _build_layout(self) -> None:
        generator_box = QGroupBox("Generator")
        generator_form = QFormLayout()
        generator_form.addRow("Combine", self.combine_selector)
        source_buttons = QHBoxLayout()
        source_buttons.addWidget(self.add_source_button)
        source_buttons.addWidget(self.remove_source_button)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.source_holder)
        scroll.setMinimumHeight(280)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        generator_layout = QVBoxLayout()
        generator_layout.addLayout(generator_form)
        generator_layout.addLayout(source_buttons)
        generator_layout.addWidget(scroll)
        generator_layout.addWidget(self.generator_note)
        generator_box.setLayout(generator_layout)

        distortion_box = self.filter_editor

        analyzer_box = QGroupBox("Analyzer")
        analyzer_layout = QVBoxLayout()
        analyzer_layout.addWidget(QLabel("View"))
        analyzer_layout.addWidget(self.view_selector)
        analyzer_box.setLayout(analyzer_layout)

        sampling_box = QGroupBox("Sampling")
        sampling_form = QFormLayout()
        sampling_form.addRow("Sample rate", QLabel(f"{FS_HZ:.0f} Hz"))
        sampling_form.addRow("Visible duration", self.duration_label)
        sampling_form.addRow("Visible samples", self.samples_label)
        sampling_box.setLayout(sampling_form)

        left = QVBoxLayout()
        left.addWidget(generator_box, stretch=1)
        left.addWidget(distortion_box)
        left.addWidget(analyzer_box)
        left.addWidget(sampling_box)
        left.addWidget(self.experiment_panel)
        left.addWidget(self.reset_button)

        right = QVBoxLayout()
        right.addWidget(self.view_stack, stretch=1)
        right.addWidget(self._measurement_panel())
        right.addWidget(self.plot_note)

        root = QHBoxLayout()
        left_widget = QWidget()
        left_widget.setLayout(left)
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setWidget(left_widget)
        left_scroll.setMinimumWidth(440)
        left_scroll.setMaximumWidth(520)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_widget = QWidget()
        right_widget.setLayout(right)
        root.addWidget(left_scroll)
        root.addWidget(right_widget, stretch=1)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

    def _connect_controls(self) -> None:
        self.reset_button.clicked.connect(self.reset)
        self.view_selector.currentIndexChanged.connect(self._on_view_changed)
        self.combine_selector.currentTextChanged.connect(self._on_combine_changed)
        self.add_source_button.clicked.connect(self.add_source)
        self.remove_source_button.clicked.connect(self.remove_source)
        self.filter_editor.changed.connect(self.refresh)
        self.experiment_panel.save_requested.connect(self.save_experiment)
        self.experiment_panel.load_requested.connect(self.load_selected_experiment)
        self.experiment_panel.rename_requested.connect(self.rename_selected_experiment)
        self.experiment_panel.duplicate_requested.connect(self.duplicate_selected_experiment)
        self.experiment_panel.delete_requested.connect(self.delete_selected_experiment)
        self.experiment_panel.import_requested.connect(self.import_experiment_json)
        self.experiment_panel.export_json_requested.connect(self.export_experiment_json)
        self.experiment_panel.export_csv_requested.connect(self.export_visible_csv)
        self.time_cursor_a.sigPositionChanged.connect(self._on_time_cursor_moved)
        self.time_cursor_b.sigPositionChanged.connect(self._on_time_cursor_moved)
        self.frequency_cursor_a.sigPositionChanged.connect(self._on_frequency_cursor_moved)
        self.frequency_cursor_b.sigPositionChanged.connect(self._on_frequency_cursor_moved)

    def _on_combine_changed(self, mode: str) -> None:
        self.composite.mode = mode
        self.refresh()

    def _sync_params_from_editors(self) -> None:
        self.composite.mode = self.combine_selector.currentText()
        self.composite.sources = [editor.read_parameters() for editor in self.source_editors]
        self.composite.clamp_all()

    def add_source(self) -> None:
        self._sync_params_from_editors()
        if len(self.composite.sources) >= MAX_SOURCES:
            return
        added = default_source(len(self.composite.sources))
        added.enabled = True
        self.composite.sources.append(added)
        self._rebuild_source_editors()
        self.refresh()

    def remove_source(self) -> None:
        self._sync_params_from_editors()
        if len(self.composite.sources) <= 1:
            return
        self.composite.sources.pop()
        self._rebuild_source_editors()
        self.refresh()

    def reset(self) -> None:
        self.composite.reset()
        self.filter_params.reset()
        self.filter_editor.reset()
        self.combine_selector.blockSignals(True)
        self.combine_selector.setCurrentText("add")
        self.combine_selector.blockSignals(False)
        self._rebuild_source_editors()
        self._shown_views.clear()
        self._occupied_x.clear()
        self._applied_x.clear()
        self._zoom_basis.clear()
        self._apply_initial_time_zoom()
        self.refresh()
        self._keep_time_cursors_visible()
        self._shown_views.add(self.view_selector.currentText())

    def _on_view_changed(self, index: int) -> None:
        if index < 0 or index >= self.view_stack.count():
            return
        self.view_stack.setCurrentIndex(index)
        if self.view_selector.currentIndex() != index:
            self.view_selector.blockSignals(True)
            self.view_selector.setCurrentIndex(index)
            self.view_selector.blockSignals(False)
        self._update_view_note()
        if self.view_stack.currentWidget() is self.plot:
            self._restore_time_plot_range()
        self.refresh()
        self._autozoom_visible_view(force=self.view_selector.currentText() not in self._shown_views)
        self._shown_views.add(self.view_selector.currentText())

    def _fourier_source(self) -> GeneratorParameters | None:
        enabled = self.composite.enabled_sources()
        if len(enabled) != 1:
            return None
        source = enabled[0][1]
        if source.is_periodic:
            return source
        return None

    def _update_view_note(self) -> None:
        view = self.view_selector.currentText()
        if view == VIEW_FREQUENCY:
            self.plot_note.setText(FREQUENCY_NOTE)
        elif view == VIEW_FOURIER:
            if self._fourier_source() is not None:
                self.plot_note.setText(FOURIER_NOTE)
            else:
                self.plot_note.setText(FOURIER_UNAVAILABLE_NOTE)
        elif view == VIEW_MAGNITUDE:
            self.plot_note.setText(MAGNITUDE_NOTE)
        elif view == VIEW_PHASE:
            self.plot_note.setText(PHASE_NOTE)
        else:
            self.plot_note.setText(PLOT_NOTE)

    def _teaching_note(self) -> str:
        enabled = self.composite.enabled_sources()
        if len(enabled) != 1:
            return COMPOSITE_NOTE
        waveform = enabled[0][1].waveform
        if waveform == WAVEFORM_NOISE:
            return NOISE_NOTE
        if waveform == WAVEFORM_CHIRP:
            return CHIRP_NOTE
        if waveform == WAVEFORM_PULSE:
            return PULSE_NOTE
        if waveform == WAVEFORM_DECAY:
            return DECAY_NOTE
        if waveform == WAVEFORM_GAUSSIAN:
            return GAUSSIAN_NOTE
        if waveform == WAVEFORM_DAMPED:
            return DAMPED_NOTE
        return GENERATOR_NOTE

    def visible_time_range(self) -> tuple[float, float]:
        return float(self._time_range[0]), float(self._time_range[1])

    def set_time_range(self, t_start: float, t_end: float) -> None:
        """Set the time-plot window and redraw the continued signal."""
        self._store_time_range(t_start, t_end)
        self.refresh()

    def _store_time_range(self, t_start: float, t_end: float) -> None:
        if t_end < t_start:
            t_start, t_end = t_end, t_start
        if t_end <= t_start:
            t_end = t_start + 1.0 / FS_HZ
        self._time_range = (float(t_start), float(t_end))
        self._restore_time_plot_range()

    def _restore_time_plot_range(self) -> None:
        t_start, t_end = self._time_range
        self._setting_range = True
        try:
            self.plot.setXRange(t_start, t_end, padding=0)
        finally:
            self._setting_range = False

    def _apply_initial_time_zoom(self) -> None:
        previous = (
            float(self.time_cursor_a.value()),
            float(self.time_cursor_b.value()),
        )
        t_start, t_end = initial_time_range(self.composite)
        self._store_time_range(t_start, t_end)
        self._occupied_x[VIEW_TIME] = (t_start, t_end)
        self._applied_x[VIEW_TIME] = (t_start, t_end)
        self._zoom_basis[VIEW_TIME] = (t_start, t_end)
        self._place_time_cursors(previous)

    def _plot_for_view(self, view: str):
        return {
            VIEW_TIME: self.plot,
            VIEW_FREQUENCY: self.frequency_plot,
            VIEW_FOURIER: self.fourier_plot,
            VIEW_MAGNITUDE: self.magnitude_plot,
            VIEW_PHASE: self.phase_plot,
        }.get(view)

    def _autozoom_visible_view(self, force: bool = False) -> None:
        """Zoom the visible analyzer plot when it is first shown or the occupied band moves."""
        view = self.view_selector.currentText()
        if view == VIEW_TIME:
            return
        plot = self._plot_for_view(view)
        occupied = self._occupied_x.get(view)
        if plot is None or occupied is None:
            return
        if self.view_stack.currentWidget() is not plot:
            return
        previous = self._zoom_basis.get(view)
        first_show = view not in self._shown_views
        changed = ranges_changed_substantially(previous, occupied)
        if not (force or first_show or changed):
            return
        plot.setXRange(occupied[0], occupied[1], padding=0)
        self._applied_x[view] = occupied
        self._zoom_basis[view] = occupied
        if view == VIEW_FREQUENCY:
            self._keep_frequency_cursors_visible()

    def _visible_times(self) -> np.ndarray:
        t_start, t_end = self.visible_time_range()
        return times_covering(t_start, t_end, fs=FS_HZ)

    def _on_time_x_range_changed(self, *_args: object) -> None:
        if self._setting_range or self._refreshing:
            return
        if self.view_stack.currentWidget() is not self.plot:
            return
        x_range = self.plot.getViewBox().viewRange()[0]
        self._time_range = (float(x_range[0]), float(x_range[1]))
        times = self._visible_times()
        if times.size == 0:
            return
        indices = (int(round(times[0] * FS_HZ)), int(round(times[-1] * FS_HZ)))
        if indices == self._last_time_indices:
            return
        self.refresh()

    def refresh(self) -> None:
        if self._refreshing:
            return
        self._refreshing = True
        try:
            self._sync_params_from_editors()
            self.filter_params = self.filter_editor.read_parameters()
            times = self._visible_times()
            result = evaluate_chain(self.composite, self.filter_params, times=times)
            record = result.output_record
            self._update_time_view(result.sources, result.input_record, record)
            self._update_frequency_view(result.sources, result.input_record, record)
            self._update_fourier_view(record)
            self._update_response_views()
            self._update_measurements(record)
            self._keep_time_cursors_visible()
            self._update_time_cursor_readout()
            self._update_sampling_labels(record)
            if times.size:
                self._last_time_indices = (
                    int(round(times[0] * FS_HZ)),
                    int(round(times[-1] * FS_HZ)),
                )
            live_bits = []
            for index, source in self.composite.enabled_sources():
                live_bits.append(f"S{index + 1} {source.live_clause()}")
            live = " ".join(live_bits) if live_bits else "Now: no source enabled."
            mode = self.composite.mode
            self.generator_note.setText(f"{self._teaching_note()} Combine: {mode}. {live}")
            self._update_view_note()
            self._autozoom_visible_view(force=False)
        finally:
            self._refreshing = False

    def _refresh_legends(self, active_indices: set[int]) -> None:
        self.time_legend.clear()
        self.frequency_legend.clear()
        for index in sorted(active_indices):
            label = f"Source {index + 1}"
            self.time_legend.addItem(self.source_curves[index], label)
            self.frequency_legend.addItem(self.source_spectra[index], label)
        self.time_legend.addItem(self.input_curve, "Input")
        self.time_legend.addItem(self.curve, "Output")
        self.frequency_legend.addItem(self.input_spectrum, "Input")
        self.frequency_legend.addItem(self.spectrum_curve, "Output")

    def _clear_unused_curves(self, active_indices: set[int]) -> None:
        for index, curve in enumerate(self.source_curves):
            if index not in active_indices:
                curve.setData([], [])
        for index, curve in enumerate(self.source_spectra):
            if index not in active_indices:
                curve.setData([], [])

    def _update_time_view(
        self,
        sources: list[tuple[int, object]],
        input_record,
        record,
    ) -> None:
        active = set()
        plotted = [input_record.samples, record.samples]
        for index, source_record in sources:
            active.add(index)
            self.source_curves[index].setData(source_record.t, source_record.samples)
            plotted.append(source_record.samples)
        self._clear_unused_curves(active)
        self.input_curve.setData(input_record.t, input_record.samples)
        self.curve.setData(record.t, record.samples)
        self._time_axis = np.asarray(record.t, dtype=float)
        self._time_samples = np.asarray(record.samples, dtype=float)
        self._refresh_legends(active)
        stacked = np.concatenate(plotted) if plotted else record.samples
        self._update_axes(stacked)

    def _update_frequency_view(
        self,
        sources: list[tuple[int, object]],
        input_record,
        record,
    ) -> None:
        peak = 0.0
        for index, source_record in sources:
            frequencies, magnitude = single_sided_spectrum(source_record)
            self.source_spectra[index].setData(frequencies, magnitude)
            if magnitude.size:
                peak = max(peak, float(np.max(magnitude)))
        input_frequencies, input_magnitude = single_sided_spectrum(input_record)
        self.input_spectrum.setData(input_frequencies, input_magnitude)
        if input_magnitude.size:
            peak = max(peak, float(np.max(input_magnitude)))
        frequencies, magnitude = single_sided_spectrum(record)
        self.spectrum_curve.setData(frequencies, magnitude)
        self._spectrum_frequencies = np.asarray(frequencies, dtype=float)
        self._spectrum_magnitude = np.asarray(magnitude, dtype=float)
        if magnitude.size:
            peak = max(peak, float(np.max(magnitude)))
        occupied = spectrum_view_range(
            self._spectrum_frequencies,
            self._spectrum_magnitude,
            nyquist_hz=record.fs / 2.0,
        )
        self._occupied_x[VIEW_FREQUENCY] = occupied
        if peak <= 0.0:
            self.frequency_plot.setYRange(0.0, 1.0, padding=0)
            return
        self.frequency_plot.setYRange(0.0, peak * (1.0 + Y_MARGIN_FRACTION), padding=0)

    def _update_response_views(self) -> None:
        frequencies, magnitude, phase = response_of(self.filter_params, fs=FS_HZ)
        self.magnitude_curve.setData(frequencies, magnitude)
        self.phase_curve.setData(frequencies, phase)
        mag_peak = float(np.max(magnitude)) if magnitude.size else 1.0
        occupied = response_view_range(
            frequencies,
            magnitude,
            self.filter_params,
            nyquist_hz=FS_HZ / 2.0,
        )
        self._occupied_x[VIEW_MAGNITUDE] = occupied
        self._occupied_x[VIEW_PHASE] = occupied
        self.magnitude_plot.setYRange(0.0, max(mag_peak * (1.0 + Y_MARGIN_FRACTION), 1.1), padding=0)
        finite_phase = phase[np.isfinite(phase)] if phase.size else phase
        if finite_phase.size:
            phase_min = float(np.min(finite_phase))
            phase_max = float(np.max(finite_phase))
        else:
            phase_min, phase_max = -1.0, 1.0
        if abs(phase_max - phase_min) < 1e-9:
            phase_min -= 1.0
            phase_max += 1.0
        margin = 0.1 * (phase_max - phase_min)
        self.phase_plot.setYRange(phase_min - margin, phase_max + margin, padding=0)

    def _update_sampling_labels(self, record) -> None:
        if record.n_samples == 0:
            self.duration_label.setText("0.0 s")
            self.samples_label.setText("0")
            return
        duration = float(record.t[-1] - record.t[0] + 1.0 / record.fs)
        self.duration_label.setText(f"{duration:.3f} s")
        self.samples_label.setText(str(record.n_samples))

    def _update_fourier_view(self, record) -> None:
        for line in self._fourier_lines:
            self.fourier_plot.removeItem(line)
        self._fourier_lines.clear()

        source = self._fourier_source()
        if source is None:
            self.fourier_stems.setData([], [])
            self._occupied_x[VIEW_FOURIER] = (0.0, 10.0)
            self.fourier_plot.setYRange(0.0, 1.0, padding=0)
            return

        frequencies, amplitudes = harmonic_amplitudes(record, source.frequency)
        self.fourier_stems.setData(frequencies, amplitudes)
        for frequency, amplitude in zip(frequencies, amplitudes, strict=True):
            line = self.fourier_plot.plot(
                [frequency, frequency],
                [0.0, amplitude],
                pen=pg.mkPen(color="#2ca02c", width=2),
            )
            self._fourier_lines.append(line)

        self._occupied_x[VIEW_FOURIER] = fourier_view_range(frequencies, amplitudes)
        peak = float(np.max(amplitudes)) if amplitudes.size else 0.0
        if peak <= 0.0:
            self.fourier_plot.setYRange(0.0, 1.0, padding=0)
            return
        self.fourier_plot.setYRange(0.0, peak * (1.0 + Y_MARGIN_FRACTION), padding=0)

    def _update_axes(self, samples: np.ndarray) -> None:
        if samples.size == 0 or np.allclose(samples, 0.0):
            self.plot.setYRange(ZERO_AMPLITUDE_Y_MIN, ZERO_AMPLITUDE_Y_MAX, padding=0)
            return
        peak = float(np.max(np.abs(samples)))
        margin = max(Y_MARGIN_FRACTION * peak, 0.05)
        self.plot.setYRange(-peak - margin, peak + margin, padding=0)

    def set_generator(
        self,
        amplitude: float,
        frequency: float,
        phase: float,
        waveform: str | None = None,
        seed: int | None = None,
    ) -> None:
        """Test helper: apply clamped generator values to source 1 and redraw."""
        editor = self.source_editors[0]
        params = editor.read_parameters()
        if waveform is not None:
            params.waveform = waveform
        params.amplitude = amplitude
        params.frequency = frequency
        params.phase = phase
        if seed is not None:
            params.seed = seed
        params.clamp_all()
        editor.apply_parameters(params)
        self.refresh()

    def _make_cursor(self, position: float, color: str, label: str) -> pg.InfiniteLine:
        return pg.InfiniteLine(
            pos=position,
            angle=90,
            movable=True,
            pen=pg.mkPen(color=color, width=1.8, style=Qt.PenStyle.DashLine),
            hoverPen=pg.mkPen(color=color, width=2.6),
            label=label,
            labelOpts={"position": 0.92, "color": color, "fill": (0, 0, 0, 160)},
        )

    def _measurement_panel(self) -> QWidget:
        time_box = QGroupBox("Time measurements")
        time_form = QFormLayout()
        time_form.setVerticalSpacing(2)
        time_form.addRow("Mean", self.time_measurement_values["mean"])
        time_form.addRow("RMS", self.time_measurement_values["rms"])
        time_form.addRow("Variance", self.time_measurement_values["variance"])
        time_form.addRow("Peak-to-peak", self.time_measurement_values["peak_to_peak"])
        time_form.addRow("Energy", self.time_measurement_values["energy"])
        time_form.addRow("Crest factor", self.time_measurement_values["crest_factor"])
        time_note = QLabel(TIME_MEASUREMENT_NOTE)
        time_note.setWordWrap(True)
        time_layout = QVBoxLayout()
        time_layout.addLayout(time_form)
        time_layout.addWidget(time_note)
        time_box.setLayout(time_layout)

        frequency_box = QGroupBox("Frequency measurements")
        frequency_form = QFormLayout()
        frequency_form.setVerticalSpacing(2)
        frequency_form.addRow(
            "Dominant frequency",
            self.frequency_measurement_values["dominant_frequency"],
        )
        frequency_form.addRow(
            "Spectral peaks",
            self.frequency_measurement_values["spectral_peaks"],
        )
        frequency_form.addRow(
            "Harmonic amplitudes",
            self.frequency_measurement_values["harmonic_amplitudes"],
        )
        frequency_form.addRow("THD", self.frequency_measurement_values["thd"])
        frequency_note = QLabel(FREQUENCY_MEASUREMENT_NOTE)
        frequency_note.setWordWrap(True)
        frequency_layout = QVBoxLayout()
        frequency_layout.addLayout(frequency_form)
        frequency_layout.addWidget(frequency_note)
        frequency_box.setLayout(frequency_layout)

        cursor_box = QGroupBox("Cursors")
        cursor_layout = QVBoxLayout()
        cursor_layout.addWidget(QLabel("Time cursors"))
        cursor_layout.addWidget(self.time_cursor_readout)
        cursor_layout.addWidget(QLabel("Frequency cursors"))
        cursor_layout.addWidget(self.frequency_cursor_readout)
        cursor_note = QLabel(CURSOR_NOTE)
        cursor_note.setWordWrap(True)
        cursor_layout.addWidget(cursor_note)
        cursor_box.setLayout(cursor_layout)

        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(time_box, stretch=1)
        layout.addWidget(frequency_box, stretch=2)
        layout.addWidget(cursor_box, stretch=2)
        return panel

    def _measurement_fundamental(self) -> float | None:
        source = self._fourier_source()
        if source is None:
            return None
        return source.frequency

    def _update_measurements(self, record) -> None:
        time_values = time_measurements(record.samples)
        self.time_measurement_values["mean"].setText(f"{time_values.mean:.4f}")
        self.time_measurement_values["rms"].setText(f"{time_values.rms:.4f}")
        self.time_measurement_values["variance"].setText(f"{time_values.variance:.4f}")
        self.time_measurement_values["peak_to_peak"].setText(f"{time_values.peak_to_peak:.4f}")
        self.time_measurement_values["energy"].setText(f"{time_values.energy:.4f}")
        if time_values.crest_factor is None:
            self.time_measurement_values["crest_factor"].setText("undefined")
        else:
            self.time_measurement_values["crest_factor"].setText(
                f"{time_values.crest_factor:.4f}"
            )

        frequency_values = frequency_measurements(
            record,
            preferred_fundamental_hz=self._measurement_fundamental(),
        )
        if frequency_values.dominant_frequency_hz is None:
            self.frequency_measurement_values["dominant_frequency"].setText("not applicable")
        else:
            self.frequency_measurement_values["dominant_frequency"].setText(
                f"{frequency_values.dominant_frequency_hz:.3f} Hz"
            )
        if frequency_values.peaks:
            peak_text = ", ".join(
                f"{peak.frequency_hz:.1f} Hz ({peak.magnitude:.3f})"
                for peak in frequency_values.peaks
            )
        else:
            peak_text = "none"
        self.frequency_measurement_values["spectral_peaks"].setText(peak_text)

        shown = displayed_harmonics(frequency_values.harmonics)
        if frequency_values.harmonics is None:
            self.frequency_measurement_values["harmonic_amplitudes"].setText("not applicable")
        else:
            harmonic_bits = [
                f"H{item.harmonic} {item.amplitude:.3f}"
                for item in shown
            ]
            fundamental = frequency_values.fundamental_hz
            prefix = f"f0 = {fundamental:.3f} Hz. " if fundamental is not None else ""
            self.frequency_measurement_values["harmonic_amplitudes"].setText(
                prefix + ", ".join(harmonic_bits)
            )

        if frequency_values.thd_ratio is None or frequency_values.thd_percent is None:
            self.frequency_measurement_values["thd"].setText("not applicable")
        else:
            self.frequency_measurement_values["thd"].setText(
                f"{frequency_values.thd_ratio:.4f} ({frequency_values.thd_percent:.2f}%)"
            )

        self._snap_time_cursors()
        self._snap_frequency_cursors()
        self._update_time_cursor_readout()
        self._update_frequency_cursor_readout()

    def _on_time_cursor_moved(self) -> None:
        if self._cursor_updating:
            return
        self._snap_time_cursors()
        self._update_time_cursor_readout()

    def _on_frequency_cursor_moved(self) -> None:
        if self._cursor_updating:
            return
        self._snap_frequency_cursors()
        self._update_frequency_cursor_readout()

    def _place_time_cursors(self, positions: tuple[float, float]) -> None:
        t_start, t_end = self.visible_time_range()
        span = max(t_end - t_start, 1.0 / FS_HZ)
        placed = []
        fallbacks = (t_start + 0.25 * span, t_start + 0.50 * span)
        for value, fallback in zip(positions, fallbacks, strict=True):
            if value < t_start or value > t_end:
                placed.append(fallback)
            else:
                placed.append(value)
        self._cursor_updating = True
        try:
            self.time_cursor_a.setValue(placed[0])
            self.time_cursor_b.setValue(placed[1])
        finally:
            self._cursor_updating = False
        self._snap_time_cursors()
        self._update_time_cursor_readout()

    def _keep_time_cursors_visible(self) -> None:
        if self._time_axis.size == 0:
            return
        self._place_time_cursors(
            (float(self.time_cursor_a.value()), float(self.time_cursor_b.value()))
        )

    def _keep_frequency_cursors_visible(self) -> None:
        if self._spectrum_frequencies.size == 0:
            return
        x_range = self.frequency_plot.getViewBox().viewRange()[0]
        start = float(x_range[0])
        end = float(x_range[1])
        span = max(end - start, 1.0)
        targets = (
            (self.frequency_cursor_a, start + 0.25 * span),
            (self.frequency_cursor_b, start + 0.75 * span),
        )
        self._cursor_updating = True
        try:
            for cursor, fallback in targets:
                value = float(cursor.value())
                if value < start or value > end:
                    cursor.setValue(fallback)
        finally:
            self._cursor_updating = False
        self._snap_frequency_cursors()
        self._update_frequency_cursor_readout()

    def _snap_time_cursors(self) -> None:
        if self._time_axis.size == 0:
            return
        self._cursor_updating = True
        try:
            readout = pair_readout(
                self._time_axis,
                self._time_samples,
                float(self.time_cursor_a.value()),
                float(self.time_cursor_b.value()),
            )
            if float(self.time_cursor_a.value()) != readout.cursor_a.axis:
                self.time_cursor_a.setValue(readout.cursor_a.axis)
            if float(self.time_cursor_b.value()) != readout.cursor_b.axis:
                self.time_cursor_b.setValue(readout.cursor_b.axis)
        finally:
            self._cursor_updating = False

    def _snap_frequency_cursors(self) -> None:
        if self._spectrum_frequencies.size == 0:
            return
        self._cursor_updating = True
        try:
            readout = pair_readout(
                self._spectrum_frequencies,
                self._spectrum_magnitude,
                float(self.frequency_cursor_a.value()),
                float(self.frequency_cursor_b.value()),
            )
            if float(self.frequency_cursor_a.value()) != readout.cursor_a.axis:
                self.frequency_cursor_a.setValue(readout.cursor_a.axis)
            if float(self.frequency_cursor_b.value()) != readout.cursor_b.axis:
                self.frequency_cursor_b.setValue(readout.cursor_b.axis)
        finally:
            self._cursor_updating = False

    def _update_time_cursor_readout(self) -> None:
        if self._time_axis.size == 0:
            self.time_cursor_readout.setText("No samples.")
            return
        readout = pair_readout(
            self._time_axis,
            self._time_samples,
            float(self.time_cursor_a.value()),
            float(self.time_cursor_b.value()),
        )
        self.time_cursor_readout.setText(
            "Cursor A: t = {0:.3f} s, amplitude = {1:.4f}\n"
            "Cursor B: t = {2:.3f} s, amplitude = {3:.4f}\n"
            "Delta: Δt = {4:.3f} s, Δamplitude = {5:.4f}".format(
                readout.cursor_a.axis,
                readout.cursor_a.value,
                readout.cursor_b.axis,
                readout.cursor_b.value,
                readout.delta_axis,
                readout.delta_value,
            )
        )

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.experiment_store is not None:
            self.experiment_store.close()
            self.experiment_store = None
        super().closeEvent(event)

    def _ensure_experiment_store(self) -> ExperimentStore:
        if self.experiment_store is None:
            app = QApplication.instance()
            if app is not None and not app.applicationName():
                app.setApplicationName(APP_TITLE)
            self.experiment_store = ExperimentStore(self._database_path)
        return self.experiment_store

    def _refresh_experiment_list(self, selected: str | None = None) -> None:
        store = self._ensure_experiment_store()
        names = store.list_names()
        chosen = selected if selected is not None else self._active_experiment_name
        self.experiment_panel.set_names(names, chosen)

    def _show_experiment_error(self, message: str) -> None:
        QMessageBox.warning(self, "Experiment", message)

    def _ask_experiment_name(self, title: str, initial: str = "") -> str | None:
        name, accepted = QInputDialog.getText(self, title, "Experiment name:", text=initial)
        if not accepted:
            return None
        cleaned = name.strip()
        if not cleaned:
            self._show_experiment_error("Experiment name must not be empty.")
            return None
        return cleaned

    def capture_experiment(self, name: str) -> Experiment:
        """Read the current lab controls into a validated experiment record."""
        self._sync_params_from_editors()
        self.filter_params = self.filter_editor.read_parameters()
        return experiment_from_lab(
            name=name,
            composite=self.composite,
            filter_params=self.filter_params,
            analyzer_view=self.view_selector.currentText(),
            cursors=CursorPositions(
                time_a=float(self.time_cursor_a.value()),
                time_b=float(self.time_cursor_b.value()),
                frequency_a=float(self.frequency_cursor_a.value()),
                frequency_b=float(self.frequency_cursor_b.value()),
            ),
        )

    def apply_experiment(self, experiment: Experiment) -> None:
        """Replace the current controls, restore view and cursors, and apply the initial time zoom."""
        self.composite = composite_from_experiment(experiment)
        self.filter_params = copy_filter(experiment.filter)
        self.combine_selector.blockSignals(True)
        self.combine_selector.setCurrentText(self.composite.mode)
        self.combine_selector.blockSignals(False)
        self._rebuild_source_editors()
        self.filter_editor.apply_parameters(self.filter_params)
        self.view_selector.blockSignals(True)
        self.view_selector.setCurrentText(experiment.analyzer_view)
        self.view_selector.blockSignals(False)
        self.view_stack.setCurrentIndex(self.view_selector.currentIndex())
        self._shown_views.clear()
        self._occupied_x.clear()
        self._applied_x.clear()
        self._zoom_basis.clear()
        self._apply_initial_time_zoom()
        self.refresh()
        self._restore_cursors(experiment.cursors)
        self._place_time_cursors((experiment.cursors.time_a, experiment.cursors.time_b))
        self._active_experiment_name = experiment.name
        self._update_view_note()
        self._autozoom_visible_view(force=True)
        self._shown_views.add(self.view_selector.currentText())

    def _restore_cursors(self, cursors: CursorPositions) -> None:
        self._cursor_updating = True
        try:
            self.time_cursor_a.setValue(cursors.time_a)
            self.time_cursor_b.setValue(cursors.time_b)
            self.frequency_cursor_a.setValue(cursors.frequency_a)
            self.frequency_cursor_b.setValue(cursors.frequency_b)
        finally:
            self._cursor_updating = False
        self._snap_time_cursors()
        self._snap_frequency_cursors()
        self._update_time_cursor_readout()
        self._update_frequency_cursor_readout()

    def save_experiment(self, name: str | None = None) -> None:
        store = self._ensure_experiment_store()
        selected = self.experiment_panel.selected_name()
        interactive = name is None
        overwrite = False
        chosen = name
        if chosen is None:
            if selected is not None:
                chosen = selected
                overwrite = True
            else:
                chosen = self._ask_experiment_name("Save experiment")
                if chosen is None:
                    return
        try:
            experiment = self.capture_experiment(chosen)
            store.save(experiment, overwrite=overwrite)
        except ExperimentError as exc:
            if interactive:
                self._show_experiment_error(str(exc))
                return
            raise
        self._active_experiment_name = chosen
        self._refresh_experiment_list(chosen)

    def load_selected_experiment(self, name: str | None = None) -> None:
        interactive = name is None
        chosen = name if name is not None else self.experiment_panel.selected_name()
        if not chosen:
            if interactive:
                self._show_experiment_error("Select an experiment to load.")
                return
            raise ExperimentError("Select an experiment to load.")
        try:
            experiment = self._ensure_experiment_store().get(chosen)
            self.apply_experiment(experiment)
        except ExperimentError as exc:
            if interactive:
                self._show_experiment_error(str(exc))
                return
            raise
        self._refresh_experiment_list(chosen)

    def rename_selected_experiment(self, new_name: str | None = None) -> None:
        interactive = new_name is None
        selected = self.experiment_panel.selected_name()
        if not selected:
            if interactive:
                self._show_experiment_error("Select an experiment to rename.")
                return
            raise ExperimentError("Select an experiment to rename.")
        chosen = new_name if new_name is not None else self._ask_experiment_name(
            "Rename experiment", selected
        )
        if chosen is None:
            return
        try:
            renamed = self._ensure_experiment_store().rename(selected, chosen)
        except ExperimentError as exc:
            if interactive:
                self._show_experiment_error(str(exc))
                return
            raise
        if self._active_experiment_name == selected:
            self._active_experiment_name = renamed.name
        self._refresh_experiment_list(renamed.name)

    def duplicate_selected_experiment(self) -> None:
        selected = self.experiment_panel.selected_name()
        if not selected:
            self._show_experiment_error("Select an experiment to duplicate.")
            return
        try:
            copy = self._ensure_experiment_store().duplicate(selected)
        except ExperimentError as exc:
            self._show_experiment_error(str(exc))
            return
        self._refresh_experiment_list(copy.name)

    def delete_selected_experiment(self, confirm: bool = True) -> None:
        selected = self.experiment_panel.selected_name()
        if not selected:
            if confirm:
                self._show_experiment_error("Select an experiment to delete.")
                return
            raise ExperimentError("Select an experiment to delete.")
        if confirm:
            answer = QMessageBox.question(
                self,
                "Delete experiment",
                f"Delete experiment {selected!r}?",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            self._ensure_experiment_store().delete(selected)
        except ExperimentError as exc:
            if confirm:
                self._show_experiment_error(str(exc))
                return
            raise
        if self._active_experiment_name == selected:
            self._active_experiment_name = None
        self._refresh_experiment_list()

    def import_experiment_json(self, path: str | None = None) -> None:
        interactive = path is None
        chosen = path
        if chosen is None:
            chosen, _filter = QFileDialog.getOpenFileName(
                self,
                "Import experiment JSON",
                "",
                "JSON files (*.json);;All files (*)",
            )
        if not chosen:
            return
        try:
            with open(chosen, encoding="utf-8") as handle:
                text = handle.read()
            experiment = self._ensure_experiment_store().import_json(text)
        except OSError as exc:
            message = f"Could not read the JSON file: {exc}"
            if interactive:
                self._show_experiment_error(message)
                return
            raise ExperimentError(message) from exc
        except ExperimentError as exc:
            if interactive:
                self._show_experiment_error(str(exc))
                return
            raise
        self._refresh_experiment_list(experiment.name)

    def export_experiment_json(self, path: str | None = None) -> None:
        interactive = path is None
        selected = self.experiment_panel.selected_name()
        if not selected:
            if interactive:
                self._show_experiment_error("Select an experiment to export.")
                return
            raise ExperimentError("Select an experiment to export.")
        chosen = path
        if chosen is None:
            chosen, _filter = QFileDialog.getSaveFileName(
                self,
                "Export experiment JSON",
                f"{selected}.json",
                "JSON files (*.json);;All files (*)",
            )
        if not chosen:
            return
        try:
            text = self._ensure_experiment_store().export_json(selected)
            with open(chosen, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as exc:
            message = f"Could not write the JSON file: {exc}"
            if interactive:
                self._show_experiment_error(message)
                return
            raise ExperimentError(message) from exc
        except ExperimentError as exc:
            if interactive:
                self._show_experiment_error(str(exc))
                return
            raise

    def visible_csv_text(self) -> str:
        """CSV of the samples currently drawn in the time plot."""
        times = [float(value) for value in self._time_axis]
        sources: list[tuple[int, list[float]]] = []
        for index, source in self.composite.enabled_sources():
            curve = self.source_curves[index]
            samples = curve.yData
            if samples is None:
                samples = []
            sources.append((index, [float(value) for value in samples]))
        input_samples = self.input_curve.yData
        output_samples = self.curve.yData
        if input_samples is None:
            input_samples = []
        if output_samples is None:
            output_samples = []
        return visible_samples_csv(
            times,
            sources,
            [float(value) for value in input_samples],
            [float(value) for value in output_samples],
        )

    def export_visible_csv(self, path: str | None = None) -> None:
        chosen = path
        if chosen is None:
            chosen, _filter = QFileDialog.getSaveFileName(
                self,
                "Export visible samples",
                "visible-samples.csv",
                "CSV files (*.csv);;All files (*)",
            )
        if not chosen:
            return
        try:
            text = self.visible_csv_text()
            with open(chosen, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
        except (OSError, ValueError) as exc:
            self._show_experiment_error(f"Could not export CSV: {exc}")


    def _update_frequency_cursor_readout(self) -> None:
        if self._spectrum_frequencies.size == 0:
            self.frequency_cursor_readout.setText("No spectrum.")
            return
        readout = pair_readout(
            self._spectrum_frequencies,
            self._spectrum_magnitude,
            float(self.frequency_cursor_a.value()),
            float(self.frequency_cursor_b.value()),
        )
        self.frequency_cursor_readout.setText(
            "Cursor A: f = {0:.3f} Hz, magnitude = {1:.4f}\n"
            "Cursor B: f = {2:.3f} Hz, magnitude = {3:.4f}\n"
            "Delta: Δf = {4:.3f} Hz, Δmagnitude = {5:.4f}".format(
                readout.cursor_a.axis,
                readout.cursor_a.value,
                readout.cursor_b.axis,
                readout.cursor_b.value,
                readout.delta_axis,
                readout.delta_value,
            )
        )
