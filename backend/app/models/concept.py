from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


# Association table for concept prerequisites (many-to-many self-referential,
# legacy learner-scoped model). Canonical Day 9 curriculum edges are stored in
# ``curriculum_prerequisites`` with their edge type and rationale.
concept_prerequisites = Table(
    "concept_prerequisites",
    Base.metadata,
    Column("concept_id", UUID(as_uuid=True), ForeignKey("concepts.id"), primary_key=True),
    Column("prerequisite_id", UUID(as_uuid=True), ForeignKey("concepts.id"), primary_key=True),
)


class Concept(Base):
    __tablename__ = "concepts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=True, index=True)
    concept_key = Column(String(100), unique=True, nullable=False, index=True)  # e.g., "sql", "fd", "normalization"
    name = Column(String(255), nullable=False)
    mastery = Column(Float, default=0.0)
    status = Column(String(50), default="locked")  # mastered, learning, weak, locked
    difficulty = Column(Float, default=0.5)
    x = Column(Integer, default=0)
    y = Column(Integer, default=0)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # --- Day 9 canonical curriculum fields (all additive / nullable) --------
    # Canonical catalog rows (student_id NULL) are seeded idempotently from
    # app.curriculum.dsa_curriculum. Existing legacy learner-scoped rows keep
    # their own mastery/status values untouched; learner mastery for canonical
    # KCs is read from bkt_state (keyed by kc_id == concept_key).
    is_canonical = Column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    module_key = Column(String(80), nullable=True, index=True)
    topic_key = Column(String(80), nullable=True, index=True)
    subtopic_key = Column(String(80), nullable=True, index=True)
    domain = Column(String(80), nullable=True)
    objectives = Column(JSONB, nullable=True)
    estimated_minutes = Column(Integer, nullable=True)
    fundamentals_depth = Column(Integer, nullable=True)
    interview_ready_depth = Column(Integer, nullable=True)
    scopes = Column(JSONB, nullable=True)
    order_index = Column(Integer, nullable=True)

    # Self-referential many-to-many for legacy prerequisites
    prerequisites = relationship(
        "Concept",
        secondary=concept_prerequisites,
        primaryjoin=id == concept_prerequisites.c.concept_id,
        secondaryjoin=id == concept_prerequisites.c.prerequisite_id,
        backref="dependents",
    )

    __table_args__ = (
        Index("ix_concepts_canonical_order", "is_canonical", "order_index"),
    )
