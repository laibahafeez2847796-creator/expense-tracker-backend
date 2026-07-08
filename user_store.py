import json
from pathlib import Path
from threading import Lock

from auth import hash_password, verify_password

USERS_FILE = Path(__file__).parent / "users.json"


class UserStore:
    def __init__(self, data_file: Path = USERS_FILE) -> None:
        self._data_file = data_file
        self._users: list[dict] = []
        self._next_id = 1
        self._lock = Lock()
        self._load()

    def _load(self) -> None:
        if not self._data_file.exists():
            return

        with self._data_file.open(encoding="utf-8") as file:
            data = json.load(file)

        self._next_id = data.get("next_id", 1)
        self._users = list(data.get("users", []))

        if self._users:
            self._next_id = max(self._next_id, max(user["id"] for user in self._users) + 1)

    def _save(self) -> None:
        data = {
            "next_id": self._next_id,
            "users": self._users,
        }
        with self._data_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

    def get_by_email(self, email: str) -> dict | None:
        normalized = email.strip().lower()
        for user in self._users:
            if user["email"] == normalized:
                return user
        return None

    def get_by_id(self, user_id: int) -> dict | None:
        for user in self._users:
            if user["id"] == user_id:
                return user
        return None

    def create(self, name: str, email: str, password: str) -> dict:
        with self._lock:
            normalized_email = email.strip().lower()
            if self.get_by_email(normalized_email) is not None:
                raise ValueError("Email already registered")

            user = {
                "id": self._next_id,
                "name": name.strip(),
                "email": normalized_email,
                "password_hash": hash_password(password),
            }
            self._users.append(user)
            self._next_id += 1
            self._save()
            return user

    def authenticate(self, email: str, password: str) -> dict | None:
        user = self.get_by_email(email)
        if user is None:
            return None
        if not verify_password(password, user["password_hash"]):
            return None
        return user


user_store = UserStore()
