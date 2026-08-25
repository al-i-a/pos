"""
app/services/dashboard_service.py

Financial summary for the dashboard (feature spec sections 15-16):

    Gross Profit = Sales Revenue - Cost of Goods Sold
    Net Profit   = Gross Profit  - Business Expenses

Cost of Goods Sold comes from sale_items.cost_price (the REAL, FIFO
batch cost recorded at the time of sale - see SalesService), never from
current product/batch prices, so this stays accurate even after prices
change later (spec section 18).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from app.database.connection import get_connection
from app.repositories.expense_repository import ExpenseRepository

PERIODS = {
    "today": 0,
    "week": 7,
    "month": 30,
    "all": None,
}


@dataclass
class FinancialSummary:
    period: str
    revenue: float
    cost_of_goods_sold: float
    gross_profit: float
    total_expenses: float
    net_profit: float
    sale_count: int


class DashboardService:
    def __init__(self, expense_repo: Optional[ExpenseRepository] = None):
        self.expense_repo = expense_repo or ExpenseRepository()

    def _since(self, period: str) -> Optional[str]:
        days = PERIODS.get(period, 0)
        if days is None:
            return None
        if days == 0:
            return datetime.now().strftime("%Y-%m-%d 00:00:00")
        return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00")

    def get_summary(self, period: str = "today") -> FinancialSummary:
        since = self._since(period)
        conn = get_connection()
        try:
            if since:
                sales_row = conn.execute(
                    "SELECT COUNT(*) as cnt, COALESCE(SUM(total),0) as revenue FROM sales WHERE date >= ?",
                    (since,),
                ).fetchone()
                cogs_row = conn.execute(
                    """SELECT COALESCE(SUM(si.cost_price * si.qty), 0) as cogs
                       FROM sale_items si JOIN sales s ON si.sale_id = s.id
                       WHERE s.date >= ?""",
                    (since,),
                ).fetchone()
            else:
                sales_row = conn.execute(
                    "SELECT COUNT(*) as cnt, COALESCE(SUM(total),0) as revenue FROM sales"
                ).fetchone()
                cogs_row = conn.execute(
                    "SELECT COALESCE(SUM(cost_price * qty), 0) as cogs FROM sale_items"
                ).fetchone()
        finally:
            conn.close()

        revenue = sales_row["revenue"]
        cogs = cogs_row["cogs"]
        gross_profit = round(revenue - cogs, 2)
        expenses_total = self.expense_repo.total_since(since)
        net_profit = round(gross_profit - expenses_total, 2)

        return FinancialSummary(
            period=period,
            revenue=round(revenue, 2),
            cost_of_goods_sold=round(cogs, 2),
            gross_profit=gross_profit,
            total_expenses=round(expenses_total, 2),
            net_profit=net_profit,
            sale_count=sales_row["cnt"],
        )

    def get_all_period_summaries(self) -> dict:
        return {p: self.get_summary(p) for p in PERIODS}
