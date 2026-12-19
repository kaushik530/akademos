"""Day 9 curriculum hierarchy, prerequisite edges and Concept metadata

Revision ID: 20261218_day09_curriculum
Revises: 20261003_scope_concepts_to_learners
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261218_day09_curriculum"
down_revision = "20261003_scope_concepts_to_learners"
branch_labels = None
depends_on = None

_CONCEPT_COLUMNS = (
    ("is_canonical", sa.Boolean(), False, sa.text("false")),
    ("module_key", sa.String(length=80), True, None),
    ("topic_key", sa.String(length=80), True, None),
    ("subtopic_key", sa.String(length=80), True, None),
    ("domain", sa.String(length=80), True, None),
    ("objectives", postgresql.JSONB(astext_type=sa.Text()), True, None),
    ("estimated_minutes", sa.Integer(), True, None),
    ("fundamentals_depth", sa.Integer(), True, None),
    ("interview_ready_depth", sa.Integer(), True, None),
    ("scopes", postgresql.JSONB(astext_type=sa.Text()), True, None),
    ("order_index", sa.Integer(), True, None),
)


def upgrade() -> None:
    op.create_table(
        "curriculum_modules",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("domain", sa.String(length=80), nullable=False, server_default="dsa"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("key", name="curriculum_modules_key_key"),
    )
    op.create_index("ix_curriculum_modules_key", "curriculum_modules", ["key"])

    op.create_table(
        "curriculum_topics",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("module_key", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["module_key"], ["curriculum_modules.key"], ondelete="CASCADE"),
        sa.UniqueConstraint("key", name="curriculum_topics_key_key"),
    )
    op.create_index("ix_curriculum_topics_key", "curriculum_topics", ["key"])
    op.create_index("ix_curriculum_topics_module_key", "curriculum_topics", ["module_key"])

    op.create_table(
        "curriculum_subtopics",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("module_key", sa.String(length=80), nullable=False),
        sa.Column("topic_key", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["topic_key"], ["curriculum_topics.key"], ondelete="CASCADE"),
        sa.UniqueConstraint("key", name="curriculum_subtopics_key_key"),
    )
    op.create_index("ix_curriculum_subtopics_key", "curriculum_subtopics", ["key"])
    op.create_index("ix_curriculum_subtopics_module_key", "curriculum_subtopics", ["module_key"])
    op.create_index("ix_curriculum_subtopics_topic_key", "curriculum_subtopics", ["topic_key"])

    op.create_table(
        "curriculum_prerequisites",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("from_concept_key", sa.String(length=64), nullable=False),
        sa.Column("to_concept_key", sa.String(length=64), nullable=False),
        sa.Column("edge_type", sa.String(length=8), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint(
            "from_concept_key", "to_concept_key", name="curriculum_prerequisites_pair_key"
        ),
        sa.CheckConstraint(
            "from_concept_key <> to_concept_key",
            name="ck_curriculum_prerequisites_no_self_edge",
        ),
        sa.CheckConstraint(
            "edge_type IN ('hard', 'soft')",
            name="ck_curriculum_prerequisites_edge_type",
        ),
    )
    op.create_index(
        "ix_curriculum_prerequisites_from_concept_key",
        "curriculum_prerequisites",
        ["from_concept_key"],
    )
    op.create_index(
        "ix_curriculum_prerequisites_to_concept_key",
        "curriculum_prerequisites",
        ["to_concept_key"],
    )

    for name, type_, nullable, server_default in _CONCEPT_COLUMNS:
        column = sa.Column(name, type_, nullable=nullable, server_default=server_default)
        op.add_column("concepts", column)

    op.create_index("ix_concepts_module_key", "concepts", ["module_key"])
    op.create_index("ix_concepts_topic_key", "concepts", ["topic_key"])
    op.create_index("ix_concepts_subtopic_key", "concepts", ["subtopic_key"])
    op.create_index(
        "ix_concepts_canonical_order", "concepts", ["is_canonical", "order_index"]
    )


def downgrade() -> None:
    op.drop_index("ix_concepts_canonical_order", table_name="concepts")
    op.drop_index("ix_concepts_subtopic_key", table_name="concepts")
    op.drop_index("ix_concepts_topic_key", table_name="concepts")
    op.drop_index("ix_concepts_module_key", table_name="concepts")
    for name, _type, _nullable, _server_default in reversed(_CONCEPT_COLUMNS):
        op.drop_column("concepts", name)

    op.drop_index(
        "ix_curriculum_prerequisites_to_concept_key", table_name="curriculum_prerequisites"
    )
    op.drop_index(
        "ix_curriculum_prerequisites_from_concept_key", table_name="curriculum_prerequisites"
    )
    op.drop_table("curriculum_prerequisites")

    op.drop_index("ix_curriculum_subtopics_topic_key", table_name="curriculum_subtopics")
    op.drop_index("ix_curriculum_subtopics_module_key", table_name="curriculum_subtopics")
    op.drop_index("ix_curriculum_subtopics_key", table_name="curriculum_subtopics")
    op.drop_table("curriculum_subtopics")

    op.drop_index("ix_curriculum_topics_module_key", table_name="curriculum_topics")
    op.drop_index("ix_curriculum_topics_key", table_name="curriculum_topics")
    op.drop_table("curriculum_topics")

    op.drop_index("ix_curriculum_modules_key", table_name="curriculum_modules")
    op.drop_table("curriculum_modules")
