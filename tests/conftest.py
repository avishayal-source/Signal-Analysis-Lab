"""Keep GUI tests from writing experiments into the real user data folder."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def experiment_database(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SIGNAL_LAB_EXPERIMENT_DB", str(tmp_path / "experiments.sqlite"))
