"""SQLite storage for saved experiments in the user application-data folder."""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from signal_lab.experiment import (
    Experiment,
    ExperimentError,
    experiment_from_json,
    experiment_to_json,
    validate_experiment,
)

APP_FOLDER_NAME = "Signal Analysis Lab"
DATABASE_FILENAME = "experiments.sqlite"


def default_database_path() -> Path:
    """Return the standard user data file for saved experiments.

    The folder is created when the store opens. The database is not stored
    inside the git repository.
    """
    override = os.environ.get("SIGNAL_LAB_EXPERIMENT_DB")
    if override:
        return Path(override)
    return app_data_dir() / DATABASE_FILENAME


def app_data_dir() -> Path:
    """Cross-platform user data folder for Signal Analysis Lab."""
    qt_path = _qt_app_data_dir()
    if qt_path is not None:
        return qt_path
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Roaming"
        return root / APP_FOLDER_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_FOLDER_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    root = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return root / APP_FOLDER_NAME


def _qt_app_data_dir() -> Path | None:
    try:
        from PySide6.QtCore import QCoreApplication, QStandardPaths
    except ImportError:
        return None
    if QCoreApplication.instance() is None:
        return None
    location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    if not location:
        return None
    return Path(location)


class ExperimentStore:
    """Create, read, rename, duplicate, and delete named experiments."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_database_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS experiments (
                name TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
            """
        )
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()

    def list_names(self) -> list[str]:
        rows = self._connection.execute(
            "SELECT name FROM experiments ORDER BY name COLLATE NOCASE"
        ).fetchall()
        return [str(row["name"]) for row in rows]

    def get(self, name: str) -> Experiment:
        row = self._connection.execute(
            "SELECT payload FROM experiments WHERE name = ?",
            (name,),
        ).fetchone()
        if row is None:
            raise ExperimentError(f"No experiment named {name!r}.")
        experiment = experiment_from_json(str(row["payload"]))
        if experiment.name != name:
            experiment.name = name
        return experiment

    def save(self, experiment: Experiment, *, overwrite: bool = False) -> Experiment:
        record = experiment.copy()
        validate_experiment(record)
        payload = experiment_to_json(record)
        existing = self._connection.execute(
            "SELECT name FROM experiments WHERE name = ?",
            (record.name,),
        ).fetchone()
        if existing is not None and not overwrite:
            raise ExperimentError(f"An experiment named {record.name!r} already exists.")
        self._connection.execute(
            """
            INSERT INTO experiments (name, payload) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET payload = excluded.payload
            """,
            (record.name, payload),
        )
        self._connection.commit()
        return record

    def rename(self, old_name: str, new_name: str) -> Experiment:
        experiment = self.get(old_name)
        cleaned = new_name.strip()
        if not cleaned:
            raise ExperimentError("name must not be empty.")
        if cleaned == old_name:
            return experiment
        if self._connection.execute(
            "SELECT name FROM experiments WHERE name = ?",
            (cleaned,),
        ).fetchone():
            raise ExperimentError(f"An experiment named {cleaned!r} already exists.")
        experiment.name = cleaned
        payload = experiment_to_json(experiment)
        try:
            self._connection.execute(
                "UPDATE experiments SET name = ?, payload = ? WHERE name = ?",
                (cleaned, payload, old_name),
            )
            self._connection.commit()
        except sqlite3.IntegrityError as exc:
            self._connection.rollback()
            raise ExperimentError(f"An experiment named {cleaned!r} already exists.") from exc
        return experiment

    def duplicate(self, name: str) -> Experiment:
        original = self.get(name)
        copy = original.copy()
        copy.name = self._unique_copy_name(original.name)
        return self.save(copy, overwrite=False)

    def delete(self, name: str) -> None:
        cursor = self._connection.execute("DELETE FROM experiments WHERE name = ?", (name,))
        self._connection.commit()
        if cursor.rowcount == 0:
            raise ExperimentError(f"No experiment named {name!r}.")

    def import_json(self, text: str) -> Experiment:
        """Validate JSON and insert it. The database is unchanged if validation fails."""
        experiment = experiment_from_json(text)
        return self.save(experiment, overwrite=False)

    def export_json(self, name: str) -> str:
        return experiment_to_json(self.get(name))

    def _unique_copy_name(self, name: str) -> str:
        candidate = f"{name} copy"
        if candidate not in self.list_names():
            return candidate
        index = 2
        while True:
            numbered = f"{name} copy {index}"
            if numbered not in self.list_names():
                return numbered
            index += 1
