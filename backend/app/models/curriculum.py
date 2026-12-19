"""Relational persistence for the canonical Day 9 curriculum hierarchy.

The knowledge components themselves live in the extended ``concepts`` table
(``is_canonical = true``; one row per stable ``concept_key``). These tables
store the module -> topic -> subtopic hierarchy and the typed prerequisite
edges so the machine-readable catalog can be served from PostgreSQL.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class CurriculumModule(Base):
    __tablename__ = "curriculum_modules"
    __table_args__ = (
        UniqueConstraint("key", name="curriculum_modules_key_key"),
    )

    id = Column(BigInteger, primary_key=True)
    key = Column(String(80), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    order_index = Column(Integer, nullable=False)
    domain = Column(String(80), nullable=False, default="dsa")
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    topics = relationship(
        "CurriculumTopic",
        back_populates="module",
        order_by="CurriculumTopic.order_index",
        cascade="all, delete-orphan",
    )


class CurriculumTopic(Base):
    __tablename__ = "curriculum_topics"
    __table_args__ = (
        UniqueConstraint("key", name="curriculum_topics_key_key"),
    )

    id = Column(BigInteger, primary_key=True)
    key = Column(String(80), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    order_index = Column(Integer, nullable=False)
    module_key = Column(
        String(80),
        ForeignKey("curriculum_modules.key", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    module = relationship("CurriculumModule", back_populates="topics")
    subtopics = relationship(
        "CurriculumSubtopic",
        back_populates="topic",
        order_by="CurriculumSubtopic.order_index",
        cascade="all, delete-orphan",
    )


class CurriculumSubtopic(Base):
    __tablename__ = "curriculum_subtopics"
    __table_args__ = (
        UniqueConstraint("key", name="curriculum_subtopics_key_key"),
    )

    id = Column(BigInteger, primary_key=True)
    key = Column(String(80), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    order_index = Column(Integer, nullable=False)
    module_key = Column(String(80), nullable=False, index=True)
    topic_key = Column(
        String(80),
        ForeignKey("curriculum_topics.key", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    topic = relationship("CurriculumTopic", back_populates="subtopics")


class CurriculumPrerequisite(Base):
    __tablename__ = "curriculum_prerequisites"
    __table_args__ = (
        UniqueConstraint(
            "from_concept_key",
            "to_concept_key",
            name="curriculum_prerequisites_pair_key",
        ),
        CheckConstraint(
            "from_concept_key <> to_concept_key",
            name="ck_curriculum_prerequisites_no_self_edge",
        ),
        CheckConstraint(
            "edge_type IN ('hard', 'soft')",
            name="ck_curriculum_prerequisites_edge_type",
        ),
    )

    id = Column(BigInteger, primary_key=True)
    from_concept_key = Column(String(64), nullable=False, index=True)
    to_concept_key = Column(String(64), nullable=False, index=True)
    edge_type = Column(String(8), nullable=False)
    rationale = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
