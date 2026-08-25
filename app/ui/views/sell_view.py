"""
app/ui/views/sell_view.py

The checkout screen. Implements feature-spec sections 4, 6-8, 11-13, 20.

Continuous quantity fix (section 8): the bug in the old version was that
incrementing quantity rebuilt the cart table, which silently cleared Qt's
row selection - so every "+" press required reselecting the row. The fix
here is structural: `self.selected_row` is tracked independently of the
table widget's own selection state, and after every cart mutation we
rebuild the table AND explicitly call `table.selectRow(self.selected_row)`
to restore it. Pressing +/- repeatedly now works without reselecting.

Cart price override (section 4): editing the Price cell in the cart
table sets a per-line override that is used ONLY for this sale - it's
passed to SalesService as CartLine.override_price and is never written
to the product or any inventory batch.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QCheckBox,
    QMessageBox, QAbstractItemView,
)
from PySide6.QtCore import Qt

from app.services.product_service import ProductService
from app.services.sales_service import SalesService, CartLine, InsufficientStockError
from app.ui.dialogs.receipt_dialog import ReceiptDialog


class SellView(QWidget):
    def __init__(self):
        super().__init__()
        self.product_service = ProductService()
        self.sales_service = SalesService()

        self.cart = []
        self.selected_row = None
        self._updating_table = False
        self._catalog_cache = []

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)

        left = QVBoxLayout()
        root.addLayout(left, stretch=2)

        heading = QLabel("Point of Sale")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        left.addWidget(heading)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Scan barcode or search product, then press Enter...")
        self.search_box.setStyleSheet("font-size: 13px; padding: 6px;")
        self.search_box.returnPressed.connect(self._on_search_enter)
        self.search_box.textChanged.connect(self._refresh_catalog)
        left.addWidget(self.search_box)

        self.catalog_table = QTableWidget(0, 3)
        self.catalog_table.setHorizontalHeaderLabels(["Product", "Price", "Stock"])
        self.catalog_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.catalog_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.catalog_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.catalog_table.doubleClicked.connect(self._on_catalog_double_click)
        left.addWidget(self.catalog_table, stretch=1)

        right = QVBoxLayout()
        root.addLayout(right, stretch=1)

        cart_heading = QLabel("Cart")
        cart_heading.setStyleSheet("font-size: 15px; font-weight: bold;")
        right.addWidget(cart_heading)

        self.cart_table = QTableWidget(0, 4)
        self.cart_table.setHorizontalHeaderLabels(["Item", "Qty", "Price", "Subtotal"])
        self.cart_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.cart_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.cart_table.itemSelectionChanged.connect(self._on_cart_selection_changed)
        self.cart_table.itemChanged.connect(self._on_cart_item_changed)
        right.addWidget(self.cart_table, stretch=1)

        qty_row = QHBoxLayout()
        minus_btn = QPushButton("-  Qty")
        minus_btn.clicked.connect(lambda: self._change_qty(-1))
        plus_btn = QPushButton("+  Qty")
        plus_btn.clicked.connect(lambda: self._change_qty(1))
        remove_btn = QPushButton("Remove")
        remove_btn.clicked.connect(self._remove_selected)
        qty_row.addWidget(minus_btn)
        qty_row.addWidget(plus_btn)
        qty_row.addWidget(remove_btn)
        right.addLayout(qty_row)

        hint = QLabel("Tip: double-click Price in the cart to override it for this sale only.")
        hint.setStyleSheet("color: #6B7789; font-size: 10px;")
        hint.setWordWrap(True)
        right.addWidget(hint)

        self.discount_tax_toggle = QCheckBox("Add discount / tax to this sale")
        self.discount_tax_toggle.stateChanged.connect(self._toggle_discount_tax)
        right.addWidget(self.discount_tax_toggle)

        dt_row = QHBoxLayout()
        self.discount_box = QLineEdit("0")
        self.discount_box.setPlaceholderText("Discount")
        self.tax_box = QLineEdit("0")
        self.tax_box.setPlaceholderText("Tax")
        dt_row.addWidget(self.discount_box)
        dt_row.addWidget(self.tax_box)
        self.discount_tax_widget = QWidget()
        self.discount_tax_widget.setLayout(dt_row)
        self.discount_tax_widget.setVisible(False)
        right.addWidget(self.discount_tax_widget)
        self.discount_box.textChanged.connect(self._recalc_totals)
        self.tax_box.textChanged.connect(self._recalc_totals)

        self.total_label = QLabel("Total: 0.00")
        self.total_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #2E6BE6;")
        right.addWidget(self.total_label)

        pay_row = QHBoxLayout()
        pay_row.addWidget(QLabel("Payment:"))
        self.payment_method = QComboBox()
        self.payment_method.addItems(["Cash", "Card", "Mobile Payment", "Other"])
        pay_row.addWidget(self.payment_method)
        right.addLayout(pay_row)

        paid_row = QHBoxLayout()
        paid_row.addWidget(QLabel("Amount Paid:"))
        self.amount_paid_box = QLineEdit("0")
        paid_row.addWidget(self.amount_paid_box)
        right.addLayout(paid_row)

        complete_btn = QPushButton("Complete Sale")
        complete_btn.setStyleSheet(
            "background-color: #2E6BE6; color: white; font-weight: bold; padding: 10px;"
        )
        complete_btn.clicked.connect(self._complete_sale)
        right.addWidget(complete_btn)

        clear_btn = QPushButton("Clear Cart")
        clear_btn.clicked.connect(self._clear_cart)
        right.addWidget(clear_btn)

        self._refresh_catalog()

    def on_shown(self):
        self._refresh_catalog()
        self.search_box.setFocus()

    # ------------------------------------------------------------ catalog

    def _refresh_catalog(self):
        term = self.search_box.text().strip() or None
        products = self.product_service.list_products(search=term)
        self._catalog_cache = products
        self.catalog_table.setRowCount(len(products))
        for row, p in enumerate(products):
            self.catalog_table.setItem(row, 0, QTableWidgetItem(p.name))
            self.catalog_table.setItem(row, 1, QTableWidgetItem(f"{p.price:.2f}"))
            self.catalog_table.setItem(row, 2, QTableWidgetItem(str(p.stock)))
            self.catalog_table.item(row, 0).setData(Qt.UserRole, p.id)

    def _on_search_enter(self):
        term = self.search_box.text().strip()
        if not term:
            return
        product = self.product_service.find_by_barcode(term)
        if product:
            self._add_to_cart(product)
            self.search_box.clear()
            return
        if len(self._catalog_cache) == 1:
            self._add_to_cart(self._catalog_cache[0])
            self.search_box.clear()

    def _on_catalog_double_click(self, index):
        row = index.row()
        if 0 <= row < len(self._catalog_cache):
            self._add_to_cart(self._catalog_cache[row])

    # ---------------------------------------------------------------- cart

    def _add_to_cart(self, product):
        for line in self.cart:
            if line["product_id"] == product.id:
                if line["qty"] + 1 > product.stock:
                    self._warn_stock(product.name, product.stock, line["qty"])
                    return
                line["qty"] += 1
                self._refresh_cart_table()
                return
        if product.stock <= 0:
            QMessageBox.warning(self, "Out of stock", f'"{product.name}" has no stock available.')
            return
        self.cart.append({
            "product_id": product.id, "product_name": product.name, "qty": 1,
            "default_price": product.price, "override_price": None, "stock": product.stock,
        })
        self._refresh_cart_table()
        self.selected_row = len(self.cart) - 1
        self.cart_table.selectRow(self.selected_row)

    def _warn_stock(self, name, stock, already_in_cart):
        QMessageBox.warning(
            self, "Not enough stock",
            f'"{name}" only has {stock} in stock ({already_in_cart} already in cart).\n\n'
            f'Increase inventory in Products before selling more.'
        )

    def _refresh_cart_table(self):
        self._updating_table = True
        self.cart_table.setRowCount(len(self.cart))
        for row, line in enumerate(self.cart):
            price = line["override_price"] if line["override_price"] is not None else line["default_price"]
            subtotal = round(line["qty"] * price, 2)

            name_item = QTableWidgetItem(line["product_name"])
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            qty_item = QTableWidgetItem(str(line["qty"]))
            qty_item.setFlags(qty_item.flags() & ~Qt.ItemIsEditable)
            price_item = QTableWidgetItem(f"{price:.2f}")
            subtotal_item = QTableWidgetItem(f"{subtotal:.2f}")
            subtotal_item.setFlags(subtotal_item.flags() & ~Qt.ItemIsEditable)

            self.cart_table.setItem(row, 0, name_item)
            self.cart_table.setItem(row, 1, qty_item)
            self.cart_table.setItem(row, 2, price_item)
            self.cart_table.setItem(row, 3, subtotal_item)
        self._updating_table = False

        if self.selected_row is not None and 0 <= self.selected_row < len(self.cart):
            self.cart_table.selectRow(self.selected_row)
        self._recalc_totals()

    def _on_cart_selection_changed(self):
        rows = self.cart_table.selectionModel().selectedRows()
        if rows:
            self.selected_row = rows[0].row()

    def _on_cart_item_changed(self, item):
        if self._updating_table:
            return
        if item.column() != 2:
            return
        row = item.row()
        if not (0 <= row < len(self.cart)):
            return
        try:
            new_price = float(item.text())
            if new_price < 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid price", "Enter a valid non-negative price.")
            self._refresh_cart_table()
            return
        line = self.cart[row]
        line["override_price"] = new_price if abs(new_price - line["default_price"]) > 1e-9 else None
        self._refresh_cart_table()

    def _change_qty(self, delta):
        if self.selected_row is None and len(self.cart) == 1:
            self.selected_row = 0
        if self.selected_row is None or not (0 <= self.selected_row < len(self.cart)):
            QMessageBox.information(self, "No item selected", "Select a cart item first.")
            return
        line = self.cart[self.selected_row]
        new_qty = line["qty"] + delta
        if new_qty <= 0:
            self.cart.pop(self.selected_row)
            self.selected_row = None
            self._refresh_cart_table()
            return
        if delta > 0:
            fresh = self.product_service.get_product(line["product_id"])
            if fresh and new_qty > fresh.stock:
                self._warn_stock(line["product_name"], fresh.stock, line["qty"])
                return
        line["qty"] = new_qty
        self._refresh_cart_table()

    def _remove_selected(self):
        if self.selected_row is None or not (0 <= self.selected_row < len(self.cart)):
            return
        self.cart.pop(self.selected_row)
        self.selected_row = None
        self._refresh_cart_table()

    def _clear_cart(self):
        self.cart = []
        self.selected_row = None
        self.discount_box.setText("0")
        self.tax_box.setText("0")
        self.amount_paid_box.setText("0")
        self._refresh_cart_table()

    def _toggle_discount_tax(self, state):
        self.discount_tax_widget.setVisible(bool(state))
        if not state:
            self.discount_box.setText("0")
            self.tax_box.setText("0")
        self._recalc_totals()

    def _recalc_totals(self):
        subtotal = sum(
            line["qty"] * (line["override_price"] if line["override_price"] is not None else line["default_price"])
            for line in self.cart
        )
        try:
            discount = float(self.discount_box.text() or 0)
        except ValueError:
            discount = 0.0
        try:
            tax = float(self.tax_box.text() or 0)
        except ValueError:
            tax = 0.0
        total = max(0.0, round(subtotal - discount + tax, 2))
        self.total_label.setText(f"Total: {total:.2f}")

    # ---------------------------------------------------------- checkout

    def _complete_sale(self):
        if not self.cart:
            QMessageBox.information(self, "Empty cart", "Add at least one item before checking out.")
            return
        try:
            discount = float(self.discount_box.text() or 0)
            tax = float(self.tax_box.text() or 0)
            amount_paid = float(self.amount_paid_box.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Invalid input", "Discount, tax, and amount paid must be numbers.")
            return

        cart_lines = [
            CartLine(
                product_id=line["product_id"], product_name=line["product_name"], qty=line["qty"],
                override_price=line["override_price"], fallback_price=line["default_price"],
            )
            for line in self.cart
        ]

        try:
            result = self.sales_service.complete_sale(
                cart_lines, self.payment_method.currentText(), amount_paid,
                discount=discount, tax=tax,
            )
        except InsufficientStockError as e:
            QMessageBox.critical(self, "Cannot complete sale", str(e))
            self._refresh_catalog()
            return

        sale, payment, items = self.sales_service.get_sale_detail(result.sale_id)
        dialog = ReceiptDialog(sale, payment, items, parent=self)
        dialog.exec()

        self._clear_cart()
        self._refresh_catalog()
