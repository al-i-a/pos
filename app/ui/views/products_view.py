"""
app/ui/views/products_view.py

First real (non-placeholder) screen in the new architecture. Deliberately
kept simple - its purpose in this phase is to prove the full chain works:

    QWidget (this file)
        -> ProductService (business rules)
            -> ProductRepository (SQL)
                -> SQLite database in %APPDATA%

Full Products functionality (add/edit/restock/batches) will be ported
here in migration spec Phase 4/5, matching what already works in the
Tkinter version.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTableWidget, QTableWidgetItem, QHeaderView,
)
from PySide6.QtCore import Qt

from app.services.product_service import ProductService


class ProductsView(QWidget):
    def __init__(self):
        super().__init__()
        self.service = ProductService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        heading = QLabel("Products & Inventory")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        layout.addWidget(heading)

        search_row = QHBoxLayout()
        search_label = QLabel("Search:")
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by name or barcode...")
        self.search_box.textChanged.connect(self.refresh)
        search_row.addWidget(search_label)
        search_row.addWidget(self.search_box)
        layout.addLayout(search_row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Barcode", "Price", "Avg Cost", "Stock"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #6B7789; font-size: 11px;")
        layout.addWidget(self.status_label)

        self.refresh()

    def on_shown(self):
        self.refresh()

    def refresh(self):
        try:
            products = self.service.list_products(search=self.search_box.text().strip() or None)
        except Exception as e:
            self.status_label.setText(f"Could not load products: {e}")
            return

        self.table.setRowCount(len(products))
        for row, p in enumerate(products):
            self.table.setItem(row, 0, QTableWidgetItem(p.name))
            self.table.setItem(row, 1, QTableWidgetItem(p.barcode or ""))
            self.table.setItem(row, 2, QTableWidgetItem(f"{p.price:.2f}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{p.avg_cost:.2f}"))
            self.table.setItem(row, 4, QTableWidgetItem(str(p.stock)))

        self.status_label.setText(f"{len(products)} product(s)")
