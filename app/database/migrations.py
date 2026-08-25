"""
app/database/migrations.py

A small versioned-migration runner (migration spec section 18):
1. Back up the existing database before touching it.
2. Track applied migrations in a schema_version table.
3. Apply only the migrations that haven't run yet, in order.
4. Each migration is a plain function taking a sqlite3.Connection.

This is deliberately simple (no external dependency like Alembic) since
the spec allows "an appropriate migration strategy" and a lightweight
hand-rolled runner is easier to reason about for a single-file SQLite
database than pulling in Alembic's SQLAlchemy-oriented tooling.
"""

import shutil
import sqlite3
import logging
from datetime import datetime

from app.database.connection import get_connection
from app.utilities.config import database_path, backups_dir

logger = logging.getLogger(__name__)


def _current_version(conn: sqlite3.Connection) -> int:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)"
    )
    row = conn.execute("SELECT version FROM schema_version").fetchone()
    if row is None:
        conn.execute("INSERT INTO schema_version (version) VALUES (0)")
        conn.commit()
        return 0
    return row["version"]


def _set_version(conn: sqlite3.Connection, version: int):
    conn.execute("UPDATE schema_version SET version = ?", (version,))


def backup_database():
    """Copies the current database file into backups/ before migrating.
    No-op if the database doesn't exist yet (first run)."""
    db_path = database_path()
    if not db_path.exists():
        return None
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = backups_dir() / f"pos_pre_migration_{stamp}.db"
    shutil.copy2(db_path, dest)
    logger.info("Pre-migration backup created: %s", dest)
    return dest


# ---------------------------------------------------------------------
# Migrations, in order. Each takes a connection and performs schema/data
# changes. Add new ones at the end - never edit an already-released one.
# ---------------------------------------------------------------------

def _migration_001_initial_schema(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            barcode TEXT UNIQUE,
            category_id INTEGER,
            price REAL NOT NULL DEFAULT 0,
            profit_margin REAL NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        );

        -- Inventory as batches, not a single quantity column (spec section 6).
        -- Sales consume FIFO: oldest date_received first.
        CREATE TABLE IF NOT EXISTS stock_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            supplier_id INTEGER,
            purchase_id INTEGER,
            qty_received INTEGER NOT NULL,
            qty_remaining INTEGER NOT NULL,
            cost_price REAL NOT NULL,
            sale_price REAL,
            date_received TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER,
            date TEXT NOT NULL,
            reference TEXT,
            total_cost REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            date TEXT NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL DEFAULT 0,
            tax REAL NOT NULL DEFAULT 0,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'completed',
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            cost_price REAL NOT NULL DEFAULT 0,
            subtotal REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
        );

        -- Which batches a sale_item actually drew from (FIFO audit trail,
        -- spec section 7 point 4: "record exactly which batches were consumed").
        CREATE TABLE IF NOT EXISTS sale_item_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_item_id INTEGER NOT NULL,
            batch_id INTEGER NOT NULL,
            qty_taken INTEGER NOT NULL,
            cost_price REAL NOT NULL,
            FOREIGN KEY (sale_item_id) REFERENCES sale_items(id) ON DELETE CASCADE,
            FOREIGN KEY (batch_id) REFERENCES stock_batches(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            method TEXT NOT NULL,
            amount_paid REAL NOT NULL,
            change_due REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT,
            description TEXT,
            amount REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'cashier',
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)


def _migration_002_expense_details(conn: sqlite3.Connection):
    """Feature spec section 14: expenses need category, title, amount,
    date, payment method, and notes. The original expenses table only
    had category/description/amount - add the rest without touching
    existing rows."""
    existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(expenses)").fetchall()}
    if "title" not in existing_cols:
        conn.execute("ALTER TABLE expenses ADD COLUMN title TEXT NOT NULL DEFAULT ''")
    if "payment_method" not in existing_cols:
        conn.execute("ALTER TABLE expenses ADD COLUMN payment_method TEXT")
    if "notes" not in existing_cols:
        conn.execute("ALTER TABLE expenses ADD COLUMN notes TEXT")


MIGRATIONS = [
    _migration_001_initial_schema,
    _migration_002_expense_details,
    # _migration_003_something_new,  <- future migrations appended here
]


def run_migrations():
    backup_database()
    conn = get_connection()
    try:
        current = _current_version(conn)
        target = len(MIGRATIONS)
        if current >= target:
            logger.info("Database schema up to date (version %s)", current)
            return
        for i in range(current, target):
            logger.info("Applying migration %s...", i + 1)
            MIGRATIONS[i](conn)
            _set_version(conn, i + 1)
            conn.commit()
        logger.info("Database migrated to version %s", target)
    except Exception:
        conn.rollback()
        logger.exception("Migration failed - rolled back")
        raise
    finally:
        conn.close()
