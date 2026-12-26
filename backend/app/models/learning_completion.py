from __future__ import annotations

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class LearningCompletion(Base):
    """An explicit lesson or activity completion event, separate from answers/BKT."""

    __tablename__ = "learning_completions"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "kc_id", "activity_id",
            name="learning_completions_user_kc_activity_key",
        ),
        Index("ix_learning_completions_user_id", "user_id"),
    )

    id = Column(BigInteger, primary_key=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    kc_id = Column(String(16), nullable=False)
    activity_id = Column(String(64), nullable=False)
    activity_kind = Column(String(16), nullable=False)  # lesson, guided, reassess
    completed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", backref="learning_completions")
