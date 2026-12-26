from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RoadmapConceptResponse(BaseModel):
    id: str
    name: str
    area: str
    objective: str
    estimated_minutes: int
    stage_id: int
    stage_title: str
    status: Literal["not_started", "in_progress", "needs_practice", "unclear", "looks_solid", "completed"]
    mastery_label: str
    answers_total: int
    correct_answers: int
    wrong_answers: int
    lesson_completed: bool
    recommendation_reason: str | None = None
    recommended_action: Literal["lesson", "assessment", "review", "none"]


class RoadmapStageResponse(BaseModel):
    id: int
    title: str
    description: str
    concepts: list[RoadmapConceptResponse]


class RoadmapScheduleItem(BaseModel):
    day: str
    concept_id: str
    concept_name: str
    minutes: int


class RoadmapScheduleResponse(BaseModel):
    available: bool
    daily_study_minutes: int | None = None
    available_days: list[str] = []
    target_date: date | None = None
    items: list[RoadmapScheduleItem] = []
    warning: str | None = None


class RoadmapResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    curriculum: Literal["fundamentals", "interview_ready"]
    stages: list[RoadmapStageResponse]
    next_concept_id: str | None = None
    next_action: Literal["assessment", "lesson", "review", "complete"]
    next_action_reason: str
    concepts_in_scope: int
    concepts_completed: int
    schedule: RoadmapScheduleResponse
