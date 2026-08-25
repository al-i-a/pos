"""
app/services/purchase_service.py

Receiving new inventory (feature spec section 1). A new purchase is
always a NEW batch - the old batch's cost/sale price is left exactly
as it was. This is the "shopkeeper buys 10 more pencils at a new price"
operation from the spec's own example.
"""

from typing import Optional

from app.database.connection import transaction
from app.repositories.inventory_repository import InventoryRepository


class PurchaseValidationError(Exception):
    pass


class PurchaseService:
    def __init__(self, inventory_repo: Optional[InventoryRepository] = None):
        self.inventory_repo = inventory_repo or InventoryRepository()

    def receive_stock(self, product_id: int, qty: int, cost_price: float,
                       sale_price: float = None, supplier_id: int = None) -> int:
        if qty <= 0:
            raise PurchaseValidationError("Quantity received must be positive.")
        if cost_price < 0:
            raise PurchaseValidationError("Cost price cannot be negative.")
        with transaction() as conn:
            return self.inventory_repo.add_batch(
                conn, product_id, qty, cost_price, sale_price=sale_price, supplier_id=supplier_id
            )
