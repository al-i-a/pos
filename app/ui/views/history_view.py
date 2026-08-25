"""
app/ui/views/history_view.py

Feature spec section 18 (historical transaction protection): this
screen only ever displays what was actually recorded on each sale - it
never recalculates using current product prices, so a sale from
yesterday still shows yesterday's actual price even if today's default
price has changed since.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QHeaderView,
)

from app.services.sales_service import SalesService
from app.ui.dialogs.receipt_dialog import ReceiptDialog


class HistoryView(QWidget):
    def __init__(self):
        super().__init__()
        self.sales_service = SalesService()
        self._sales_cache = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        heading = QLabel("Sales History")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        layout.addWidget(heading)

        hint = QLabel("Double-click a sale to view its receipt, reprint, or export as PDF.")
        hint.setStyleSheet("color: #6B7789; font-size: 11px;")
        layout.addWidget(hint)

        cols = ("id", "date", "total", "payment", "paid", "change")
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(["Sale #", "Date/Time", "Total", "Payment", "Paid", "Change"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self._open_receipt)
        layout.addWidget(self.table, stretch=1)

        self.refresh()

    def on_shown(self):
        self.refresh()

    def refresh(self):
        sales = self.sales_service.list_sales()
        self._sales_cache = sales
        self.table.setRowCount(len(sales))
        for row, s in enumerate(sales):
            self.table.setItem(row, 0, QTableWidgetItem(str(s["id"])))
            self.table.setItem(row, 1, QTableWidgetItem(s["date"]))
            self.table.setItem(row, 2, QTableWidgetItem(f'{s["total"]:.2f}'))
            self.table.setItem(row, 3, QTableWidgetItem(s["payment_method"] or ""))
            self.table.setItem(row, 4, QTableWidgetItem(f'{(s["amount_paid"] or 0):.2f}'))
            self.table.setItem(row, 5, QTableWidgetItem(f'{(s["change_due"] or 0):.2f}'))

    def _open_receipt(self, index):
        row = index.row()
        if not (0 <= row < len(self._sales_cache)):
            return
        sale_id = self._sales_cache[row]["id"]
        sale, payment, items = self.sales_service.get_sale_detail(sale_id)
        dialog = ReceiptDialog(sale, payment, items, parent=self)
        dialog.exec()
