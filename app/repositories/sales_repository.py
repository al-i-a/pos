"""
app/repositories/sales_repository.py

Persists a completed sale: the sale header, its line items (at the
ACTUAL price charged - see cart price override, spec section 4), the
FIFO batch audit trail (which batches were consumed and at what cost -
spec section 2 point "record exactly which batches were consumed"),
and the payment.

Like InventoryRepository, methods here take an existing connection so
they participate in the caller's transaction.
"""

import sqlite3
from datetime import datetime
from typing import List, Tuple


class SalesRepository:

    def create_sale_header(self, conn: sqlite3.Connection, customer_id, subtotal: float,
                            discount: float, tax: float, total: float) -> int:
        cur = conn.execute(
            """INSERT INTO sales (customer_id, date, subtotal, discount, tax, total, status)
               VALUES (?, ?, ?, ?, ?, ?, 'completed')""",
            (customer_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), subtotal, discount, tax, total),
        )
        return cur.lastrowid

    def add_sale_item(self, conn: sqlite3.Connection, sale_id: int, product_id, product_name: str,
                       qty: int, unit_price: float, cost_price: float, subtotal: float) -> int:
        """unit_price is the ACTUAL price charged this sale (may be a cart
        override) - it is stored here and NEVER written back to the
        product or batch, so it can never leak into future sales or
        change historical ones (spec sections 4, 18, 19)."""
        cur = conn.execute(
            """INSERT INTO sale_items (sale_id, product_id, product_name, qty, unit_price, cost_price, subtotal)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (sale_id, product_id, product_name, qty, unit_price, cost_price, subtotal),
        )
        return cur.lastrowid

    def add_sale_item_batches(self, conn: sqlite3.Connection, sale_item_id: int,
                               consumed: List[Tuple[int, int, float, float]]):
        """consumed: list of (batch_id, qty_taken, cost_price, sale_price)
        from InventoryRepository.consume_fifo - the audit trail of exactly
        which batches this line item's stock came from. sale_price isn't
        stored per-row here (sale_items.cost_price/unit_price already
        capture the financial outcome) but is accepted to match the
        tuple shape consume_fifo returns."""
        for batch_id, qty_taken, cost_price, _sale_price in consumed:
            conn.execute(
                """INSERT INTO sale_item_batches (sale_item_id, batch_id, qty_taken, cost_price)
                   VALUES (?, ?, ?, ?)""",
                (sale_item_id, batch_id, qty_taken, cost_price),
            )

    def add_payment(self, conn: sqlite3.Connection, sale_id: int, method: str,
                     amount_paid: float, change_due: float):
        conn.execute(
            """INSERT INTO payments (sale_id, method, amount_paid, change_due)
               VALUES (?, ?, ?, ?)""",
            (sale_id, method, amount_paid, change_due),
        )

    def get_sale(self, conn: sqlite3.Connection, sale_id: int):
        return conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()

    def get_sale_items(self, conn: sqlite3.Connection, sale_id: int):
        return conn.execute("SELECT * FROM sale_items WHERE sale_id=?", (sale_id,)).fetchall()

    def get_sale_item_batches(self, conn: sqlite3.Connection, sale_item_id: int):
        return conn.execute(
            "SELECT * FROM sale_item_batches WHERE sale_item_id=?", (sale_item_id,)
        ).fetchall()

    def get_payment(self, conn: sqlite3.Connection, sale_id: int):
        return conn.execute("SELECT * FROM payments WHERE sale_id=?", (sale_id,)).fetchone()

    def list_all_sales(self, conn: sqlite3.Connection, limit: int = 500):
        return conn.execute(
            """SELECT s.*, p.method as payment_method, p.amount_paid, p.change_due
               FROM sales s LEFT JOIN payments p ON p.sale_id = s.id
               ORDER BY s.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
