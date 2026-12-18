from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

# Environment variables win over local .env values so tests can point at the
# isolated test database before the application modules are imported.
load_dotenv(ENV_FILE, override=False)

POSTGRES_PREFIX = "postgresql+psycopg://"
JWT_ALGORITHM = "HS256"


class ConfigurationError(RuntimeError):
    """Raised when required application configuration is missing or invalid."""


def _required(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if not value:
        raise ConfigurationError(f"{name} must be set in the environment or backend/.env.")
    return value


def _positive_int(name: str, default: int | None = None) -> int:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        if default is None:
            raise ConfigurationError(f"{name} must be set.")
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer, got {raw!r}.") from exc
    if value <= 0:
        raise ConfigurationError(f"{name} must be greater than zero, got {value}.")
    return value


def _validate_postgres_url(name: str, value: str) -> str:
    if not value.startswith(POSTGRES_PREFIX):
        raise ConfigurationError(
            f"{name} must use the PostgreSQL Psycopg 3 driver ({POSTGRES_PREFIX}...). "
            "SQLite and other database backends are not supported."
        )
    return value


@dataclass(frozen=True)
class Settings:
    database_url: str
    test_database_url: str | None
    jwt_secret_key: str
    access_token_expire_minutes: int

    def __post_init__(self) -> None:
        _validate_postgres_url("DATABASE_URL", self.database_url)
        if self.test_database_url is not None:
            _validate_postgres_url("TEST_DATABASE_URL", self.test_database_url)
        if len(self.jwt_secret_key) < 32 or self.jwt_secret_key.upper().startswith("CHANGE_ME"):
            raise ConfigurationError(
                "JWT_SECRET_KEY must be a real secret of at least 32 characters; generate one with "
                "`python -c 'import secrets; print(secrets.token_hex(32))'`."
            )
        if not 1 <= self.access_token_expire_minutes <= 24 * 60:
            raise ConfigurationError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440.")


def get_settings() -> Settings:
    test_database_url = (os.getenv("TEST_DATABASE_URL") or "").strip() or None
    if (os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES") or "").strip():
        expire_minutes = _positive_int("ACCESS_TOKEN_EXPIRE_MINUTES")
    else:
        # Legacy local environments from Day 1 used JWT_EXPIRE_MINUTES.
        expire_minutes = _positive_int("JWT_EXPIRE_MINUTES", default=60)
    return Settings(
        database_url=_required("DATABASE_URL"),
        test_database_url=test_database_url,
        jwt_secret_key=_required("JWT_SECRET_KEY"),
        access_token_expire_minutes=expire_minutes,
    )


settings = get_settings()
