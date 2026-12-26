from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.content.graph import PrerequisiteGraph, load_graph

DEFAULT_QUESTIONS_DIR = Path(__file__).resolve().parents[2] / "content" / "questions"


class QuestionValidationError(ValueError):
    """Raised when question records fail schema or graph-reference validation."""


class MCQOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    text: str = Field(..., min_length=1)
    misconception: str | None = None
    feedback: str | None = None

    @field_validator("id", "text")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Option field must not be blank.")
        return cleaned


class AnswerKey(BaseModel):
    """Backend-only answer key; never expose in learner-facing API models."""

    model_config = ConfigDict(extra="forbid")

    expected: str = Field(..., min_length=1)
    accepted_variants: list[str] = Field(default_factory=list)

    @field_validator("expected")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Expected answer must not be blank.")
        return cleaned


class QuestionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    kc: str = Field(..., min_length=1)
    also: list[str] = Field(default_factory=list)
    kind: Literal["diagnostic", "guided", "reassess"]
    format: Literal["mcq", "typed"]
    difficulty: int | float = Field(..., gt=0)
    difficulty_basis: str = "author_estimate"
    stem: str = Field(..., min_length=1)
    options: list[MCQOption] | None = None
    answer: AnswerKey
    explanation: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)
    reviewed_by: str | None = None
    review_status: str = Field(..., min_length=1)

    @field_validator("id", "kc", "stem", "explanation", "author", "review_status")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question field must not be blank.")
        return cleaned


def validate_questions_data(
    raw_items: list[dict[str, Any]],
    valid_kc_ids: set[str],
) -> list[QuestionRecord]:
    """Validate a list of raw question dicts against schema and canonical KC IDs."""
    if not isinstance(raw_items, list):
        raise QuestionValidationError("Question payload must be a JSON list.")

    records: list[QuestionRecord] = []
    seen_ids: set[str] = set()

    for raw in raw_items:
        try:
            record = QuestionRecord.model_validate(raw)
        except ValidationError as exc:
            raise QuestionValidationError(f"Invalid question schema: {exc}") from exc

        if record.id in seen_ids:
            raise QuestionValidationError(f"Duplicate question ID: {record.id!r}.")
        seen_ids.add(record.id)

        if record.kc not in valid_kc_ids:
            raise QuestionValidationError(
                f"Question {record.id!r} references unknown primary KC {record.kc!r}."
            )

        for secondary in record.also:
            if secondary not in valid_kc_ids:
                raise QuestionValidationError(
                    f"Question {record.id!r} references unknown secondary KC {secondary!r}."
                )

        if record.format == "mcq":
            options = record.options or []
            if len(options) != 4:
                raise QuestionValidationError(
                    f"MCQ question {record.id!r} must have exactly 4 options, got {len(options)}."
                )
            option_ids = [opt.id for opt in options]
            if len(set(option_ids)) != 4:
                raise QuestionValidationError(
                    f"MCQ question {record.id!r} has duplicate option IDs."
                )
            if record.answer.expected not in option_ids:
                raise QuestionValidationError(
                    f"MCQ question {record.id!r} answer {record.answer.expected!r} does not match any option ID."
                )
            for opt in options:
                if opt.id != record.answer.expected and not (opt.misconception or "").strip():
                    raise QuestionValidationError(
                        f"Wrong option {opt.id!r} in MCQ {record.id!r} must include a misconception tag."
                    )
        else:
            if record.options:
                raise QuestionValidationError(
                    f"Typed question {record.id!r} must not define MCQ options."
                )

        records.append(record)

    return records


def load_questions(
    paths: list[Path | str] | Path | str | None = None,
    graph: PrerequisiteGraph | None = None,
) -> list[QuestionRecord]:
    """Load and validate question records from JSON files against the canonical graph."""
    resolved_graph = graph if graph is not None else load_graph()
    valid_kc_ids = resolved_graph.kc_ids

    if paths is None:
        file_paths = sorted(DEFAULT_QUESTIONS_DIR.glob("*.json"))
    elif isinstance(paths, (Path, str)):
        p = Path(paths)
        file_paths = sorted(p.glob("*.json")) if p.is_dir() else [p]
    else:
        file_paths = [Path(p) for p in paths]

    if not file_paths:
        raise QuestionValidationError("No question JSON files found.")

    raw_items: list[dict[str, Any]] = []
    for file_path in file_paths:
        try:
            loaded = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise QuestionValidationError(f"Malformed JSON in {file_path}: {exc}") from exc
        if not isinstance(loaded, list):
            raise QuestionValidationError(f"Question file {file_path} must contain a JSON list.")
        raw_items.extend(loaded)

    return validate_questions_data(raw_items, valid_kc_ids=valid_kc_ids)
