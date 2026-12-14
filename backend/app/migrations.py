from __future__ import annotations

"""Day 4 redesign startup migration for ``learner_preferences``.

``Base.metadata.create_all`` never alters an existing table, so a small
idempotent helper performs the two additive schema changes this redesign
needs:

1. Add the nullable ``target_date`` DATE column.
2. Drop ``NOT NULL`` from the deprecated ``primary_goal``,
   ``additional_goals`` and ``current_proficiency`` columns so new rows can
   omit them while existing rows keep their preserved values.

The helper is a no-op when the table does not exist yet or when the schema
already matches. It never drops columns, never rewrites rows, and never
touches any other table. A reviewed Alembic migration remains the right tool
for a multi-environment deployment milestone; it is not justified for this
single additive change in the existing ``create_all`` architecture.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

TABLE = "learner_preferences"

# Columns removed from the active onboarding API in the Day 4 redesign. Their
# existing values are preserved for compatibility; new rows leave them NULL.
DEPRECATED_COLUMNS = ("primary_goal", "additional_goals", "current_proficiency")


def apply_startup_migrations(engine: Engine) -> None:
    """Apply the Day 4 redesign schema changes if they are still needed."""
    inspector = inspect(engine)
    if TABLE not in inspector.get_table_names():
        return

    columns = {column["name"]: column for column in inspector.get_columns(TABLE)}

    with engine.begin() as connection:
        if "target_date" not in columns:
            connection.execute(
                text(f"ALTER TABLE {TABLE} ADD COLUMN target_date DATE")
            )

        for name in DEPRECATED_COLUMNS:
            column = columns.get(name)
            if column is not None and not column["nullable"]:
                connection.execute(
                    text(
                        f"ALTER TABLE {TABLE} ALTER COLUMN {name} DROP NOT NULL"
                    )
                )
