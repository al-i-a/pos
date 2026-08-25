"""
app/ui/views/expenses_view.py

Feature spec section 14: business expenses (rent, utilities, repairs,
etc.) not tied to inventory purchases. These feed into Net Profit on
the Dashboard via ExpenseService/DashboardService.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QTextEdit,
)

from app.services.expense_service import ExpenseService, ExpenseValidationError

CATEGORIES = ["Rent", "Utilities", "Maintenance", "Transportation", "Equipment",
              "Government Fees", "Renovation", "Other"]


class ExpensesView(QWidget):
    def __init__(self):
        super().__init__()
        self.service = ExpenseService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        heading = QLabel("Business Expenses")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        layout.addWidget(heading)

        form_row = QHBoxLayout()

        self.category_box = QComboBox()
        self.category_box.addItems(CATEGORIES)
        self.title_box = QLineEdit()
        self.title_box.setPlaceholderText("Title (e.g. Shop Rent - August)")
        self.amount_box = QLineEdit()
        self.amount_box.setPlaceholderText("Amount")
        self.payment_box = QComboBox()
        self.payment_box.addItems(["Cash", "Bank Transfer", "Card", "Other"])

        form_row.addWidget(QLabel("Category:"))
        form_row.addWidget(self.category_box)
        form_row.addWidget(self.title_box, stretch=1)
        form_row.addWidget(QLabel("Amount:"))
        form_row.addWidget(self.amount_box)
        form_row.addWidget(QLabel("Paid via:"))
        form_row.addWidget(self.payment_box)
        layout.addLayout(form_row)

        self.notes_box = QLineEdit()
        self.notes_box.setPlaceholderText("Notes (optional)")
        layout.addWidget(self.notes_box)

        add_btn = QPushButton("Add Expense")
        add_btn.setStyleSheet("background-color: #2E6BE6; color: white; font-weight: bold; padding: 8px;")
        add_btn.clicked.connect(self._add_expense)
        layout.addWidget(add_btn)

        cols = ("date", "category", "title", "amount", "payment", "notes")
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(["Date", "Category", "Title", "Amount", "Paid via", "Notes"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table, stretch=1)

        self.total_label = QLabel("")
        self.total_label.setStyleSheet("font-weight: bold; margin-top: 6px;")
        layout.addWidget(self.total_label)

        self.refresh()

    def on_shown(self):
        self.refresh()

    def _add_expense(self):
        try:
            amount = float(self.amount_box.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a valid amount.")
            return
        try:
            self.service.add_expense(
                self.category_box.currentText(), self.title_box.text(), amount,
                payment_method=self.payment_box.currentText(), notes=self.notes_box.text() or None,
            )
        except ExpenseValidationError as e:
            QMessageBox.warning(self, "Invalid expense", str(e))
            return

        self.title_box.clear()
        self.amount_box.clear()
        self.notes_box.clear()
        self.refresh()

    def refresh(self):
        expenses = self.service.list_expenses()
        self.table.setRowCount(len(expenses))
        for row, e in enumerate(expenses):
            self.table.setItem(row, 0, QTableWidgetItem(e["date"]))
            self.table.setItem(row, 1, QTableWidgetItem(e["category"] or ""))
            self.table.setItem(row, 2, QTableWidgetItem(e["title"] or ""))
            self.table.setItem(row, 3, QTableWidgetItem(f'{e["amount"]:.2f}'))
            self.table.setItem(row, 4, QTableWidgetItem(e["payment_method"] or ""))
            self.table.setItem(row, 5, QTableWidgetItem(e["notes"] or ""))

        total = self.service.total_expenses()
        self.total_label.setText(f"Total expenses: {total:.2f}")
