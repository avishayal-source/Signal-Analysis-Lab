"""Launch the Signal Analysis Lab desktop window."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from signal_lab.constants import APP_TITLE
from signal_lab.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
