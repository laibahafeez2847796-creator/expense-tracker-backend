from starlette.testclient import TestClient

EXPENSE_PAYLOAD = {
    "title": "Burger",
    "category": "Food",
    "amount": 800,
    "date": "2026-06-24",
}

USER_A = {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "password": "secret123",
}

USER_B = {
    "name": "John Smith",
    "email": "john@example.com",
    "password": "secret456",
}


def _signup_and_login(client: TestClient, user: dict) -> str:
    client.post("/signup", json=user)
    response = client.post(
        "/login",
        json={"email": user["email"], "password": user["password"]},
    )
    return response.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_expense_endpoints_require_token(client: TestClient) -> None:
    response = client.get("/expenses")
    assert response.status_code == 401
    assert response.json() == {"detail": "Authorization token required"}


def test_user_sees_only_own_expenses(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)

    create_a = client.post(
        "/expenses",
        json=EXPENSE_PAYLOAD,
        headers=_auth_headers(token_a),
    )
    assert create_a.status_code == 200

    create_b = client.post(
        "/expenses",
        json={**EXPENSE_PAYLOAD, "title": "Taxi", "category": "Transport", "amount": 500},
        headers=_auth_headers(token_b),
    )
    assert create_b.status_code == 200

    expenses_a = client.get("/expenses", headers=_auth_headers(token_a)).json()
    expenses_b = client.get("/expenses", headers=_auth_headers(token_b)).json()

    assert len(expenses_a) == 1
    assert len(expenses_b) == 1
    assert expenses_a[0]["title"] == "Burger"
    assert expenses_b[0]["title"] == "Taxi"


def test_user_cannot_access_other_users_expense(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))

    expense_id = client.get("/expenses", headers=_auth_headers(token_a)).json()[0]["id"]

    response = client.get(f"/expenses/{expense_id}", headers=_auth_headers(token_b))
    assert response.status_code == 404
    assert response.json() == {"detail": "Expense not found"}


def test_user_cannot_update_other_users_expense(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))
    expense_id = client.get("/expenses", headers=_auth_headers(token_a)).json()[0]["id"]

    response = client.put(
        f"/expenses/{expense_id}",
        json={"title": "Hacked"},
        headers=_auth_headers(token_b),
    )
    assert response.status_code == 404

    expense = client.get(f"/expenses/{expense_id}", headers=_auth_headers(token_a)).json()
    assert expense["title"] == "Burger"


def test_user_cannot_delete_other_users_expense(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))
    expense_id = client.get("/expenses", headers=_auth_headers(token_a)).json()[0]["id"]

    response = client.delete(f"/expenses/{expense_id}", headers=_auth_headers(token_b))
    assert response.status_code == 404

    expenses = client.get("/expenses", headers=_auth_headers(token_a)).json()
    assert len(expenses) == 1


def test_totals_are_scoped_to_user(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))
    client.post(
        "/expenses",
        json={**EXPENSE_PAYLOAD, "amount": 200},
        headers=_auth_headers(token_b),
    )

    total_a = client.get("/total-spending", headers=_auth_headers(token_a)).json()
    total_b = client.get("/total-spending", headers=_auth_headers(token_b)).json()

    assert total_a["totalSpent"] == 800
    assert total_b["totalSpent"] == 200


def _login_admin(client: TestClient) -> str:
    response = client.post(
        "/login",
        json={"email": "fro@gmail.com", "password": "fro@123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_sees_all_expenses(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)
    admin_token = _login_admin(client)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))
    client.post(
        "/expenses",
        json={**EXPENSE_PAYLOAD, "title": "Taxi", "amount": 500},
        headers=_auth_headers(token_b),
    )

    admin_expenses = client.get("/expenses", headers=_auth_headers(admin_token)).json()

    assert len(admin_expenses) == 2
    assert {expense["title"] for expense in admin_expenses} == {"Burger", "Taxi"}
    assert all(expense["user_id"] is not None for expense in admin_expenses)


def test_admin_total_spending_includes_all_users(client: TestClient) -> None:
    token_a = _signup_and_login(client, USER_A)
    token_b = _signup_and_login(client, USER_B)
    admin_token = _login_admin(client)

    client.post("/expenses", json=EXPENSE_PAYLOAD, headers=_auth_headers(token_a))
    client.post(
        "/expenses",
        json={**EXPENSE_PAYLOAD, "amount": 200},
        headers=_auth_headers(token_b),
    )

    total = client.get("/total-spending", headers=_auth_headers(admin_token)).json()
    assert total["totalSpent"] == 1000

