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
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "akademos-api"}


def test_sqlite_engine_uses_isolated_temp_database(tmp_path: Path):
    db_file = tmp_path / "isolated_day1.db"
    test_engine = create_db_engine(f"sqlite:///{db_file}")
    with test_engine.connect() as conn:
        value = conn.execute(text("SELECT 1")).scalar_one()
    assert value == 1
    assert db_file.exists()
