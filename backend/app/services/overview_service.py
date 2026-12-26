from __future__ import annotations

from collections import defaultdict

from sqlalchemy.orm import Session

from app.algorithms.labels import LABEL_LOOKS_SOLID, classify_kc_label
from app.content.graph import load_graph
from app.content.questions import load_questions
from app.models.bkt import BKTState
from app.models.learning_completion import LearningCompletion
from app.models.learner_preferences import LearnerPreferences
from app.models.response import Response
from app.models.user import User
from app.schemas.overview import (
    OverviewActivity,
    OverviewAssessment,
    OverviewLearner,
    OverviewNextStep,
    OverviewResponse,
    OverviewSummary,
)
from app.services.assessment_service import FUNDAMENTALS_EXCLUDED_KCS


def get_overview(db: Session, user: User) -> OverviewResponse:
    graph = load_graph()
    preferences = (
        db.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user.id)
        .one_or_none()
    )
    scope = preferences.desired_depth if preferences else None
    eligible_kcs = [
        kc for kc in graph.kcs
        if not (scope == "fundamentals" and kc.id in FUNDAMENTALS_EXCLUDED_KCS)
    ]
    eligible_ids = {kc.id for kc in eligible_kcs}

    bank = [
        question for question in load_questions(graph=graph)
        if not (scope == "fundamentals" and question.kc in FUNDAMENTALS_EXCLUDED_KCS)
    ]
    answered_ids = {
        row[0]
        for row in db.query(Response.question_id)
        .filter(Response.user_id == user.id)
        .all()
    }
    remaining = sum(question.id not in answered_ids for question in bank)

    response_query = db.query(Response).filter(Response.user_id == user.id)
    if eligible_ids:
        response_query = response_query.filter(Response.primary_kc.in_(eligible_ids))
    else:
        response_query = response_query.filter(Response.id.is_(None))
    responses = response_query.order_by(Response.submitted_at.desc()).all()
    states = (
        db.query(BKTState)
        .filter(BKTState.user_id == user.id, BKTState.kc_id.in_(eligible_ids))
        .all()
    ) if eligible_ids else []
    state_by_kc = {state.kc_id: state for state in states}

    labels = {
        kc.id: (
            classify_kc_label(state_by_kc[kc.id].p_known, state_by_kc[kc.id].total_answers)
            if kc.id in state_by_kc else "no_evidence"
        )
        for kc in eligible_kcs
    }
    evidence_states = [
        state for state in states if state.total_answers > 0
    ]
    mastery_states = [
        state for state in states if state.total_answers >= 2
    ]
    mastery = (
        round(sum(state.p_known for state in mastery_states) / len(mastery_states) * 100, 1)
        if mastery_states else None
    )
    questions_answered = len(responses)
    correct_answers = sum(1 for response in responses if response.correct)
    accuracy = (
        round(correct_answers / questions_answered * 100, 1)
        if questions_answered else None
    )

    if remaining:
        next_step = OverviewNextStep(
            kind="assessment",
            title="Continue your assessment",
            description=f"{remaining} questions remaining",
            href="/assessment",
        )
    else:
        next_kc = next(
            (kc for kc in eligible_kcs if labels[kc.id] != LABEL_LOOKS_SOLID),
            None,
        )
        if next_kc:
            next_step = OverviewNextStep(
                kind="lesson",
                title=next_kc.name,
                description="Continue with the next concept in your curriculum",
                href=f"/learn/{next_kc.id}",
            )
        else:
            next_step = OverviewNextStep(
                kind="complete",
                title="Curriculum complete",
                description="Every concept in this curriculum has solid assessment evidence.",
                href="/progress",
            )

    concept_names = {kc.id: kc.name for kc in graph.kcs}
    activity: list[OverviewActivity] = []
    for response in responses[:8]:
        activity.append(OverviewActivity(
            id=f"answer-{response.id}",
            kind="answer",
            title=concept_names.get(response.primary_kc, response.primary_kc),
            detail="Correct answer" if response.correct else "Incorrect answer",
            occurred_at=response.submitted_at,
        ))

    completions = (
        db.query(LearningCompletion)
        .filter(LearningCompletion.user_id == user.id)
        .order_by(LearningCompletion.completed_at.desc())
        .limit(8)
        .all()
    )
    for completion in completions:
        activity.append(OverviewActivity(
            id=f"lesson-{completion.id}",
            kind="lesson",
            title=concept_names.get(completion.kc_id, completion.kc_id),
            detail={
                "lesson": "Lesson completed",
                "guided": "Guided practice completed",
                "reassess": "Reassessment completed",
            }.get(completion.activity_kind, "Learning activity completed"),
            occurred_at=completion.completed_at,
        ))
    activity.sort(key=lambda item: item.occurred_at, reverse=True)

    return OverviewResponse(
        learner=OverviewLearner(
            name=user.name,
            curriculum=scope,
            daily_study_minutes=preferences.daily_study_minutes if preferences else None,
            target_date=preferences.target_date if preferences else None,
        ),
        summary=OverviewSummary(
            mastery=mastery,
            concepts_with_evidence=len(evidence_states),
            concepts_mastered=sum(label == LABEL_LOOKS_SOLID for label in labels.values()),
            concepts_in_scope=len(eligible_kcs),
            questions_answered=questions_answered,
            correct_answers=correct_answers,
            accuracy=accuracy,
        ),
        assessment=OverviewAssessment(
            remaining_questions=remaining,
            completed=remaining == 0,
        ),
        next_step=next_step,
        recent_activity=activity[:6],
    )
