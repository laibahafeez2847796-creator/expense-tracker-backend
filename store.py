from datetime import date

from database import get_session
from models import Expense


def _expense_to_dict(expense: Expense) -> dict:
    return {
        "id": expense.id,
        "user_id": expense.user_id,
        "title": expense.title,
        "category": expense.category,
        "amount": expense.amount,
        "date": expense.date,
    }


class ExpenseStore:
    def create(
        self,
        user_id: int,
        title: str,
        category: str,
        amount: float,
        expense_date: date,
    ) -> dict:
        with get_session() as session:
            expense = Expense(
                user_id=user_id,
                title=title,
                category=category,
                amount=amount,
                date=expense_date,
            )
            session.add(expense)
            session.flush()
            return _expense_to_dict(expense)

    def get_all(self, user_id: int, *, is_admin: bool = False) -> list[dict]:
        with get_session() as session:
            query = session.query(Expense)
            if not is_admin:
                query = query.filter(Expense.user_id == user_id)
            expenses = query.order_by(Expense.id).all()
            return [_expense_to_dict(expense) for expense in expenses]

    def get_by_id(self, expense_id: int, user_id: int, *, is_admin: bool = False) -> dict | None:
        with get_session() as session:
            expense = session.get(Expense, expense_id)
            if expense is None:
                return None
            if not is_admin and expense.user_id != user_id:
                return None
            return _expense_to_dict(expense)

    def update(
        self, expense_id: int, user_id: int, updates: dict, *, is_admin: bool = False
    ) -> dict | None:
        with get_session() as session:
            expense = session.get(Expense, expense_id)
            if expense is None:
                return None
            if not is_admin and expense.user_id != user_id:
                return None

            for key, value in updates.items():
                if value is not None and key != "user_id" and hasattr(expense, key):
                    setattr(expense, key, value)

            session.flush()
            return _expense_to_dict(expense)

    def delete(self, expense_id: int, user_id: int, *, is_admin: bool = False) -> bool:
        with get_session() as session:
            expense = session.get(Expense, expense_id)
            if expense is None:
                return False
            if not is_admin and expense.user_id != user_id:
                return False
            session.delete(expense)
            return True

    def filter_by_category(
        self, category: str, user_id: int, *, is_admin: bool = False
    ) -> list[dict]:
        with get_session() as session:
            query = session.query(Expense).filter(Expense.category == category)
            if not is_admin:
                query = query.filter(Expense.user_id == user_id)
            expenses = query.all()
            return [{"title": expense.title, "amount": expense.amount} for expense in expenses]

    def total_spending(self, user_id: int, *, is_admin: bool = False) -> float:
        expenses = self.get_all(user_id, is_admin=is_admin)
        return sum(expense["amount"] for expense in expenses)

    def spending_by_category(self, user_id: int, *, is_admin: bool = False) -> dict[str, float]:
        totals: dict[str, float] = {}
        for expense in self.get_all(user_id, is_admin=is_admin):
            category = expense["category"]
            totals[category] = totals.get(category, 0) + expense["amount"]
        return totals


store = ExpenseStore()
