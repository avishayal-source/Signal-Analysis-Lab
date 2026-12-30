"""Experiment list and management buttons for the main window."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ExperimentPanel(QGroupBox):
    """Simple list of saved experiments and the management actions."""

    save_requested = Signal()
    load_requested = Signal()
    rename_requested = Signal()
    duplicate_requested = Signal()
    delete_requested = Signal()
    import_requested = Signal()
    export_json_requested = Signal()
    export_csv_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Experiments", parent)
        self.experiment_list = QListWidget()
        self.experiment_list.setMinimumHeight(90)

        self.save_button = QPushButton("Save")
        self.load_button = QPushButton("Load")
        self.rename_button = QPushButton("Rename")
        self.duplicate_button = QPushButton("Duplicate")
        self.delete_button = QPushButton("Delete")
        self.import_button = QPushButton("Import JSON")
        self.export_json_button = QPushButton("Export JSON")
        self.export_csv_button = QPushButton("Export CSV")

        buttons = QGridLayout()
        buttons.addWidget(self.save_button, 0, 0)
        buttons.addWidget(self.load_button, 0, 1)
        buttons.addWidget(self.rename_button, 1, 0)
        buttons.addWidget(self.duplicate_button, 1, 1)
        buttons.addWidget(self.delete_button, 2, 0)
        buttons.addWidget(self.import_button, 2, 1)
        buttons.addWidget(self.export_json_button, 3, 0)
        buttons.addWidget(self.export_csv_button, 3, 1)

        layout = QVBoxLayout()
        layout.addWidget(self.experiment_list)
        layout.addLayout(buttons)
        self.setLayout(layout)

        self.save_button.clicked.connect(self.save_requested.emit)
        self.load_button.clicked.connect(self.load_requested.emit)
        self.rename_button.clicked.connect(self.rename_requested.emit)
        self.duplicate_button.clicked.connect(self.duplicate_requested.emit)
        self.delete_button.clicked.connect(self.delete_requested.emit)
        self.import_button.clicked.connect(self.import_requested.emit)
        self.export_json_button.clicked.connect(self.export_json_requested.emit)
        self.export_csv_button.clicked.connect(self.export_csv_requested.emit)

    def set_names(self, names: list[str], selected: str | None = None) -> None:
        self.experiment_list.clear()
        self.experiment_list.addItems(names)
        if selected is None:
            return
        matches = self.experiment_list.findItems(selected, Qt.MatchFlag.MatchExactly)
        if matches:
            self.experiment_list.setCurrentItem(matches[0])

    def selected_name(self) -> str | None:
        item = self.experiment_list.currentItem()
        if item is None:
            return None
        return item.text()
