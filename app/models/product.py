"""
app/models/product.py

Plain data representation of a product. Models carry no database or UI
logic - that's the repository's and service's job respectively.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Product:
    id: Optional[int]
    name: str
    barcode: Optional[str]
    category_id: Optional[int]
    price: float
    profit_margin: float
    is_active: bool = True

    # Computed/joined fields, not columns on `products` itself - populated
    # by the repository from stock_batches when needed.
    stock: int = 0
    avg_cost: float = 0.0

    @staticmethod
    def from_row(row) -> "Product":
        return Product(
            id=row["id"],
            name=row["name"],
            barcode=row["barcode"],
            category_id=row["category_id"],
            price=row["price"],
            profit_margin=row["profit_margin"],
            is_active=bool(row["is_active"]),
            stock=row["stock"] if "stock" in row.keys() else 0,
            avg_cost=row["avg_cost"] if "avg_cost" in row.keys() else 0.0,
        )
