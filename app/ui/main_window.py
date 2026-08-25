"""
app/ui/main_window.py

Top-level window: sidebar navigation + stacked pages, mirroring the
original Tkinter app's Dashboard / Sell / Products / Sales History
layout. Pages beyond Products are placeholders for now - this phase is
about proving the architecture (UI -> service -> repository -> DB), not
migrating every screen yet (that's migration spec Phase 4).
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QStackedWidget, QSizePolicy,
)
from PySide6.QtCore import Qt

from app.ui.views.products_view import ProductsView
from app.ui.views.sell_view import SellView
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.history_view import HistoryView
from app.ui.views.expenses_view import ExpensesView
from app.ui.views.barcode_view import BarcodeView


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("POS")
        self.resize(1150, 700)

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- sidebar ---
        sidebar = QWidget()
        sidebar.setFixedWidth(180)
        sidebar.setStyleSheet("background-color: #1F2A3C;")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        brand = QLabel("⬢ POS")
        brand.setStyleSheet("color: white; font-size: 18px; font-weight: bold; padding: 20px;")
        sidebar_layout.addWidget(brand)

        self.stack = QStackedWidget()
        self.nav_buttons = {}

        pages = [
            ("Dashboard", DashboardView()),
            ("Sell", SellView()),
            ("Products", ProductsView()),
            ("Sales History", HistoryView()),
            ("Expenses", ExpensesView()),
            ("Barcode Labels", BarcodeView()),
        ]
        for name, widget in pages:
            self.stack.addWidget(widget)
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setStyleSheet(self._nav_button_style())
            btn.clicked.connect(lambda checked, n=name: self._show_page(n))
            sidebar_layout.addWidget(btn)
            self.nav_buttons[name] = btn

        sidebar_layout.addStretch()
        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.stack, stretch=1)

        self._show_page("Sell")

    def _nav_button_style(self):
        return """
            QPushButton {
                color: #E7EBF0; background-color: #1F2A3C; border: none;
                text-align: left; padding: 12px 20px; font-size: 13px;
            }
            QPushButton:hover { background-color: #29374E; }
            QPushButton:checked { background-color: #2E6BE6; color: white; font-weight: bold; }
        """

    def _show_page(self, name: str):
        index_map = {n: i for i, n in enumerate(self.nav_buttons.keys())}
        self.stack.setCurrentIndex(index_map[name])
        for n, btn in self.nav_buttons.items():
            btn.setChecked(n == name)
        current = self.stack.currentWidget()
        if hasattr(current, "on_shown"):
            current.on_shown()
