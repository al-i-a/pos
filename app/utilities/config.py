"""
app/utilities/config.py

Central place that resolves where the app's *writable* data lives, as
distinct from where its *code/resources* live.

Design requirement (see migration spec section 9):
- Program files (installed code) may sit in a location the user can't
  write to, e.g. C:\\Program Files\\POS\\.
- Business data (database, logs, backups, config) must live somewhere
  writable without admin rights, e.g. %APPDATA%\\POS\\ on Windows.

This module is the ONLY place in the codebase that should know these
paths. Everything else asks config for a path rather than computing
one itself.
"""

import os
import sys
from pathlib import Path

APP_NAME = "POS"
APP_VENDOR = "MyCompany"  # change to your business/brand name


def is_frozen() -> bool:
    """True when running as a PyInstaller-built executable."""
    return getattr(sys, "frozen", False)


def app_install_dir() -> Path:
    """Where the application's own code/resources live (read-only in
    production - this may be under Program Files)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def user_data_dir() -> Path:
    """Where the app is allowed to write: database, logs, backups,
    config. Never put writable data under app_install_dir() in
    production, since that may require admin rights.

    Windows -> %APPDATA%\\POS
    macOS   -> ~/Library/Application Support/POS   (dev/testing only)
    Linux   -> ~/.local/share/POS                  (dev/testing only)
    """
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home())
        path = Path(base) / APP_VENDOR / APP_NAME
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        path = Path.home() / ".local" / "share" / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def database_path() -> Path:
    return user_data_dir() / "pos.db"


def backups_dir() -> Path:
    path = user_data_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = user_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def receipts_dir() -> Path:
    path = user_data_dir() / "receipts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def assets_dir() -> Path:
    """Read-only bundled assets (icons, fonts) - ships next to the code,
    not in user_data_dir()."""
    return app_install_dir() / "assets"
