import os
from pathlib import Path

from dotenv import load_dotenv

_ENV_PATHS = (
    Path(__file__).parent / "postman" / ".env",
    Path(__file__).parent / ".env",
)

for env_path in _ENV_PATHS:
    if env_path.exists():
        load_dotenv(env_path)


def get_database_url() -> str:
    for key in ("DATABASE_URL", "POSTGRESQL_URL", "POSTGRESqL_URL"):
        url = os.getenv(key)
        if url:
            if url.startswith("postgresql://"):
                return url.replace("postgresql://", "postgresql+psycopg://", 1)
            return url
    raise RuntimeError(
        "Database URL not found. Set DATABASE_URL, POSTGRESQL_URL, or POSTGRESqL_URL in postman/.env"
    )
