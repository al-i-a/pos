"""
app/ui/views/barcode_view.py

Feature spec sections 9-10: pick a product, choose how many labels,
generate a printable sheet. All labels carry the SAME barcode value -
the barcode identifies the product, not the individual physical unit.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QLineEdit,
    QPushButton, QMessageBox,
)

from app.services.product_service import ProductService
from app.services.barcode_service import BarcodeService, BarcodeValidationError
from app.services.receipt_service import ReceiptService


class BarcodeView(QWidget):
    def __init__(self):
        super().__init__()
        self.product_service = ProductService()
        self.barcode_service = BarcodeService()
        self.printer = ReceiptService()
        self._products = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        heading = QLabel("Barcode Labels")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        layout.addWidget(heading)

        hint = QLabel(
            "Select a product and how many labels to print. All labels for a "
            "product share the same barcode - scan one and increase quantity "
            "manually for multiple units, rather than scanning each one."
        )
        hint.setStyleSheet("color: #6B7789; font-size: 11px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        form_row = QHBoxLayout()
        form_row.addWidget(QLabel("Product:"))
        self.product_box = QComboBox()
        self.product_box.setMinimumWidth(260)
        form_row.addWidget(self.product_box, stretch=1)
        form_row.addWidget(QLabel("Copies:"))
        self.copies_box = QLineEdit("20")
        self.copies_box.setFixedWidth(60)
        form_row.addWidget(self.copies_box)
        layout.addLayout(form_row)

        btn_row = QHBoxLayout()
        generate_btn = QPushButton("Generate Label Sheet (PDF)")
        generate_btn.setStyleSheet("background-color: #2E6BE6; color: white; font-weight: bold; padding: 8px;")
        generate_btn.clicked.connect(self._generate)
        btn_row.addWidget(generate_btn)
        layout.addLayout(btn_row)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #6B7789; margin-top: 8px;")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        layout.addStretch()
        self.refresh()

    def on_shown(self):
        self.refresh()

    def refresh(self):
        self._products = self.product_service.list_products()
        self.product_box.clear()
        for p in self._products:
            label = f"{p.name}" + (f"  ({p.barcode})" if p.barcode else "  (no barcode set)")
            self.product_box.addItem(label, userData=p.id)

    def _generate(self):
        idx = self.product_box.currentIndex()
        if idx < 0 or idx >= len(self._products):
            QMessageBox.information(self, "No product", "Select a product first.")
            return
        product = self._products[idx]
        try:
            copies = int(self.copies_box.text())
        except ValueError:
            QMessageBox.warning(self, "Invalid copies", "Enter a whole number of labels.")
            return

        try:
            path = self.barcode_service.generate_label_sheet_pdf(product.name, product.barcode, copies)
        except BarcodeValidationError as e:
            QMessageBox.warning(self, "Cannot generate labels", str(e))
            return

        self.status_label.setText(f"Saved {copies} label(s) to:\n{path}")

        if QMessageBox.question(
            self, "Print now?", "Label sheet saved. Send it to the printer now?"
        ) == QMessageBox.Yes:
            ok, msg = self.printer.print_file(path)
            if not ok:
                QMessageBox.warning(self, "Print", msg)
