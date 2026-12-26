from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.algorithms.labels import (
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
    classify_kc_label,
    display_label,
)
from app.algorithms.recommendation import ConceptCandidate, rank_candidates
from app.content.graph import load_graph
from app.models.bkt import BKTState
from app.models.learning_completion import LearningCompletion
from app.models.learner_preferences import LearnerPreferences
from app.models.response import Response
from app.models.user import User
from app.schemas.roadmap import (
    RoadmapConceptResponse,
    RoadmapResponse,
    RoadmapScheduleItem,
    RoadmapScheduleResponse,
    RoadmapStageResponse,
)

FUNDAMENTALS_EXCLUDED = {"DP", "DIJK"}
DAY_ORDER = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _schedule(concepts: list[tuple[str, str, int]], preferences: LearnerPreferences | None) -> RoadmapScheduleResponse:
    if preferences is None:
        return RoadmapScheduleResponse(available=False, warning="Set your study availability in Preferences to create a weekly plan.")

    days = [day for day in DAY_ORDER if day in (preferences.available_days or [])]
    if not days:
        return RoadmapScheduleResponse(
            available=False,
            daily_study_minutes=preferences.daily_study_minutes,
            available_days=[],
            target_date=preferences.target_date,
            warning="No available study days are saved. Update Preferences to create a plan.",
        )

    remaining = {day: preferences.daily_study_minutes for day in days}
    items: list[RoadmapScheduleItem] = []
    day_index = 0
    unscheduled: list[str] = []
    for kc_id, name, duration in concepts:
        # Keep an activity intact; never silently split a lesson into implausible fragments.
        placed = False
        for offset in range(len(days)):
            index = (day_index + offset) % len(days)
            day = days[index]
            if remaining[day] >= duration:
                items.append(RoadmapScheduleItem(day=day, concept_id=kc_id, concept_name=name, minutes=duration))
                remaining[day] -= duration
                day_index = index
                placed = True
                break
        if not placed:
            unscheduled.append(name)

    warning = None
    if unscheduled:
        warning = "Some lessons do not fit the saved daily time limit: " + ", ".join(unscheduled) + ". Increase your study time or leave more available days."
    if preferences.target_date and preferences.target_date < date.today() + timedelta(days=7):
        warning = (warning + " " if warning else "") + "Your target date is less than a week away; this weekly allocation is not a completion guarantee."

    return RoadmapScheduleResponse(
        available=True,
        daily_study_minutes=preferences.daily_study_minutes,
        available_days=days,
        target_date=preferences.target_date,
        items=items,
        warning=warning,
    )


def build_roadmap(db: Session, user: User) -> RoadmapResponse:
    graph = load_graph()
    preferences = db.query(LearnerPreferences).filter(LearnerPreferences.user_id == user.id).one_or_none()
    curriculum = preferences.desired_depth if preferences and preferences.desired_depth in {"fundamentals", "interview_ready"} else "interview_ready"
    included = set(graph.kc_ids)
    if curriculum == "fundamentals":
        included -= FUNDAMENTALS_EXCLUDED

    states = {
        row.kc_id: row
        for row in db.query(BKTState).filter(BKTState.user_id == user.id).all()
        if row.kc_id in included
    }
    completions = {
        row.kc_id
        for row in db.query(LearningCompletion).filter(LearningCompletion.user_id == user.id).all()
        if row.kc_id in included and row.activity_kind == "lesson"
    }
    response_counts: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for row in db.query(Response).filter(Response.user_id == user.id).all():
        if row.primary_kc in included:
            response_counts[row.primary_kc][0] += 1
            response_counts[row.primary_kc][1 if row.correct else 2] += 1

    stages: list[RoadmapStageResponse] = []
    candidates: list[ConceptCandidate] = []
    kc_order = {kc.id: index for index, kc in enumerate(graph.kcs)}
    stage_by_kc = {kc_id: stage for stage in graph.stages for kc_id in stage.kcs if kc_id in included}
    kc_by_id = {kc.id: kc for kc in graph.kcs}
    labels: dict[str, str] = {}
    for kc_id in included:
        state = states.get(kc_id)
        labels[kc_id] = (
            classify_kc_label(state.p_known, state.total_answers)
            if state is not None
            else LABEL_NO_EVIDENCE
        )

    for kc_id in included:
        state = states.get(kc_id)
        hard_gaps: tuple[str, ...] = ()
        stage = stage_by_kc[kc_id]
        candidates.append(ConceptCandidate(
            kc_id=kc_id,
            graph_order=kc_order[kc_id],
            stage_id=stage.id,
            mastery_label=labels[kc_id],
            total_answers=state.total_answers if state else 0,
            lesson_completed=kc_id in completions,
            hard_prerequisite_gaps=hard_gaps,
        ))

    ranked_recommendations = rank_candidates(candidates)
    recommendations = {item.kc_id: item for item in ranked_recommendations}
    recommended = next((item for item in ranked_recommendations if item.action != "none"), None)

    for stage in graph.stages:
        stage_concepts: list[RoadmapConceptResponse] = []
        for kc_id in stage.kcs:
            if kc_id not in included:
                continue
            kc = kc_by_id[kc_id]
            state = states.get(kc_id)
            counts = response_counts[kc_id]
            label = labels[kc_id]
            recommendation = recommendations[kc_id]
            if kc_id in completions:
                status = "completed"
            elif label == LABEL_NEEDS_PRACTICE:
                status = "needs_practice"
            elif label == LABEL_UNCLEAR:
                status = "unclear"
            elif label == LABEL_LOOKS_SOLID:
                status = "looks_solid"
            elif counts[0] > 0:
                status = "in_progress"
            else:
                status = "not_started"
            stage_concepts.append(RoadmapConceptResponse(
                id=kc.id,
                name=kc.name,
                area=kc.area,
                objective=kc.objective,
                estimated_minutes=kc.minutes,
                stage_id=stage.id,
                stage_title=stage.title,
                status=status,
                mastery_label=display_label(label),
                answers_total=counts[0],
                correct_answers=counts[1],
                wrong_answers=counts[2],
                lesson_completed=kc_id in completions,
                recommendation_reason=recommendation.reason if recommended and kc_id == recommended.kc_id else None,
                recommended_action=recommendation.action,
            ))
        if stage_concepts:
            stages.append(RoadmapStageResponse(
                id=stage.id,
                title=stage.title,
                description=stage.description,
                concepts=stage_concepts,
            ))

    completed_count = len(completions)
    next_action = recommended.action if recommended else "complete"
    next_reason = recommended.reason if recommended else "Every concept in this curriculum has a completed lesson and solid assessment evidence."
    next_id = recommended.kc_id if recommended else None
    schedule_concepts = [
        (kc.id, kc.name, kc.minutes)
        for kc in graph.kcs
        if kc.id in included and kc.id not in completions
    ]
    schedule = _schedule(schedule_concepts, preferences)

    return RoadmapResponse(
        curriculum=curriculum,
        stages=stages,
        next_concept_id=next_id,
        next_action=next_action,
        next_action_reason=next_reason,
        concepts_in_scope=len(included),
        concepts_completed=completed_count,
        schedule=schedule,
    )
