"""
app/repositories/expense_repository.py

Business expenses (feature spec section 14): rent, utilities, repairs,
etc. - costs that aren't tied to purchasing inventory but still need to
be deducted to get real/net profit (section 15).
"""

from datetime import datetime
from typing import List, Optional

from app.database.connection import get_connection, transaction


class ExpenseRepository:

    def create(self, category: str, title: str, amount: float, date: str,
               payment_method: Optional[str], notes: Optional[str]) -> int:
        with transaction() as conn:
            cur = conn.execute(
                """INSERT INTO expenses (date, category, title, amount, payment_method, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (date, category, title, amount, payment_method, notes),
            )
            return cur.lastrowid

    def list_all(self, since: Optional[str] = None) -> List:
        conn = get_connection()
        try:
            if since:
                rows = conn.execute(
                    "SELECT * FROM expenses WHERE date >= ? ORDER BY date DESC", (since,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM expenses ORDER BY date DESC").fetchall()
            return rows
        finally:
            conn.close()

    def total_since(self, since: Optional[str] = None) -> float:
        conn = get_connection()
        try:
            if since:
                row = conn.execute(
                    "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE date >= ?", (since,)
                ).fetchone()
            else:
                row = conn.execute("SELECT COALESCE(SUM(amount),0) as total FROM expenses").fetchone()
            return row["total"]
        finally:
            conn.close()

    def delete(self, expense_id: int):
        with transaction() as conn:
            conn.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
