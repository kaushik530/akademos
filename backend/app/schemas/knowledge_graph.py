from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GraphKCResponse(BaseModel):
    """One canonical knowledge component from the prerequisite graph."""

    id: str
    name: str
    area: str
    difficulty: int | float
    difficulty_basis: str
    minutes: int
    objective: str
    cross_cutting: bool


class CurriculumStageResponse(BaseModel):
    id: int
    title: str
    description: str
    kcs: list[str]


class GraphEdgeResponse(BaseModel):
    """One directed prerequisite edge (prerequisite -> dependent)."""

    model_config = ConfigDict(populate_by_name=True)

    from_kc: str = Field(..., alias="from")
    to_kc: str = Field(..., alias="to")
    type: Literal["hard", "soft"]
    rationale: str
    source: str
    review: str


class KnowledgeGraphResponse(BaseModel):
    """Read-only canonical prerequisite graph for the authenticated frontend."""

    kcs: list[GraphKCResponse]
    stages: list[CurriculumStageResponse]
    edges: list[GraphEdgeResponse]
