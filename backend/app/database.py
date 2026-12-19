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
    """Create registered tables, apply additive migrations, and seed curriculum.

    This local/startup path keeps existing databases working with ``create_all``
    plus idempotent additive updates. The reviewed Day 9 Alembic revision
    (``20261218_day09_curriculum``) mirrors the curriculum schema changes for
    deployments; see ``docs/curriculum/DATABASE_AND_MIGRATIONS.md``.
    """
    import app.models  # noqa: F401  (registers every model on Base.metadata)
    from app.migrations import apply_startup_migrations

    Base.metadata.create_all(bind=engine)
    # Additive, idempotent schema updates for tables that already exist
    # (e.g. the Day 4 redesign and Day 9 curriculum metadata). create_all
    # alone never alters a table.
    apply_startup_migrations(engine)
    # Day 9: idempotently seed the canonical curriculum catalog. This only
    # upserts curriculum tables/canonical concepts and never touches learner
    # users, preferences, responses or BKT state.
    from app.curriculum.curriculum_seed import ensure_curriculum_seeded

    db = SessionLocal()
    try:
        ensure_curriculum_seeded(db)
    finally:
        db.close()
