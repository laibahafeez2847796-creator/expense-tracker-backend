import os

import pytest
from starlette.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from database import configure_engine, init_db, reset_db
from main import app
from middleware import ExpenseRateLimiter
from user_store import user_store

configure_engine("sqlite:///:memory:")


@pytest.fixture
def client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    reset_db()
    user_store.ensure_admin()
    monkeypatch.setattr(
        "middleware.expense_rate_limiter",
        ExpenseRateLimiter(data_file=tmp_path / "rate_limits.json"),
    )
    with TestClient(app) as test_client:
        yield test_client
