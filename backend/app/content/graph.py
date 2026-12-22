from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

DEFAULT_GRAPH_PATH = Path(__file__).resolve().parents[2] / "content" / "graph.json"
ALLOWED_EDGE_TYPES = {"hard", "soft"}


class GraphValidationError(ValueError):
    """Raised when prerequisite graph content fails structural or DAG validation."""


class KnowledgeComponent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    area: str = Field(..., min_length=1)
    difficulty: int | float = Field(..., gt=0)
    difficulty_basis: str = "author_estimate"
    minutes: int = Field(..., gt=0)
    objective: str = Field(..., min_length=1)
    cross_cutting: bool = False

    @field_validator("id", "name", "area", "objective")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class PrerequisiteEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_kc: str = Field(..., alias="from", min_length=1)
    to_kc: str = Field(..., alias="to", min_length=1)
    type: Literal["hard", "soft"]
    rationale: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    review: str = Field(..., min_length=1)

    @field_validator("from_kc", "to_kc", "rationale", "source", "review")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Edge field must not be blank.")
        return cleaned


class CurriculumStage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    kcs: list[str] = Field(..., min_length=1)


class PrerequisiteGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kcs: list[KnowledgeComponent]
    stages: list[CurriculumStage] = Field(..., min_length=1)
    edges: list[PrerequisiteEdge]

    @property
    def kc_ids(self) -> set[str]:
        return {kc.id for kc in self.kcs}

    def get_kc(self, kc_id: str) -> KnowledgeComponent | None:
        for kc in self.kcs:
            if kc.id == kc_id:
                return kc
        return None


def _detect_cycle(kc_ids: list[str], edges: list[PrerequisiteEdge]) -> list[str] | None:
    """Return a cycle path if a directed cycle exists using 3-color stdlib DFS."""
    adjacency: dict[str, list[str]] = {kc_id: [] for kc_id in kc_ids}
    for edge in edges:
        adjacency[edge.from_kc].append(edge.to_kc)

    white, gray, black = 0, 1, 2
    color: dict[str, int] = {kc_id: white for kc_id in kc_ids}
    stack: list[str] = []

    def dfs(node: str) -> list[str] | None:
        color[node] = gray
        stack.append(node)
        for neighbor in adjacency[node]:
            if color[neighbor] == gray:
                start = stack.index(neighbor)
                return stack[start:] + [neighbor]
            if color[neighbor] == white:
                cycle = dfs(neighbor)
                if cycle is not None:
                    return cycle
        stack.pop()
        color[node] = black
        return None

    for kc_id in kc_ids:
        if color[kc_id] == white:
            cycle = dfs(kc_id)
            if cycle is not None:
                return cycle
    return None


def validate_graph_data(raw: dict[str, Any]) -> PrerequisiteGraph:
    """Validate raw graph dictionary against schema and DAG invariants."""
    if not isinstance(raw, dict):
        raise GraphValidationError("Graph payload must be a JSON object.")
    if "kcs" not in raw or "edges" not in raw:
        raise GraphValidationError("Graph payload must include 'kcs' and 'edges'.")

    try:
        graph = PrerequisiteGraph.model_validate(raw)
    except ValidationError as exc:
        raise GraphValidationError(f"Invalid graph schema: {exc}") from exc

    seen_ids: set[str] = set()
    ordered_ids: list[str] = []
    for kc in graph.kcs:
        if kc.id in seen_ids:
            raise GraphValidationError(f"Duplicate KC ID: {kc.id!r}.")
        seen_ids.add(kc.id)
        ordered_ids.append(kc.id)

    stage_ids = [stage.id for stage in graph.stages]
    if stage_ids != list(range(1, len(stage_ids) + 1)):
        raise GraphValidationError("Curriculum stage IDs must be unique and sequential from 1.")
    staged_kcs: list[str] = []
    for stage in graph.stages:
        for kc_id in stage.kcs:
            if kc_id not in seen_ids:
                raise GraphValidationError(f"Unknown KC in curriculum stage {stage.id}: {kc_id!r}.")
            if kc_id in staged_kcs:
                raise GraphValidationError(f"KC appears in more than one curriculum stage: {kc_id!r}.")
            staged_kcs.append(kc_id)
    if set(staged_kcs) != seen_ids:
        missing = sorted(seen_ids - set(staged_kcs))
        raise GraphValidationError(f"Curriculum stages must include every KC exactly once; missing: {missing}.")

    cross_cutting_ids = {kc.id for kc in graph.kcs if kc.cross_cutting}
    seen_edges: set[tuple[str, str]] = set()
    for edge in graph.edges:
        if edge.from_kc in cross_cutting_ids or edge.to_kc in cross_cutting_ids:
            raise GraphValidationError(
                "Cross-cutting KCs cannot be encoded as direct prerequisite edges: "
                f"{edge.from_kc!r} -> {edge.to_kc!r}."
            )
        if edge.from_kc not in seen_ids:
            raise GraphValidationError(f"Unknown edge source KC: {edge.from_kc!r}.")
        if edge.to_kc not in seen_ids:
            raise GraphValidationError(f"Unknown edge target KC: {edge.to_kc!r}.")
        if edge.from_kc == edge.to_kc:
            raise GraphValidationError(f"Self-edge is not allowed: {edge.from_kc!r} -> {edge.to_kc!r}.")
        if edge.type not in ALLOWED_EDGE_TYPES:
            raise GraphValidationError(f"Unsupported edge type: {edge.type!r}.")
        pair = (edge.from_kc, edge.to_kc)
        if pair in seen_edges:
            raise GraphValidationError(f"Duplicate prerequisite edge: {edge.from_kc} -> {edge.to_kc}.")
        seen_edges.add(pair)

    cycle = _detect_cycle(ordered_ids, graph.edges)
    if cycle is not None:
        raise GraphValidationError(f"Directed cycle detected in prerequisite graph: {' -> '.join(cycle)}.")

    return graph


def load_graph(path: Path | str = DEFAULT_GRAPH_PATH) -> PrerequisiteGraph:
    """Load and validate the canonical prerequisite graph JSON file."""
    file_path = Path(path)
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise GraphValidationError(f"Malformed JSON in {file_path}: {exc}") from exc
    return validate_graph_data(raw)
