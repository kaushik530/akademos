from __future__ import annotations

"""Additive, idempotent startup migrations for existing databases.

``Base.metadata.create_all`` never alters an existing table. Two additive
schema updates are applied here so local/CI databases created by earlier
milestones keep working without destructive changes:

1. Day 4 ``learner_preferences`` redesign (nullable ``target_date`` and
   dropping ``NOT NULL`` from deprecated columns).
2. Day 9 curriculum extension of the ``concepts`` table (nullable curriculum
   metadata columns and indexes). The new curriculum_* tables are created by
   ``create_all`` before this helper runs; a reviewed Alembic revision
   (``20261218_day09_curriculum``) mirrors both changes for deployments.

Nothing here drops columns, rewrites rows, or touches learner mastery,
responses, BKT state or preferences data.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

PREFERENCES_TABLE = "learner_preferences"
CONCEPTS_TABLE = "concepts"

# Columns removed from the active onboarding API in the Day 4 redesign. Their
# existing values are preserved for compatibility; new rows leave them NULL.
DEPRECATED_COLUMNS = ("primary_goal", "additional_goals", "current_proficiency")

# Day 9 additive Concept columns: name -> SQL type / default definition.
CONCEPT_CURRICULUM_COLUMNS: dict[str, str] = {
    "is_canonical": "BOOLEAN NOT NULL DEFAULT FALSE",
    "module_key": "VARCHAR(80)",
    "topic_key": "VARCHAR(80)",
    "subtopic_key": "VARCHAR(80)",
    "domain": "VARCHAR(80)",
    "objectives": "JSONB",
    "estimated_minutes": "INTEGER",
    "fundamentals_depth": "INTEGER",
    "interview_ready_depth": "INTEGER",
    "scopes": "JSONB",
    "order_index": "INTEGER",
}

CONCEPT_CURRICULUM_INDEXES: dict[str, str] = {
    "ix_concepts_module_key": "CREATE INDEX IF NOT EXISTS ix_concepts_module_key ON concepts (module_key)",
    "ix_concepts_topic_key": "CREATE INDEX IF NOT EXISTS ix_concepts_topic_key ON concepts (topic_key)",
    "ix_concepts_subtopic_key": "CREATE INDEX IF NOT EXISTS ix_concepts_subtopic_key ON concepts (subtopic_key)",
    "ix_concepts_canonical_order": "CREATE INDEX IF NOT EXISTS ix_concepts_canonical_order ON concepts (is_canonical, order_index)",
}


def _apply_learner_preferences_migration(engine: Engine) -> None:
    inspector = inspect(engine)
    if PREFERENCES_TABLE not in inspector.get_table_names():
        return

    columns = {column["name"]: column for column in inspector.get_columns(PREFERENCES_TABLE)}

    with engine.begin() as connection:
        if "target_date" not in columns:
            connection.execute(
                text(f"ALTER TABLE {PREFERENCES_TABLE} ADD COLUMN target_date DATE")
            )

        for name in DEPRECATED_COLUMNS:
            column = columns.get(name)
            if column is not None and not column["nullable"]:
                connection.execute(
                    text(
                        f"ALTER TABLE {PREFERENCES_TABLE} ALTER COLUMN {name} DROP NOT NULL"
                    )
                )


def _apply_concepts_curriculum_migration(engine: Engine) -> None:
    inspector = inspect(engine)
    if CONCEPTS_TABLE not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns(CONCEPTS_TABLE)}

    with engine.begin() as connection:
        for name, definition in CONCEPT_CURRICULUM_COLUMNS.items():
            if name not in columns:
                connection.execute(
                    text(f"ALTER TABLE {CONCEPTS_TABLE} ADD COLUMN {name} {definition}")
                )
        for statement in CONCEPT_CURRICULUM_INDEXES.values():
            connection.execute(text(statement))


def apply_startup_migrations(engine: Engine) -> None:
    """Apply additive Day 4 and Day 9 schema updates if still needed."""
    _apply_learner_preferences_migration(engine)
    _apply_concepts_curriculum_migration(engine)
