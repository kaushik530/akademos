from __future__ import annotations

from collections import Counter
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database import get_db
from app.content.graph import load_graph
from app.content.lessons import GuidedActivitySection, load_lessons
from app.content.questions import load_questions
from app.models.user import User
from app.models.learning_completion import LearningCompletion
from app.models.response import Response
from app.models.bkt import BKTState
from app.schemas.lessons import (
    GenerateLessonRequest,
    LessonActivityQuestionResponse,
    LessonAvailabilityResponse,
    LessonCompletionRequest,
    LessonCompletionResponse,
    LessonProgressResponse,
    LessonPublicResponse,
)
from app.services.assessment_service import FUNDAMENTALS_EXCLUDED_KCS
from app.services.generated_lesson_service import (
    LessonGenerationFailed, LessonGenerationUnavailable, generate_lesson, load_generated_lesson,
)
from app.services.onboarding_service import get_preferences
from app.algorithms.labels import classify_kc_label, display_label

router = APIRouter(prefix="/lessons", tags=["Lessons"])


def _adaptive_context_for_learner(kc_id: str, current_user: User, db: Session) -> dict:
    """Build minimal adaptive context without exposing raw answers or probabilities."""
    graph = load_graph()
    prerequisite_ids = [edge.from_kc for edge in graph.edges if edge.to_kc == kc_id]
    related_ids = [kc_id, *prerequisite_ids]
    preferences = get_preferences(db, current_user)

    learner_preferences = {
        "curriculum_scope": preferences.desired_depth if preferences else "not_set",
        "daily_study_minutes": preferences.daily_study_minutes if preferences else None,
        "available_days": list(preferences.available_days) if preferences else [],
        "target_horizon_days": max((preferences.target_date - date.today()).days, 0)
        if preferences and preferences.target_date else None,
    }

    states = db.query(BKTState).filter(
        BKTState.user_id == current_user.id,
        BKTState.kc_id.in_(related_ids),
    ).all()
    evidence_by_kc = {
        state.kc_id: {
            "kc_id": state.kc_id,
            "evidence_label": display_label(classify_kc_label(state.p_known, state.total_answers)),
            "answer_count": state.total_answers,
            "correct_count": state.correct_answers,
            "incorrect_count": state.wrong_answers,
        }
        for state in states
    }
    learning_evidence = [
        evidence_by_kc.get(related_id, {
            "kc_id": related_id,
            "evidence_label": "No evidence yet",
            "answer_count": 0,
            "correct_count": 0,
            "incorrect_count": 0,
        })
        for related_id in related_ids
    ]

    wrong_responses = db.query(Response).filter(
        Response.user_id == current_user.id,
        Response.primary_kc.in_(related_ids),
        Response.correct.is_(False),
    ).order_by(Response.submitted_at.desc()).limit(20).all()
    question_by_id = {question.id: question for question in load_questions(graph=graph)}
    misconception_counts: Counter[tuple[str, str]] = Counter()
    for response in wrong_responses:
        question = question_by_id.get(response.question_id)
        if question is None or question.format != "mcq":
            continue
        selected = next((option for option in question.options or [] if option.id == response.answer), None)
        if selected and selected.misconception:
            misconception_counts[(response.primary_kc, selected.misconception)] += 1

    misconception_signals = [
        {"kc_id": related_id, "signal": tag, "observed_count": count}
        for (related_id, tag), count in sorted(
            misconception_counts.items(), key=lambda item: (-item[1], item[0][0], item[0][1])
        )[:8]
    ]
    return {
        "learner_preferences": learner_preferences,
        "learning_evidence": learning_evidence,
        "tentative_misconception_signals": misconception_signals,
        "adaptation_rules": [
            "Adapt scaffolding, recap depth, example complexity and pacing to the evidence.",
            "Do not claim mastery or diagnose a prerequisite gap.",
            "Treat misconception signals as tentative; do not mention them as confirmed learner traits.",
            "If evidence is missing or unclear, teach from a beginner-friendly baseline.",
        ],
    }


def _lesson_for_learner(kc_id: str, current_user: User, db: Session):
    graph = load_graph()
    if kc_id not in graph.kc_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown knowledge component: {kc_id}.")
    preferences = get_preferences(db, current_user)
    if preferences is not None and preferences.desired_depth == "fundamentals" and kc_id in FUNDAMENTALS_EXCLUDED_KCS:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Knowledge component {kc_id!r} is outside the fundamentals curriculum.")
    lesson = next((item for item in load_lessons(graph=graph) if item.kc_id == kc_id and item.publication_status == "published"), None)
    if lesson is None:
        lesson = load_generated_lesson(kc_id, current_user.id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Learning activities are unavailable until this lesson is published.")
    return lesson


@router.post("/{kc_id}/generate", response_model=LessonAvailabilityResponse)
def generate_lesson_for_learner(
    kc_id: str,
    payload: GenerateLessonRequest = GenerateLessonRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonAvailabilityResponse:
    graph = load_graph()
    if kc_id not in graph.kc_ids:
        raise HTTPException(status_code=404, detail=f"Unknown knowledge component: {kc_id}.")
    preferences = get_preferences(db, current_user)
    if preferences is not None and preferences.desired_depth == "fundamentals" and kc_id in FUNDAMENTALS_EXCLUDED_KCS:
        raise HTTPException(status_code=403, detail=f"Knowledge component {kc_id!r} is outside the learner's selected curriculum.")
    published = next((item for item in load_lessons(graph=graph) if item.kc_id == kc_id and item.publication_status == "published"), None)
    if published is not None:
        public = LessonPublicResponse.model_validate(published.model_dump(exclude={"publication_status"}))
        return LessonAvailabilityResponse(kc_id=kc_id, status="published", lesson=public, message=None)
    try:
        learner_context = _adaptive_context_for_learner(kc_id, current_user, db)
        lesson = generate_lesson(
            kc_id, current_user.id, learner_context, force_regenerate=payload.force_regenerate
        )
    except LessonGenerationUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LessonGenerationFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    public = LessonPublicResponse.model_validate(lesson.model_dump(exclude={"publication_status"}))
    return LessonAvailabilityResponse(kc_id=kc_id, status="generated", lesson=public, message=None)


@router.get("/{kc_id}/progress", response_model=LessonProgressResponse)
def get_lesson_progress(
    kc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonProgressResponse:
    lesson = _lesson_for_learner(kc_id, current_user, db)
    activities = [section for section in lesson.sections if isinstance(section, GuidedActivitySection)]
    activity_question_ids = {question_id for activity in activities for question_id in activity.question_ids}
    completions = db.query(LearningCompletion).filter(
        LearningCompletion.user_id == current_user.id,
        LearningCompletion.kc_id == kc_id,
    ).all()
    answered = db.query(Response.question_id).filter(
        Response.user_id == current_user.id,
        Response.question_id.in_(activity_question_ids),
    ).all() if activity_question_ids else []
    completed_ids = {item.activity_id for item in completions}
    return LessonProgressResponse(
        kc_id=kc_id,
        lesson_completed="lesson" in completed_ids,
        completed_activity_ids=sorted(completed_ids - {"lesson"}),
        answered_question_ids=sorted(row[0] for row in answered),
    )


@router.get(
    "/{kc_id}/activities/{activity_id}/questions/{question_id}",
    response_model=LessonActivityQuestionResponse,
)
def get_lesson_activity_question(
    kc_id: str,
    activity_id: str,
    question_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonActivityQuestionResponse:
    lesson = _lesson_for_learner(kc_id, current_user, db)
    activity = next((section for section in lesson.sections if isinstance(section, GuidedActivitySection) and section.id == activity_id), None)
    if activity is None or question_id not in activity.question_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question is not linked to this lesson activity.")
    question = next((item for item in load_questions() if item.id == question_id), None)
    expected_kind = activity.purpose
    if question is None or question.kc != kc_id or question.kind != expected_kind:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The linked activity question is unavailable.")
    options = None
    if question.options:
        options = [{"id": option.id, "text": option.text} for option in question.options]
    return LessonActivityQuestionResponse(
        id=question.id,
        primary_kc=question.kc,
        tagged_kcs=list(question.also),
        kind=question.kind,
        format=question.format,
        stem=question.stem,
        options=options,
    )


@router.post("/{kc_id}/completion", response_model=LessonCompletionResponse)
def complete_lesson_activity(
    kc_id: str,
    payload: LessonCompletionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonCompletionResponse:
    lesson = _lesson_for_learner(kc_id, current_user, db)
    if payload.activity_id == "lesson":
        activity_kind = "lesson"
        question_ids: list[str] = []
    else:
        activity = next((section for section in lesson.sections if isinstance(section, GuidedActivitySection) and section.id == payload.activity_id), None)
        if activity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown lesson activity.")
        activity_kind = activity.purpose
        question_ids = activity.question_ids
        answered = {
            row[0] for row in db.query(Response.question_id).filter(
                Response.user_id == current_user.id,
                Response.question_id.in_(question_ids),
            ).all()
        }
        if answered != set(question_ids):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Answer every question in this activity before completing it.")

    existing = db.query(LearningCompletion).filter(
        LearningCompletion.user_id == current_user.id,
        LearningCompletion.kc_id == kc_id,
        LearningCompletion.activity_id == payload.activity_id,
    ).one_or_none()
    if existing is not None:
        return LessonCompletionResponse(kc_id=kc_id, activity_id=payload.activity_id, activity_kind=activity_kind, completed=True, already_completed=True)

    db.add(LearningCompletion(user_id=current_user.id, kc_id=kc_id, activity_id=payload.activity_id, activity_kind=activity_kind))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(LearningCompletion).filter(
            LearningCompletion.user_id == current_user.id,
            LearningCompletion.kc_id == kc_id,
            LearningCompletion.activity_id == payload.activity_id,
        ).one_or_none()
        if existing is None:
            raise
        return LessonCompletionResponse(kc_id=kc_id, activity_id=payload.activity_id, activity_kind=activity_kind, completed=True, already_completed=True)
    return LessonCompletionResponse(kc_id=kc_id, activity_id=payload.activity_id, activity_kind=activity_kind, completed=True, already_completed=False)


@router.get(
    "/{kc_id}",
    response_model=LessonAvailabilityResponse,
    summary="Get a published, generated, or unavailable lesson",
    description=(
        "Return published authored content or cached, explicitly unreviewed AI-generated "
        "content for a canonical knowledge component. Draft authored content is never exposed."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing or invalid bearer token."},
        status.HTTP_403_FORBIDDEN: {"description": "The KC is outside the learner's selected curriculum track."},
        status.HTTP_404_NOT_FOUND: {"description": "The KC ID is not in the canonical graph."},
    },
)
def get_lesson(
    kc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonAvailabilityResponse:
    """Serve published authored content or cached AI-generated content for a known canonical KC."""
    graph = load_graph()
    if kc_id not in graph.kc_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown knowledge component: {kc_id}.",
        )

    preferences = get_preferences(db, current_user)
    if (
        preferences is not None
        and preferences.desired_depth == "fundamentals"
        and kc_id in FUNDAMENTALS_EXCLUDED_KCS
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Knowledge component {kc_id!r} is outside the fundamentals curriculum.",
        )

    lesson = next(
        (
            item
            for item in load_lessons(graph=graph)
            if item.kc_id == kc_id and item.publication_status == "published"
        ),
        None,
    )
    if lesson is None:
        lesson = load_generated_lesson(kc_id, current_user.id)
    if lesson is None:
        return LessonAvailabilityResponse(
            kc_id=kc_id,
            status="unpublished",
            lesson=None,
            message="Lesson content for this concept has not been published yet.",
        )

    public_lesson = LessonPublicResponse.model_validate(
        lesson.model_dump(exclude={"publication_status"})
    )
    return LessonAvailabilityResponse(
        kc_id=kc_id,
        status="generated" if lesson.content_origin == "ai_generated" else "published",
        lesson=public_lesson,
        message=None,
    )
