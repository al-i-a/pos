"""
app/utilities/logging_setup.py

Sets up file-based logging for the whole app. UI code should never show
a raw traceback to the end user - it should log the details here and
show a short, friendly message instead (see app.utilities.errors).
"""

import logging
import sys
from logging.handlers import RotatingFileHandler

from app.utilities.config import logs_dir

_configured = False


def setup_logging(level=logging.INFO):
    global _configured
    if _configured:
        return
    _configured = True

    log_file = logs_dir() / "pos.log"

    root = logging.getLogger()
    root.setLevel(level)

    file_handler = RotatingFileHandler(
        log_file, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root.addHandler(file_handler)

    # Also echo to stderr during development (invisible to end users of
    # the packaged .exe, since --windowed builds have no console).
    if not sys.platform.startswith("win") or "--console" in sys.argv:
        stream_handler = logging.StreamHandler(sys.stderr)
        stream_handler.setFormatter(logging.Formatter("[%(levelname)s] %(name)s: %(message)s"))
        root.addHandler(stream_handler)

    logging.getLogger(__name__).info("Logging initialized -> %s", log_file)


def install_global_exception_hook():
    """Catches anything that would otherwise crash the app with a raw
    traceback, logs it, and lets the caller show a friendly dialog."""

    def _hook(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logging.getLogger("uncaught").exception(
            "Unhandled exception", exc_info=(exc_type, exc_value, exc_traceback)
        )
        # Import here to avoid a hard dependency between this module and Qt
        # at import time (keeps logging usable from non-GUI contexts too).
        try:
            from app.utilities.errors import show_fatal_error_dialog
            show_fatal_error_dialog(exc_value)
        except Exception:
            pass  # last resort: at least it's logged.

    sys.excepthook = _hook
