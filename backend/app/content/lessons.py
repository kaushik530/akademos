from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    ValidationError,
    field_validator,
    model_validator,
)

from app.content.graph import PrerequisiteGraph, load_graph
from app.content.questions import load_questions

DEFAULT_LESSONS_DIR = Path(__file__).resolve().parents[2] / "content" / "lessons"


class LessonValidationError(ValueError):
    """Raised when authored lesson content violates its schema or graph contract."""


class StrictContentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="before")
    @classmethod
    def _reject_raw_html(cls, value: Any) -> Any:
        """Keep lesson content structured and text-only; the UI owns rendering."""
        html_tag = re.compile(
            r"</?(?:script|iframe|object|embed|style|html|head|body|div|span|p|h[1-6]|"
            r"img|svg|table|thead|tbody|tr|td|th|a|button|input|form|br|ul|ol|li|"
            r"section|article|header|footer|video|audio|canvas|details|summary)\b",
            re.IGNORECASE,
        )

        def inspect(item: Any) -> None:
            if isinstance(item, str) and html_tag.search(item):
                raise ValueError("Raw HTML is not permitted in lesson content.")
            if isinstance(item, dict):
                for nested in item.values():
                    inspect(nested)
            elif isinstance(item, list):
                for nested in item:
                    inspect(nested)

        inspect(value)
        return value


class LessonSectionBase(StrictContentModel):
    id: str = Field(..., min_length=1, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    heading: str = Field(..., min_length=1)


class ExplanationSection(LessonSectionBase):
    type: Literal["explanation"]
    paragraphs: list[str] = Field(..., min_length=1)
    key_points: list[str] = Field(default_factory=list)

    @field_validator("paragraphs", "key_points")
    @classmethod
    def _non_blank_items(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("Lesson text items must not be blank.")
        return cleaned


class WorkedExampleStep(StrictContentModel):
    title: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    code: str | None = None


class WorkedExampleSection(LessonSectionBase):
    type: Literal["worked_example"]
    scenario: str = Field(..., min_length=1)
    steps: list[WorkedExampleStep] = Field(..., min_length=1)
    takeaway: str = Field(..., min_length=1)


class MisconceptionSection(LessonSectionBase):
    type: Literal["misconception"]
    misconception: str = Field(..., min_length=1)
    correction: str = Field(..., min_length=1)
    why_it_matters: str = Field(..., min_length=1)


class CalloutSection(LessonSectionBase):
    type: Literal["callout"]
    tone: Literal["note", "tip", "warning"]
    body: str = Field(..., min_length=1)


class GuidedActivitySection(LessonSectionBase):
    type: Literal["guided_activity"]
    purpose: Literal["guided", "reassess"]
    question_ids: list[str] = Field(..., min_length=1)
    instruction: str = Field(..., min_length=1)

    @field_validator("question_ids")
    @classmethod
    def _unique_question_ids(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("Guided activity question IDs must not be blank.")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("Guided activity question IDs must be unique.")
        return cleaned


class VisualizationStep(StrictContentModel):
    title: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    focus: list[str] = Field(default_factory=list)


class VisualizationBriefSection(LessonSectionBase):
    type: Literal["visualization_brief"]
    visualization: Literal[
        "array_trace",
        "recursion_tree",
        "dp_table",
        "graph_walkthrough",
        "complexity_comparison",
    ]
    purpose: str = Field(..., min_length=1)
    steps: list[VisualizationStep] = Field(..., min_length=1)


LessonSection = Annotated[
    Union[
        ExplanationSection,
        WorkedExampleSection,
        MisconceptionSection,
        CalloutSection,
        GuidedActivitySection,
        VisualizationBriefSection,
    ],
    Field(discriminator="type"),
]


class LessonReference(StrictContentModel):
    title: str = Field(..., min_length=1)
    publisher: str = Field(..., min_length=1)
    url: HttpUrl
    relevance: str = Field(..., min_length=1)


class LessonRecord(StrictContentModel):
    schema_version: Literal["1.0"]
    id: str = Field(..., min_length=1, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    kc_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=1)
    learning_objectives: list[str] = Field(..., min_length=1)
    estimated_minutes: int = Field(..., gt=0, le=240)
    sections: list[LessonSection] = Field(..., min_length=1)
    references: list[LessonReference] = Field(default_factory=list)
    author: str = Field(..., min_length=1)
    review_status: Literal[
        "draft", "author_reviewed", "peer_review_pending", "peer_reviewed", "ai_generated"
    ] = "draft"
    reviewed_by: str | None = None
    publication_status: Literal["draft", "published"] = "draft"
    content_origin: Literal["authored", "ai_generated"] = "authored"

    @field_validator("learning_objectives")
    @classmethod
    def _valid_objectives(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("Learning objectives must not be blank.")
        return cleaned

    @model_validator(mode="after")
    def _validate_publication_and_sections(self) -> "LessonRecord":
        section_ids = [section.id for section in self.sections]
        if len(section_ids) != len(set(section_ids)):
            raise ValueError("Lesson section IDs must be unique within a lesson.")
        if any(isinstance(section, GuidedActivitySection) and section.id == "lesson" for section in self.sections):
            raise ValueError("The section ID 'lesson' is reserved for lesson completion.")
        if self.content_origin == "ai_generated" and self.review_status != "ai_generated":
            raise ValueError("AI-generated lessons must retain ai_generated review status.")
        if self.content_origin == "ai_generated" and self.publication_status != "draft":
            raise ValueError("AI-generated lessons cannot be published as peer-reviewed content.")
        if self.review_status == "peer_reviewed" and not (self.reviewed_by or "").strip():
            raise ValueError("Peer-reviewed lessons must identify the reviewer.")
        if self.publication_status == "published":
            if self.review_status != "peer_reviewed":
                raise ValueError("Published lessons must have peer_reviewed status.")
            if not (self.reviewed_by or "").strip():
                raise ValueError("Published lessons must identify the peer reviewer.")
        return self


def validate_lessons_data(
    raw_items: list[dict[str, Any]],
    valid_kc_ids: set[str],
) -> list[LessonRecord]:
    """Validate lesson records and enforce unique lesson/KC ownership."""
    if not isinstance(raw_items, list):
        raise LessonValidationError("Lesson payload must be a JSON list.")

    records: list[LessonRecord] = []
    seen_ids: set[str] = set()
    seen_kcs: set[str] = set()

    for raw in raw_items:
        try:
            record = LessonRecord.model_validate(raw)
        except ValidationError as exc:
            raise LessonValidationError(f"Invalid lesson schema: {exc}") from exc

        if record.id in seen_ids:
            raise LessonValidationError(f"Duplicate lesson ID: {record.id!r}.")
        seen_ids.add(record.id)

        if record.kc_id not in valid_kc_ids:
            raise LessonValidationError(
                f"Lesson {record.id!r} references unknown KC {record.kc_id!r}."
            )
        if record.kc_id in seen_kcs:
            raise LessonValidationError(
                f"More than one lesson is defined for KC {record.kc_id!r}."
            )
        seen_kcs.add(record.kc_id)
        records.append(record)

    return records


def load_lessons(
    paths: list[Path | str] | Path | str | None = None,
    graph: PrerequisiteGraph | None = None,
) -> list[LessonRecord]:
    """Load all lesson files; an empty directory is valid before lessons are authored."""
    resolved_graph = graph if graph is not None else load_graph()

    if paths is None:
        file_paths = sorted(DEFAULT_LESSONS_DIR.glob("*.json"))
    elif isinstance(paths, (Path, str)):
        path = Path(paths)
        file_paths = sorted(path.glob("*.json")) if path.is_dir() else [path]
    else:
        file_paths = [Path(path) for path in paths]

    raw_items: list[dict[str, Any]] = []
    for file_path in file_paths:
        try:
            loaded = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise LessonValidationError(f"Malformed JSON in {file_path}: {exc}") from exc
        except OSError as exc:
            raise LessonValidationError(f"Could not read lesson file {file_path}: {exc}") from exc

        if not isinstance(loaded, dict):
            raise LessonValidationError(
                f"Lesson file {file_path} must contain one JSON object."
            )
        raw_items.append(loaded)

    lessons = validate_lessons_data(raw_items, valid_kc_ids=resolved_graph.kc_ids)
    activity_sections = [
        (lesson, section)
        for lesson in lessons
        for section in lesson.sections
        if isinstance(section, GuidedActivitySection)
    ]
    if activity_sections:
        question_by_id = {question.id: question for question in load_questions(graph=resolved_graph)}
        for lesson in lessons:
            linked_ids = [
                question_id
                for section in lesson.sections
                if isinstance(section, GuidedActivitySection)
                for question_id in section.question_ids
            ]
            if len(linked_ids) != len(set(linked_ids)):
                raise LessonValidationError(
                    f"Lesson {lesson.id!r} links one question from multiple activities."
                )
        for lesson, section in activity_sections:
            for question_id in section.question_ids:
                question = question_by_id.get(question_id)
                if question is None:
                    raise LessonValidationError(
                        f"Lesson {lesson.id!r} references unknown question {question_id!r}."
                    )
                if question.kc != lesson.kc_id:
                    raise LessonValidationError(
                        f"Lesson {lesson.id!r} references question {question_id!r} "
                        f"for a different primary KC ({question.kc!r})."
                    )
                if question.kind != section.purpose:
                    raise LessonValidationError(
                        f"Lesson {lesson.id!r} references question {question_id!r} "
                        f"with kind {question.kind!r}, expected {section.purpose!r}."
                    )
    return lessons
