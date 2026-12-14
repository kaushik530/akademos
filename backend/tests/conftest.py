from __future__ import annotations

import os
import secrets
import sys
import uuid
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy import text
from sqlalchemy.engine.url import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_env = dotenv_values(BACKEND_DIR / ".env")

TEST_DATABASE_URL = (os.getenv("TEST_DATABASE_URL") or _env.get("TEST_DATABASE_URL") or "").strip()
DATABASE_URL = (os.getenv("DATABASE_URL") or _env.get("DATABASE_URL") or "").strip()

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is required for the Day 2 PostgreSQL test suite. "
        "Add it to backend/.env; tests never fall back to SQLite."
    )
if not TEST_DATABASE_URL.startswith("postgresql+psycopg://"):
    raise RuntimeError("TEST_DATABASE_URL must use postgresql+psycopg://.")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is required to verify the test-database safety guard.")

_test_db = make_url(TEST_DATABASE_URL).database
_dev_db = make_url(DATABASE_URL).database
if not _test_db or _test_db == _dev_db:
    raise RuntimeError(
        "Refusing to run tests: TEST_DATABASE_URL points at the development database. "
        "Use a separate database such as akademos_test."
    )

# Application modules must bind to the test database before they are imported.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["TEST_DATABASE_URL"] = TEST_DATABASE_URL
# Do not reuse the developer's local JWT secret in automated tests.
os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "60")

from fastapi.testclient import TestClient  # noqa: E402

from app.content.questions import load_questions  # noqa: E402
from app.database import Base, SessionLocal, create_db_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.migrations import apply_startup_migrations  # noqa: E402

_APPLICATION_TABLES = (
    "bkt_trace, bkt_state, responses, learner_preferences, users"
)


@pytest.fixture(scope="session")
def engine():
    test_engine = create_db_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(bind=test_engine)
    # Repairs an older test schema the same way production startup does.
    apply_startup_migrations(test_engine)
    try:
        yield test_engine
    finally:
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_database(engine):
    with engine.begin() as connection:
        connection.execute(
            text(f"TRUNCATE TABLE {_APPLICATION_TABLES} RESTART IDENTITY CASCADE")
        )
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def user_factory(client):
    def create(
        *,
        name: str = "Test Learner",
        email: str | None = None,
        password: str = "test-password-123",
    ) -> tuple[dict, dict[str, str]]:
        resolved_email = email or f"learner-{uuid.uuid4().hex}@example.com"
        response = client.post(
            "/api/auth/signup",
            json={"name": name, "email": resolved_email, "password": password},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        return data["user"], {"Authorization": f"Bearer {data['access_token']}"}

    return create


@pytest.fixture
def questions():
    return load_questions()
