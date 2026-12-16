from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.content.graph import load_graph
from app.database import get_db
from app.models.user import User
from app.schemas.diagnosis import DiagnosisResponse
from app.services.assessment_service import FUNDAMENTALS_EXCLUDED_KCS
from app.services.diagnosis_service import get_diagnosis_response
from app.services.onboarding_service import get_preferences

router = APIRouter(prefix="/diagnosis", tags=["Diagnosis"])


@router.get(
    "/{target_kc}",
    response_model=DiagnosisResponse,
    summary="Diagnose prerequisite gaps for the authenticated learner",
    description=(
        "Compute a read-only prerequisite-aware diagnosis for a target KC using "
        "the authenticated learner's persisted response and BKT evidence. "
        "Legitimate diagnostic outcomes (including insufficient evidence) are "
        "returned with HTTP 200; invalid targets return HTTP 404."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "Target KC is outside the learner's fundamentals curriculum."
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Unknown target KC identifier."
        },
    },
)
def get_diagnosis(
    target_kc: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DiagnosisResponse:
    """Return the authenticated learner's prerequisite diagnosis for ``target_kc``.

    The learner identity comes only from the verified JWT. Additional query
    parameters or headers cannot select another learner's data.
    """
    known_kcs = load_graph().kc_ids
    if target_kc not in known_kcs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown target KC: {target_kc!r}.",
        )

    preferences = get_preferences(db, current_user)
    if (
        preferences is not None
        and preferences.desired_depth == "fundamentals"
        and target_kc in FUNDAMENTALS_EXCLUDED_KCS
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Target KC {target_kc!r} is outside the fundamentals curriculum.",
        )

    return get_diagnosis_response(db, current_user.id, target_kc)
