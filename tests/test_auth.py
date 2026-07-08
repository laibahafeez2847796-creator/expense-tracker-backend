import json
from datetime import timedelta
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from auth import create_access_token
from main import app
from user_store import USERS_FILE, UserStore

SIGNUP_PAYLOAD = {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "password": "secret123",
}


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    users_file = tmp_path / "users.json"
    test_store = UserStore(data_file=users_file)
    monkeypatch.setattr("main.user_store", test_store)
    return TestClient(app)


def test_signup_with_valid_data(client: TestClient) -> None:
    response = client.post("/signup", json=SIGNUP_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {
        "message": "User registered successfully",
        "user": {
            "id": 1,
            "name": "Jane Doe",
            "email": "jane@example.com",
        },
    }


def test_signup_with_existing_email(client: TestClient) -> None:
    client.post("/signup", json=SIGNUP_PAYLOAD)
    response = client.post("/signup", json=SIGNUP_PAYLOAD)

    assert response.status_code == 400
    assert response.json() == {"detail": "Email already registered"}


def test_login_with_correct_credentials(client: TestClient) -> None:
    client.post("/signup", json=SIGNUP_PAYLOAD)
    response = client.post(
        "/login",
        json={"email": "jane@example.com", "password": "secret123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "Login successful"
    assert body["token_type"] == "bearer"
    assert body["user"] == {
        "id": 1,
        "name": "Jane Doe",
        "email": "jane@example.com",
    }
    assert isinstance(body["access_token"], str)
    assert body["access_token"]


def test_login_with_incorrect_password(client: TestClient) -> None:
    client.post("/signup", json=SIGNUP_PAYLOAD)
    response = client.post(
        "/login",
        json={"email": "jane@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid password"}


def test_login_with_nonexistent_email(client: TestClient) -> None:
    response = client.post(
        "/login",
        json={"email": "missing@example.com", "password": "secret123"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_profile_without_token(client: TestClient) -> None:
    response = client.get("/profile")

    assert response.status_code == 401
    assert response.json() == {"detail": "Authorization token required"}


def test_profile_with_invalid_token(client: TestClient) -> None:
    response = client.get(
        "/profile",
        headers={"Authorization": "Bearer not-a-real-token"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid token"}


def test_profile_with_expired_token(client: TestClient) -> None:
    expired_token = create_access_token(
        user_id=1,
        email="jane@example.com",
        expires_delta=timedelta(seconds=-1),
    )
    response = client.get(
        "/profile",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Token has expired"}


def test_profile_with_valid_token(client: TestClient) -> None:
    client.post("/signup", json=SIGNUP_PAYLOAD)
    login_response = client.post(
        "/login",
        json={"email": "jane@example.com", "password": "secret123"},
    )
    token = login_response.json()["access_token"]

    response = client.get(
        "/profile",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Profile retrieved successfully",
        "user": {
            "id": 1,
            "name": "Jane Doe",
            "email": "jane@example.com",
        },
    }
