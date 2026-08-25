"""
app/services/sales_service.py

The checkout engine. This is where feature-spec sections 1-6, 18, 19
actually meet:

  - Each cart line's `unit_price` is whatever the shopkeeper is charging
    THIS sale (the product/batch default, or a manual override typed
    into the cart). It is never written back anywhere - it only ever
    becomes a historical fact on this one sale (section 4, 18).

  - Stock is consumed oldest-batch-first (FIFO) via InventoryRepository,
    independently of what price the shopkeeper is charging. The batch's
    own cost_price is what determines cost of goods sold - never the
    cart's selling price (section 5).

  - The whole sale (stock consumption + sale record + line items +
    batch audit trail + payment) is one atomic transaction: if anything
    fails partway, everything rolls back (section 8, spec 19).
"""

from dataclasses import dataclass
from typing import List, Optional

from app.database.connection import transaction
from app.repositories.inventory_repository import InventoryRepository, InsufficientStockError
from app.repositories.sales_repository import SalesRepository

# Re-exported so callers only need to import from this module.
InsufficientStockError = InsufficientStockError


@dataclass
class CartLine:
    product_id: int
    product_name: str
    qty: int
    override_price: Optional[float] = None
    """If set, this flat price applies to the ENTIRE line regardless of
    which batch(es) get consumed - the shopkeeper's cart override
    (spec section 4). If None, revenue is computed from each consumed
    batch's own default sale price (spec section 3's worked example)."""
    fallback_price: Optional[float] = None
    """Used only when a consumed batch has no sale_price of its own set -
    normally the product's current default price."""


@dataclass
class SaleResult:
    sale_id: int
    subtotal: float
    total: float
    change_due: float
    cost_of_goods_sold: float
    gross_profit: float


class SalesService:
    def __init__(self, inventory_repo: Optional[InventoryRepository] = None,
                 sales_repo: Optional[SalesRepository] = None):
        self.inventory_repo = inventory_repo or InventoryRepository()
        self.sales_repo = sales_repo or SalesRepository()

    def complete_sale(self, cart: List[CartLine], payment_method: str, amount_paid: float,
                       discount: float = 0.0, tax: float = 0.0, customer_id: int = None) -> SaleResult:
        if not cart:
            raise ValueError("Cannot complete a sale with an empty cart.")

        with transaction() as conn:
            # 1. Validate stock for EVERY line before consuming anything,
            #    so a shortfall on line 3 can't leave lines 1-2 already
            #    partially consumed (spec section 19: inventory integrity).
            problems = []
            for line in cart:
                available = self.inventory_repo.get_available_stock(conn, line.product_id)
                if available < line.qty:
                    problems.append(
                        f"{line.product_name}: only {available} in stock, tried to sell {line.qty}"
                    )
            if problems:
                raise InsufficientStockError(
                    "Cannot complete sale - increase stock first:\n" + "\n".join(problems)
                )

            line_results = []  # (line, consumed, line_cost, line_revenue)
            for line in cart:
                consumed = self.inventory_repo.consume_fifo(conn, line.product_id, line.qty)
                line_cost = sum(qty_taken * cost for _, qty_taken, cost, _sp in consumed)

                if line.override_price is not None:
                    # Cart override: ONE flat price for the whole line, no
                    # matter which batches were actually drawn from. Never
                    # written back to the product or any batch.
                    line_revenue = round(line.qty * line.override_price, 2)
                else:
                    # No override: revenue follows each consumed batch's
                    # OWN default sale price (falls back to the product's
                    # current price if a batch never had one set).
                    line_revenue = round(sum(
                        qty_taken * (sale_price if sale_price is not None else (line.fallback_price or 0))
                        for _, qty_taken, _cost, sale_price in consumed
                    ), 2)

                line_results.append((line, consumed, line_cost, line_revenue))

            subtotal = round(sum(lr[3] for lr in line_results), 2)
            total = round(subtotal - discount + tax, 2)
            change_due = round(amount_paid - total, 2)

            sale_id = self.sales_repo.create_sale_header(
                conn, customer_id, subtotal, discount, tax, total
            )

            total_cost = 0.0
            for line, consumed, line_cost, line_revenue in line_results:
                total_cost += line_cost
                weighted_cost_per_unit = round(line_cost / line.qty, 4) if line.qty else 0.0
                effective_unit_price = round(line_revenue / line.qty, 4) if line.qty else 0.0

                sale_item_id = self.sales_repo.add_sale_item(
                    conn, sale_id, line.product_id, line.product_name,
                    line.qty, effective_unit_price, weighted_cost_per_unit, line_revenue,
                )
                self.sales_repo.add_sale_item_batches(conn, sale_item_id, consumed)

            self.sales_repo.add_payment(conn, sale_id, payment_method, amount_paid, change_due)

            gross_profit = round(subtotal - total_cost, 2)

            return SaleResult(
                sale_id=sale_id,
                subtotal=subtotal,
                total=total,
                change_due=change_due,
                cost_of_goods_sold=round(total_cost, 2),
                gross_profit=gross_profit,
            )

    # ------------------------------------------------------------ history

    def list_sales(self, limit: int = 500):
        from app.database.connection import get_connection
        conn = get_connection()
        try:
            return self.sales_repo.list_all_sales(conn, limit=limit)
        finally:
            conn.close()

    def get_sale_detail(self, sale_id: int):
        """Returns (sale_row, payment_row, [sale_item_rows]) for receipts
        and the history detail view."""
        from app.database.connection import get_connection
        conn = get_connection()
        try:
            sale = self.sales_repo.get_sale(conn, sale_id)
            payment = self.sales_repo.get_payment(conn, sale_id)
            items = self.sales_repo.get_sale_items(conn, sale_id)
            return sale, payment, items
        finally:
            conn.close()
