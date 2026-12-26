from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class OverviewLearner(BaseModel):
    name: str
    curriculum: Literal["fundamentals", "interview_ready"] | None
    daily_study_minutes: int | None
    target_date: date | None


class OverviewSummary(BaseModel):
    mastery: float | None
    concepts_with_evidence: int
    concepts_mastered: int
    concepts_in_scope: int
    questions_answered: int
    correct_answers: int
    accuracy: float | None


class OverviewAssessment(BaseModel):
    remaining_questions: int
    completed: bool


class OverviewNextStep(BaseModel):
    kind: Literal["assessment", "lesson", "complete"]
    title: str
    description: str | None
    href: str


class OverviewActivity(BaseModel):
    id: str
    kind: Literal["answer", "lesson"]
    title: str
    detail: str
    occurred_at: datetime


class OverviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    learner: OverviewLearner
    summary: OverviewSummary
    assessment: OverviewAssessment
    next_step: OverviewNextStep
    recent_activity: list[OverviewActivity]
