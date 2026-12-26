from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PublicQuestionOption(BaseModel):
    id: str
    text: str


class PublicQuestion(BaseModel):
    """Learner-facing question shape. It deliberately contains no answer key."""

    id: str
    primary_kc: str
    tagged_kcs: list[str] = Field(default_factory=list)
    kind: str
    format: str
    stem: str
    options: list[PublicQuestionOption] | None = None


class AssessmentQuestionResponse(BaseModel):
    done: bool
    question: PublicQuestion | None = None


class SubmitAssessmentRequest(BaseModel):
    question_id: str = Field(..., min_length=1, max_length=64)
    answer: str = Field(..., min_length=1, max_length=2000)
    request_id: UUID

    @field_validator("question_id", "answer")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Value must not be blank.")
        return cleaned


class SubmitAssessmentResponse(BaseModel):
    question_id: str
    correct: bool
    explanation: str
    label: str
    next: Literal["question", "done"]
    misconception_feedback: str | None = None
