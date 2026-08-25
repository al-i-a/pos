"""
app/main.py

Application entry point. Order matters here:
1. Logging first, so anything below is captured.
2. Global exception hook, so nothing shows a raw traceback to the user.
3. Database migrations, so the schema is ready before any UI touches it.
4. Launch the Qt application.
"""

import sys
import logging

from PySide6.QtWidgets import QApplication, QMessageBox

from app.utilities.logging_setup import setup_logging, install_global_exception_hook
from app.utilities.config import database_path
from app.database.migrations import run_migrations
from app.ui.main_window import MainWindow

logger = logging.getLogger(__name__)


def main():
    setup_logging()
    install_global_exception_hook()
    logger.info("Starting POS. Database: %s", database_path())

    app = QApplication(sys.argv)
    app.setApplicationName("POS")

    try:
        run_migrations()
    except Exception as e:
        logger.exception("Startup migration failed")
        QMessageBox.critical(
            None, "Could not start",
            f"The application database could not be prepared and POS cannot start.\n\n"
            f"Details have been logged.\n{e}"
        )
        sys.exit(1)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
