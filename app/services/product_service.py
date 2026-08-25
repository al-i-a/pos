"""
app/services/product_service.py

Business rules for products. The UI calls this, never the repository
directly (migration spec section 5). Validation and business decisions
live here; SQL lives in the repository; widgets live in the UI layer.
"""

from typing import List, Optional

from app.models.product import Product
from app.repositories.product_repository import ProductRepository


class ProductValidationError(Exception):
    pass


class ProductService:
    def __init__(self, repository: Optional[ProductRepository] = None):
        self.repository = repository or ProductRepository()

    def list_products(self, search: Optional[str] = None) -> List[Product]:
        return self.repository.list_all(search=search)

    def get_product(self, product_id: int) -> Optional[Product]:
        return self.repository.get_by_id(product_id)

    def find_by_barcode(self, barcode: str) -> Optional[Product]:
        return self.repository.get_by_barcode(barcode)

    def create_product(self, name: str, barcode: str, category_id, price: float, margin: float) -> int:
        if not name.strip():
            raise ProductValidationError("Product name is required.")
        if price < 0:
            raise ProductValidationError("Price cannot be negative.")
        product = Product(
            id=None, name=name.strip(), barcode=barcode.strip() or None,
            category_id=category_id, price=price, profit_margin=margin,
        )
        return self.repository.create(product)

    def update_product(self, product_id: int, name: str, barcode: str, category_id, price: float, margin: float):
        if not name.strip():
            raise ProductValidationError("Product name is required.")
        existing = self.repository.get_by_id(product_id)
        if existing is None:
            raise ProductValidationError("Product no longer exists.")
        existing.name = name.strip()
        existing.barcode = barcode.strip() or None
        existing.category_id = category_id
        existing.price = price
        existing.profit_margin = margin
        self.repository.update(existing)

    def delete_product(self, product_id: int):
        self.repository.delete(product_id)
