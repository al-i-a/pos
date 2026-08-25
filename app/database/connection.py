"""
app/database/connection.py

Central place for opening SQLite connections. Provides a transaction
context manager so services can wrap multi-step operations (e.g.
"complete a sale") in a single atomic commit/rollback (migration spec
section 8).
"""

import sqlite3
import logging
from contextlib import contextmanager

from app.utilities.config import database_path

logger = logging.getLogger(__name__)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(database_path()))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def transaction():
    """
    Usage:
        with transaction() as conn:
            conn.execute("INSERT INTO sales ...")
            conn.execute("INSERT INTO sale_items ...")
        # commits automatically if no exception was raised;
        # rolls back automatically and re-raises otherwise.
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("Transaction rolled back")
        raise
    finally:
        conn.close()
