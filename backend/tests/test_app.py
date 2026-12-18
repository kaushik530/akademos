from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient
from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import create_db_engine  # noqa: E402
from app.main import app  # noqa: E402


def test_fastapi_app_imports_and_health_responds():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "akademos-api"}


def test_application_database_is_postgresql(engine):
    assert engine.dialect.name == "postgresql"
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_engine_factory_refuses_sqlite():
    try:
        create_db_engine("sqlite:///./should-not-be-used.db")
    except ValueError as exc:
        assert "PostgreSQL" in str(exc)
    else:  # pragma: no cover - defensive
        raise AssertionError("create_db_engine must reject SQLite")
