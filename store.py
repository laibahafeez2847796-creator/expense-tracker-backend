import json
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).parent / "expenses.json"


class ExpenseStore:
    def __init__(self, data_file: Path = DATA_FILE) -> None:
        self._data_file = data_file
        self._expenses: list[dict] = []
        self._next_id = 1
        self._load()

    def _load(self) -> None:
        if not self._data_file.exists():
            return

        with self._data_file.open(encoding="utf-8") as file:
            data = json.load(file)

        self._next_id = data.get("next_id", 1)
        self._expenses = [self._deserialize_expense(item) for item in data.get("expenses", [])]

        if self._expenses:
            self._next_id = max(self._next_id, max(expense["id"] for expense in self._expenses) + 1)

    def _save(self) -> None:
        data = {
            "next_id": self._next_id,
            "expenses": [self._serialize_expense(expense) for expense in self._expenses],
        }
        with self._data_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

    @staticmethod
    def _serialize_expense(expense: dict) -> dict:
        serialized = dict(expense)
        expense_date = serialized.get("date")
        if isinstance(expense_date, date):
            serialized["date"] = expense_date.isoformat()
        return serialized

    @staticmethod
    def _deserialize_expense(expense: dict) -> dict:
        deserialized = dict(expense)
        expense_date = deserialized.get("date")
        if isinstance(expense_date, str):
            deserialized["date"] = date.fromisoformat(expense_date)
        return deserialized

    def create(self, title: str, category: str, amount: float, expense_date: date) -> dict:
        expense = {
            "id": self._next_id,
            "title": title,
            "category": category,
            "amount": amount,
            "date": expense_date,
        }
        self._expenses.append(expense)
        self._next_id += 1
        self._save()
        return expense

    def get_all(self) -> list[dict]:
        return list(self._expenses)

    def get_by_id(self, expense_id: int) -> dict | None:
        for expense in self._expenses:
            if expense["id"] == expense_id:
                return expense
        return None

    def update(self, expense_id: int, updates: dict) -> dict | None:
        expense = self.get_by_id(expense_id)
        if expense is None:
            return None

        for key, value in updates.items():
            if value is not None:
                expense[key] = value

        self._save()
        return expense

    def delete(self, expense_id: int) -> bool:
        for index, expense in enumerate(self._expenses):
            if expense["id"] == expense_id:
                self._expenses.pop(index)
                self._save()
                return True
        return False

    def filter_by_category(self, category: str) -> list[dict]:
        return [
            {"title": expense["title"], "amount": expense["amount"]}
            for expense in self._expenses
            if expense["category"] == category
        ]

    def total_spending(self) -> float:
        return sum(expense["amount"] for expense in self._expenses)

    def spending_by_category(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for expense in self._expenses:
            category = expense["category"]
            totals[category] = totals.get(category, 0) + expense["amount"]
        return totals


store = ExpenseStore()
