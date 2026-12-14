from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import backref, relationship
from sqlalchemy.sql import func

from app.database import Base


class LearnerPreferences(Base):
    """Self-reported onboarding preferences for one authenticated learner.

    These values describe the learner's chosen curriculum scope, study
    availability and optional target date. They are deliberately separate from
    assessment evidence: nothing in this model, its service or its router may
    create or modify ``bkt_state``, ``bkt_trace``, ``responses``, mastery
    labels or assessment grading. They will become inputs for future
    scheduling and recommendation work.

    The ``desired_depth`` column keeps its Day 4 name temporarily. Its user
    facing semantics are now the curriculum scope rather than pure depth:
    ``fundamentals`` selects the eight foundational KCs and
    ``interview_ready`` selects all ten KCs. The ``advanced`` value remains
    stored in the check constraint for a future enablement but is rejected by
    the API while detailed advanced content is unavailable.

    Deprecated columns from the original Day 4 form (``primary_goal``,
    ``additional_goals`` and ``current_proficiency``) are preserved nullable
    for compatibility. The active API neither reads nor writes them; their
    existing values are never deleted by the redesign.
    """

    __tablename__ = "learner_preferences"

    __table_args__ = (
        UniqueConstraint("user_id", name="learner_preferences_user_id_key"),
        CheckConstraint("subject = 'dsa'", name="ck_learner_preferences_subject"),
        CheckConstraint(
            "primary_goal IN ('DP', 'DIJK')",
            name="ck_learner_preferences_primary_goal",
        ),
        CheckConstraint(
            "current_proficiency IN ('beginner', 'intermediate', 'advanced')",
            name="ck_learner_preferences_proficiency",
        ),
        CheckConstraint(
            "desired_depth IN ('fundamentals', 'interview_ready', 'advanced')",
            name="ck_learner_preferences_depth",
        ),
        CheckConstraint(
            "daily_study_minutes >= 10 AND daily_study_minutes <= 480",
            name="ck_learner_preferences_study_minutes",
        ),
        CheckConstraint(
            "jsonb_typeof(additional_goals) = 'array' "
            "AND jsonb_array_length(additional_goals) <= 1",
            name="ck_learner_preferences_additional_goals",
        ),
        CheckConstraint(
            "jsonb_typeof(available_days) = 'array' "
            "AND jsonb_array_length(available_days) >= 1",
            name="ck_learner_preferences_available_days",
        ),
    )

    id = Column(BigInteger, primary_key=True)

    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    subject = Column(String(16), nullable=False, default="dsa")

    # Deprecated in the Day 4 redesign: retained nullable so existing rows are
    # preserved and new rows can omit them. Not exposed by the active API.
    primary_goal = Column(String(8), nullable=True)
    additional_goals = Column(JSONB, nullable=True)
    current_proficiency = Column(String(16), nullable=True)

    desired_depth = Column(String(16), nullable=False)
    daily_study_minutes = Column(Integer, nullable=False)
    available_days = Column(JSONB, nullable=False)
    # Optional aspirational target date (PostgreSQL DATE, not a timestamp).
    # This is the learner's target, never a guaranteed completion date.
    target_date = Column(Date, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        backref=backref("learner_preferences", uselist=False),
    )
