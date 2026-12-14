from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Response(Base):
    """One accepted learner answer for one validated question-bank item."""

    __tablename__ = "responses"
    __table_args__ = (
        UniqueConstraint("user_id", "request_id", name="responses_user_request_key"),
        UniqueConstraint("user_id", "question_id", name="responses_user_question_key"),
        Index("ix_responses_user_id", "user_id"),
        Index("ix_responses_question_id", "question_id"),
    )

    id = Column(BigInteger, primary_key=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id = Column(String(64), nullable=False)
    primary_kc = Column(String(16), nullable=False)
    tagged_kcs = Column(JSON, nullable=False, default=list)
    answer = Column(Text, nullable=False)
    correct = Column(Boolean, nullable=False)
    request_id = Column(UUID(as_uuid=True), nullable=False)
    submitted_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship("User", backref="responses")
