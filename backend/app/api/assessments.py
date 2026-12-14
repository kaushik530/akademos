from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.assessment import (
    AssessmentQuestionResponse,
    SubmitAssessmentRequest,
    SubmitAssessmentResponse,
)
from app.services.assessment_service import (
    AssessmentError,
    get_next_question,
    submit_answer,
)

router = APIRouter(prefix="/assessments", tags=["Assessments"])


@router.get("", response_model=AssessmentQuestionResponse)
def next_assessment_question(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentQuestionResponse:
    """Return the authenticated learner's next unseen question.

    Contract: HTTP 200 with ``{"done": true, "question": null}`` when all
    validated questions have already been answered.
    """
    return get_next_question(db, current_user)


@router.post("/submit", response_model=SubmitAssessmentResponse)
def submit_assessment_answer(
    payload: SubmitAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubmitAssessmentResponse:
    """Grade on the server, persist evidence, and apply the primary-KC BKT update."""
    try:
        return submit_answer(db, current_user, payload)
    except AssessmentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
