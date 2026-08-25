"""
app/ui/views/dashboard_view.py

Feature spec section 16: revenue, cost of goods sold, gross profit,
total expenses, net profit - for today/week/month/all-time.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QFrame,
)
from PySide6.QtCore import Qt

from app.services.dashboard_service import DashboardService

PERIOD_LABELS = {"today": "Today", "week": "This Week", "month": "This Month", "all": "All Time"}


class DashboardView(QWidget):
    def __init__(self):
        super().__init__()
        self.service = DashboardService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        top_row = QHBoxLayout()
        heading = QLabel("Dashboard")
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        top_row.addWidget(heading)
        top_row.addStretch()

        top_row.addWidget(QLabel("Period:"))
        self.period_box = QComboBox()
        for key, label in PERIOD_LABELS.items():
            self.period_box.addItem(label, userData=key)
        self.period_box.currentIndexChanged.connect(self.refresh)
        top_row.addWidget(self.period_box)
        layout.addLayout(top_row)

        cards_row = QHBoxLayout()
        layout.addLayout(cards_row)

        self.card_labels = {}
        card_defs = [
            ("revenue", "Revenue"),
            ("cost_of_goods_sold", "Cost of Goods Sold"),
            ("gross_profit", "Gross Profit"),
            ("total_expenses", "Total Expenses"),
            ("net_profit", "Net / Actual Profit"),
        ]
        for key, title in card_defs:
            card = QFrame()
            card.setStyleSheet(
                "QFrame { background-color: white; border: 1px solid #E1E5EA; border-radius: 4px; }"
            )
            card_layout = QVBoxLayout(card)
            value_label = QLabel("0.00")
            value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #2E6BE6;")
            title_label = QLabel(title)
            title_label.setStyleSheet("color: #6B7789; font-size: 10px;")
            card_layout.addWidget(value_label)
            card_layout.addWidget(title_label)
            cards_row.addWidget(card)
            self.card_labels[key] = value_label

        self.sale_count_label = QLabel("")
        self.sale_count_label.setStyleSheet("color: #6B7789; margin-top: 12px;")
        layout.addWidget(self.sale_count_label)

        layout.addStretch()
        self.refresh()

    def on_shown(self):
        self.refresh()

    def refresh(self):
        period = self.period_box.currentData() or "today"
        summary = self.service.get_summary(period)

        self.card_labels["revenue"].setText(f"{summary.revenue:.2f}")
        self.card_labels["cost_of_goods_sold"].setText(f"{summary.cost_of_goods_sold:.2f}")
        self.card_labels["gross_profit"].setText(f"{summary.gross_profit:.2f}")
        self.card_labels["total_expenses"].setText(f"{summary.total_expenses:.2f}")

        net_label = self.card_labels["net_profit"]
        net_label.setText(f"{summary.net_profit:.2f}")
        net_label.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {'#2E9E5B' if summary.net_profit >= 0 else '#D64545'};"
        )

        self.sale_count_label.setText(f"{summary.sale_count} sale(s) in this period")
