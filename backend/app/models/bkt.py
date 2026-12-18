from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class BKTState(Base):
    """The current BKT evidence state for one learner and one primary KC."""

    __tablename__ = "bkt_state"
    __table_args__ = (
        UniqueConstraint("user_id", "kc_id", name="bkt_state_user_kc_key"),
        CheckConstraint("p_known >= 0 AND p_known <= 1", name="ck_bkt_state_p_known_range"),
        CheckConstraint("total_answers >= 0", name="ck_bkt_state_total_answers_nonnegative"),
        CheckConstraint("correct_answers >= 0", name="ck_bkt_state_correct_answers_nonnegative"),
        CheckConstraint("wrong_answers >= 0", name="ck_bkt_state_wrong_answers_nonnegative"),
        CheckConstraint(
            "correct_answers + wrong_answers = total_answers",
            name="ck_bkt_state_answer_counts_consistent",
        ),
        Index("ix_bkt_state_user_id", "user_id"),
    )

    id = Column(BigInteger, primary_key=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    kc_id = Column(String(16), nullable=False)
    p_known = Column(Float, nullable=False)
    total_answers = Column(Integer, nullable=False, default=0)
    correct_answers = Column(Integer, nullable=False, default=0)
    wrong_answers = Column(Integer, nullable=False, default=0)
    parameter_version = Column(String(32), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship("User", backref="bkt_states")


class BKTTrace(Base):
    """Immutable evidence for one accepted response's BKT transition."""

    __tablename__ = "bkt_trace"
    __table_args__ = (
        UniqueConstraint("response_id", name="bkt_trace_response_key"),
        CheckConstraint("p_before >= 0 AND p_before <= 1", name="ck_bkt_trace_p_before_range"),
        CheckConstraint("p_after >= 0 AND p_after <= 1", name="ck_bkt_trace_p_after_range"),
        Index("ix_bkt_trace_user_kc", "user_id", "kc_id"),
    )

    id = Column(BigInteger, primary_key=True)
    response_id = Column(
        BigInteger,
        ForeignKey("responses.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    kc_id = Column(String(16), nullable=False)
    p_before = Column(Float, nullable=False)
    p_after = Column(Float, nullable=False)
    label_after = Column(String(32), nullable=False)
    parameter_version = Column(String(32), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    response = relationship(
        "Response",
        backref="bkt_trace",
        uselist=False,
    )
    user = relationship("User", backref="bkt_traces")
