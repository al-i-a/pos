"""
app/repositories/product_repository.py

All direct SQL for products lives here. Services call this; nothing
above the repository layer should write raw SQL against `products` or
`stock_batches`.
"""

from typing import List, Optional

from app.database.connection import get_connection, transaction
from app.models.product import Product


class ProductRepository:

    def list_all(self, search: Optional[str] = None) -> List[Product]:
        conn = get_connection()
        try:
            query = """
                SELECT p.*,
                       COALESCE(SUM(b.qty_remaining), 0) as stock,
                       COALESCE(
                           SUM(b.qty_remaining * b.cost_price) * 1.0
                           / NULLIF(SUM(b.qty_remaining), 0), 0
                       ) as avg_cost
                FROM products p
                LEFT JOIN stock_batches b ON b.product_id = p.id AND b.qty_remaining > 0
            """
            params = ()
            if search:
                query += " WHERE p.name LIKE ? OR p.barcode LIKE ?"
                like = f"%{search}%"
                params = (like, like)
            query += " GROUP BY p.id ORDER BY p.name"
            rows = conn.execute(query, params).fetchall()
            return [Product.from_row(r) for r in rows]
        finally:
            conn.close()

    def get_by_id(self, product_id: int) -> Optional[Product]:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT p.*,
                       COALESCE(SUM(b.qty_remaining), 0) as stock,
                       COALESCE(
                           SUM(b.qty_remaining * b.cost_price) * 1.0
                           / NULLIF(SUM(b.qty_remaining), 0), 0
                       ) as avg_cost
                FROM products p
                LEFT JOIN stock_batches b ON b.product_id = p.id AND b.qty_remaining > 0
                WHERE p.id = ?
                GROUP BY p.id
                """,
                (product_id,),
            ).fetchone()
            return Product.from_row(row) if row else None
        finally:
            conn.close()

    def get_by_barcode(self, barcode: str) -> Optional[Product]:
        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM products WHERE barcode = ?", (barcode,)).fetchone()
            return self.get_by_id(row["id"]) if row else None
        finally:
            conn.close()

    def create(self, product: Product) -> int:
        with transaction() as conn:
            cur = conn.execute(
                """INSERT INTO products (name, barcode, category_id, price, profit_margin, is_active)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (product.name, product.barcode, product.category_id, product.price,
                 product.profit_margin, int(product.is_active)),
            )
            return cur.lastrowid

    def update(self, product: Product):
        with transaction() as conn:
            conn.execute(
                """UPDATE products SET name=?, barcode=?, category_id=?, price=?,
                   profit_margin=?, is_active=? WHERE id=?""",
                (product.name, product.barcode, product.category_id, product.price,
                 product.profit_margin, int(product.is_active), product.id),
            )

    def delete(self, product_id: int):
        with transaction() as conn:
            conn.execute("DELETE FROM products WHERE id=?", (product_id,))
