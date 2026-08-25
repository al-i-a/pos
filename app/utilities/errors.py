"""
app/utilities/errors.py

User-facing error presentation. The rule (migration spec section 20):
technical detail goes to the log file, the user sees a short, calm
message telling them what happened and that it's been recorded.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QMessageBox

from app.utilities.config import logs_dir

logger = logging.getLogger(__name__)


def show_fatal_error_dialog(exc: BaseException):
    """Used by the global exception hook for anything unexpected/unhandled."""
    box = QMessageBox()
    box.setIcon(QMessageBox.Critical)
    box.setWindowTitle("Something went wrong")
    box.setText(
        "The application ran into an unexpected problem.\n\n"
        "Technical details have been saved to the log file so this can be "
        "investigated. Your data has not been affected."
    )
    box.setDetailedText(f"{type(exc).__name__}: {exc}\n\nLog folder:\n{logs_dir()}")
    box.exec()


def show_user_error(parent, title: str, friendly_message: str, exc: BaseException | None = None):
    """Used by services/UI for expected, handleable errors (e.g. a sale
    can't complete because of insufficient stock) - logs details if an
    exception is provided, and always shows a clean message to the user."""
    if exc is not None:
        logger.warning("%s: %s", title, exc, exc_info=True)
    QMessageBox.warning(parent, title, friendly_message)
