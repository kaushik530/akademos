from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from app.content.lessons import LessonSection, LessonReference


class LessonPublicResponse(BaseModel):
    """Learner-safe lesson payload; excludes publication and authoring internals."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    id: str
    kc_id: str
    title: str
    summary: str
    learning_objectives: list[str]
    estimated_minutes: int
    sections: list[LessonSection]
    references: list[LessonReference]
    author: str
    review_status: Literal["peer_reviewed", "ai_generated"]
    reviewed_by: str | None
    content_origin: Literal["authored", "ai_generated"] = "authored"


class LessonAvailabilityResponse(BaseModel):
    """Stable learner-facing result for both published and unpublished lessons."""

    model_config = ConfigDict(extra="forbid")

    kc_id: str
    status: Literal["published", "generated", "unpublished"]
    lesson: LessonPublicResponse | None
    message: str | None

    @model_validator(mode="after")
    def _consistent_availability_state(self) -> "LessonAvailabilityResponse":
        if self.status in {"published", "generated"}:
            if self.lesson is None or self.message is not None:
                raise ValueError("Available lesson states require content and no unavailable message.")
            if self.status == "generated" and self.lesson.content_origin != "ai_generated":
                raise ValueError("Generated availability requires AI-generated content.")
            if self.status == "published" and self.lesson.content_origin != "authored":
                raise ValueError("Published availability requires authored content.")
        elif self.lesson is not None or not (self.message or "").strip():
            raise ValueError("Unpublished availability requires a message and no lesson content.")
        return self


class GenerateLessonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    force_regenerate: bool = False


class LessonProgressResponse(BaseModel):
    """Learner-scoped completion and answer evidence for one published lesson."""

    model_config = ConfigDict(extra="forbid")

    kc_id: str
    lesson_completed: bool
    completed_activity_ids: list[str]
    answered_question_ids: list[str]


class LessonCompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_id: str


class LessonCompletionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kc_id: str
    activity_id: str
    activity_kind: Literal["lesson", "guided", "reassess"]
    completed: bool
    already_completed: bool


class LessonActivityQuestionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    primary_kc: str
    tagged_kcs: list[str] = []
    kind: Literal["guided", "reassess"]
    format: Literal["mcq", "typed"]
    stem: str
    options: list[dict[str, str]] | None = None
