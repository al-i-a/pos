"""
app/services/expense_service.py
"""

from datetime import datetime
from typing import List, Optional

from app.repositories.expense_repository import ExpenseRepository


class ExpenseValidationError(Exception):
    pass


class ExpenseService:
    def __init__(self, repository: Optional[ExpenseRepository] = None):
        self.repository = repository or ExpenseRepository()

    def add_expense(self, category: str, title: str, amount: float,
                     date: Optional[str] = None, payment_method: str = None,
                     notes: str = None) -> int:
        if not title.strip():
            raise ExpenseValidationError("Expense title is required.")
        if amount <= 0:
            raise ExpenseValidationError("Expense amount must be positive.")
        date = date or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.repository.create(category, title.strip(), amount, date, payment_method, notes)

    def list_expenses(self, since: Optional[str] = None) -> List:
        return self.repository.list_all(since=since)

    def total_expenses(self, since: Optional[str] = None) -> float:
        return self.repository.total_since(since=since)

    def delete_expense(self, expense_id: int):
        self.repository.delete(expense_id)
