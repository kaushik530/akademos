from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.onboarding import (
    OnboardingPreferencesInput,
    OnboardingStateResponse,
)
from app.services.onboarding_service import get_preferences, upsert_preferences

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.get("", response_model=OnboardingStateResponse)
def read_onboarding(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OnboardingStateResponse:
    """Return the authenticated learner's saved preferences.

    Contract: HTTP 200 with ``{"completed": false, "preferences": null}`` when
    the learner has not saved onboarding yet.
    """
    preferences = get_preferences(db, current_user)
    return OnboardingStateResponse(
        completed=preferences is not None,
        preferences=preferences,
    )


@router.put("", response_model=OnboardingStateResponse)
def save_onboarding(
    payload: OnboardingPreferencesInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OnboardingStateResponse:
    """Create or update preferences for the JWT-authenticated learner.

    The learner is derived only from the verified bearer token. Request bodies
    containing ``user_id`` (or any unknown field) are rejected with HTTP 422.
    """
    preferences = upsert_preferences(db, current_user, payload)
    return OnboardingStateResponse(completed=True, preferences=preferences)
