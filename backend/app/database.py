from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# Akademos targets PostgreSQL 16 through Psycopg 3. There is deliberately no
# SQLite fallback: a missing or malformed DATABASE_URL is a configuration error.
DATABASE_URL = settings.database_url


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a PostgreSQL SQLAlchemy engine.

    The explicit URL parameter exists for tests and tooling. It must still point
    at PostgreSQL; silently switching to another backend is not supported.
    """
    url = database_url or DATABASE_URL
    if not url.startswith("postgresql+psycopg://"):
        raise ValueError(
            "Akademos requires PostgreSQL via postgresql+psycopg://; "
            "SQLite and other database backends are not supported."
        )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=5,
        max_overflow=10,
    )


engine = create_db_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields one session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create the registered tables through the existing SQLAlchemy metadata.

    Day 2 uses the project's existing ``create_all`` mechanism rather than
    introducing a new migration workflow. The pre-existing Alembic directory is
    left untouched; see the Day 2 ADR for the rationale and limitations.
    """
    import app.models  # noqa: F401  (registers every model on Base.metadata)
    from app.migrations import apply_startup_migrations

    Base.metadata.create_all(bind=engine)
    # Additive, idempotent schema updates for tables that already exist
    # (e.g. the Day 4 redesign). create_all alone never alters a table.
    apply_startup_migrations(engine)
