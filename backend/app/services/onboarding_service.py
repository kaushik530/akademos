from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.learner_preferences import LearnerPreferences
from app.models.user import User
from app.schemas.onboarding import OnboardingPreferencesInput


def get_preferences(db: Session, user: User) -> LearnerPreferences | None:
    """Return the authenticated learner's preferences, or None if unsaved."""
    return (
        db.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user.id)
        .one_or_none()
    )


def upsert_preferences(
    db: Session,
    user: User,
    payload: OnboardingPreferencesInput,
) -> LearnerPreferences:
    """Create or update the single preferences row for ``user``.

    The unique ``user_id`` constraint is the final authority. If two requests
    race to create the first row, the loser rolls back and updates the winner
    instead of creating a duplicate.

    The subject is server controlled (``dsa`` is the only supported domain)
    and is never accepted from the request. Deprecated goal/proficiency
    columns are deliberately left untouched.
    """
    values = {"subject": "dsa", **payload.model_dump()}
    preferences = get_preferences(db, user)

    if preferences is None:
        preferences = LearnerPreferences(user_id=user.id, **values)
        db.add(preferences)
    else:
        _apply(preferences, values)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        preferences = get_preferences(db, user)
        if preferences is None:
            raise
        _apply(preferences, values)
        db.commit()

    db.refresh(preferences)
    return preferences


def _apply(preferences: LearnerPreferences, values: dict) -> None:
    for field, value in values.items():
        setattr(preferences, field, value)
