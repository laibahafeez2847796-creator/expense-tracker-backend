from auth import hash_password, verify_password
from database import get_session
from models import User

ADMIN_EMAIL = "fro@gmail.com"
ADMIN_PASSWORD = "fro@123"
ADMIN_NAME = "Fro Admin"


def _user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "password_hash": user.password_hash,
        "is_admin": user.is_admin,
    }


class UserStore:
    def ensure_admin(self) -> None:
        with get_session() as session:
            for user in session.query(User).filter(User.is_admin.is_(True)).all():
                if user.email != ADMIN_EMAIL:
                    user.is_admin = False

            admin = session.query(User).filter(User.email == ADMIN_EMAIL).first()
            if admin is None:
                session.add(
                    User(
                        name=ADMIN_NAME,
                        email=ADMIN_EMAIL,
                        password_hash=hash_password(ADMIN_PASSWORD),
                        is_admin=True,
                    )
                )
                return

            if not admin.is_admin:
                admin.is_admin = True

    def get_by_email(self, email: str) -> dict | None:
        normalized = email.strip().lower()
        with get_session() as session:
            user = session.query(User).filter(User.email == normalized).first()
            return _user_to_dict(user) if user else None

    def get_by_id(self, user_id: int) -> dict | None:
        with get_session() as session:
            user = session.get(User, user_id)
            return _user_to_dict(user) if user else None

    def is_admin(self, user_id: int) -> bool:
        user = self.get_by_id(user_id)
        return user is not None and bool(user.get("is_admin"))

    def create(self, name: str, email: str, password: str) -> dict:
        normalized_email = email.strip().lower()
        if normalized_email == ADMIN_EMAIL:
            raise ValueError("This email is reserved")

        with get_session() as session:
            existing = session.query(User).filter(User.email == normalized_email).first()
            if existing is not None:
                raise ValueError("Email already registered")

            user = User(
                name=name.strip(),
                email=normalized_email,
                password_hash=hash_password(password),
                is_admin=False,
            )
            session.add(user)
            session.flush()
            return _user_to_dict(user)

    def authenticate(self, email: str, password: str) -> dict | None:
        with get_session() as session:
            user = session.query(User).filter(User.email == email.strip().lower()).first()
            if user is None:
                return None
            if not verify_password(password, user.password_hash):
                return None
            return _user_to_dict(user)


user_store = UserStore()
