import json
import logging
from datetime import date
from pathlib import Path

from database import get_session, init_db
from models import Expense, User
from user_store import ADMIN_EMAIL, user_store

logger = logging.getLogger("expense_tracker.migrate")

EXPENSES_FILE = Path(__file__).parent / "expenses.json"


def migrate_expenses_from_json() -> int:
    """Import legacy expenses.json into PostgreSQL when the DB is empty."""
    if not EXPENSES_FILE.exists():
        return 0

    init_db()
    user_store.ensure_admin()

    with get_session() as session:
        if session.query(Expense).count() > 0:
            return 0

        with EXPENSES_FILE.open(encoding="utf-8") as file:
            data = json.load(file)

        admin = session.query(User).filter(User.email == ADMIN_EMAIL).first()
        default_user_id = admin.id if admin else 1

        migrated = 0
        for item in data.get("expenses", []):
            user_id = item.get("user_id") or default_user_id
            if session.get(User, user_id) is None:
                user_id = default_user_id

            expense_date = item["date"]
            if isinstance(expense_date, str):
                expense_date = date.fromisoformat(expense_date)

            session.add(
                Expense(
                    user_id=user_id,
                    title=item["title"],
                    category=item["category"],
                    amount=float(item["amount"]),
                    date=expense_date,
                )
            )
            migrated += 1

        if migrated:
            logger.info("Migrated %s expenses from expenses.json to PostgreSQL", migrated)

        return migrated
