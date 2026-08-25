"""
app/repositories/inventory_repository.py

The FIFO engine (feature spec sections 1-3, 13, 19). Unlike other
repositories, these methods take an existing sqlite3.Connection instead
of opening their own - they're always called from inside a
SalesService transaction, so stock consumption and sale recording
commit or roll back together (spec section 8 / "Transaction Safety").
"""

import sqlite3
from datetime import datetime
from typing import List, Tuple


class InsufficientStockError(Exception):
    """Raised when a sale would sell more units than exist across all
    of a product's batches combined."""
    pass


class InventoryRepository:

    def get_available_stock(self, conn: sqlite3.Connection, product_id: int) -> int:
        row = conn.execute(
            "SELECT COALESCE(SUM(qty_remaining), 0) as stock FROM stock_batches WHERE product_id=?",
            (product_id,),
        ).fetchone()
        return row["stock"]

    def add_batch(self, conn: sqlite3.Connection, product_id: int, qty: int,
                  cost_price: float, sale_price: float = None,
                  supplier_id: int = None, purchase_id: int = None) -> int:
        """A new purchase always creates a NEW batch row - it never
        updates/overwrites an existing batch's cost or sale price
        (feature spec section 1: 'must NOT overwrite the previous
        inventory's purchase price or sale price')."""
        cur = conn.execute(
            """INSERT INTO stock_batches
               (product_id, supplier_id, purchase_id, qty_received, qty_remaining,
                cost_price, sale_price, date_received)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (product_id, supplier_id, purchase_id, qty, qty, cost_price, sale_price,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        return cur.lastrowid

    def consume_fifo(self, conn: sqlite3.Connection, product_id: int, qty: int
                      ) -> List[Tuple[int, int, float, float]]:
        """
        Consumes `qty` units from the oldest batch(es) first (feature spec
        section 2). Returns a list of (batch_id, qty_taken, cost_price,
        sale_price) - one entry per batch that was drawn from.

        sale_price is that BATCH's own default selling price (may be None
        if it wasn't set when the batch was received). It's needed
        because, per the spec's own worked example (section 3), when the
        shopkeeper does NOT override the cart price, revenue for a
        multi-batch sale is the sum of each consumed batch's own default
        price - not one flat price for the whole line. (7 units @ Rs.15
        + 1 unit @ Rs.23 = Rs.128, not 8 * some single price.)

        Raises InsufficientStockError if the product's total remaining
        stock is less than qty - callers should validate stock across the
        WHOLE cart before consuming anything, so a failure on line 3
        doesn't leave lines 1-2 already partially consumed. See
        SalesService.complete_sale.
        """
        rows = conn.execute(
            """SELECT id, qty_remaining, cost_price, sale_price FROM stock_batches
               WHERE product_id=? AND qty_remaining > 0
               ORDER BY date_received ASC, id ASC""",
            (product_id,),
        ).fetchall()

        remaining_to_take = qty
        consumed = []
        for batch in rows:
            if remaining_to_take <= 0:
                break
            take = min(batch["qty_remaining"], remaining_to_take)
            conn.execute(
                "UPDATE stock_batches SET qty_remaining = qty_remaining - ? WHERE id=?",
                (take, batch["id"]),
            )
            consumed.append((batch["id"], take, batch["cost_price"], batch["sale_price"]))
            remaining_to_take -= take

        if remaining_to_take > 0:
            # Should not normally happen if the caller pre-validated stock,
            # but guard here too in case of a race/mistake.
            raise InsufficientStockError(
                f"Not enough stock for product {product_id}: short by {remaining_to_take}"
            )

        return consumed
