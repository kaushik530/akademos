from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CurriculumScope = Literal["fundamentals", "interview_ready"]
EdgeType = Literal["hard", "soft"]


class ProficiencyLevelResponse(BaseModel):
    level: int
    key: str
    name: str
    description: str


class ScopeInfoResponse(BaseModel):
    key: CurriculumScope
    name: str
    audience: str
    description: str
    concept_count: int


class ModuleSummaryResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    topic_count: int
    subtopic_count: int
    concept_count: int
    fundamentals_concept_count: int
    interview_ready_concept_count: int
    estimated_minutes: int
    scopes: list[CurriculumScope]


class CurriculumOverviewResponse(BaseModel):
    curriculum_key: str
    version: str
    title: str
    description: str
    scope: CurriculumScope | None = None
    module_count: int
    topic_count: int
    subtopic_count: int
    concept_count: int
    edge_count: int
    scopes: list[ScopeInfoResponse]
    proficiency_levels: list[ProficiencyLevelResponse]
    modules: list[ModuleSummaryResponse]


class ModuleListResponse(BaseModel):
    curriculum_key: str
    version: str
    scope: CurriculumScope | None = None
    module_count: int
    concept_count: int
    modules: list[ModuleSummaryResponse]


class ConceptPrerequisiteResponse(BaseModel):
    prerequisite_key: str
    name: str
    edge_type: EdgeType
    rationale: str
    module_key: str
    module_name: str
    order_index: int


class ConceptDependentResponse(BaseModel):
    concept_key: str
    name: str
    edge_type: EdgeType
    rationale: str
    module_key: str
    module_name: str
    order_index: int


class ConceptCatalogItemResponse(BaseModel):
    key: str
    name: str
    description: str
    objectives: list[str]
    domain: str
    difficulty: float
    estimated_minutes: int
    fundamentals_depth: int | None = None
    interview_ready_depth: int | None = None
    fundamentals_target_label: str | None = None
    interview_ready_target_label: str | None = None
    scopes: list[CurriculumScope]
    module_key: str
    topic_key: str
    subtopic_key: str
    order_index: int
    prerequisites: list[ConceptPrerequisiteResponse] = Field(default_factory=list)


class SubtopicCatalogResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    concepts: list[ConceptCatalogItemResponse]


class TopicCatalogResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    subtopics: list[SubtopicCatalogResponse]


class ModuleDetailResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    domain: str
    topic_count: int
    subtopic_count: int
    concept_count: int
    estimated_minutes: int
    scopes: list[CurriculumScope]
    topics: list[TopicCatalogResponse]


class ConceptDetailResponse(BaseModel):
    key: str
    name: str
    description: str
    objectives: list[str]
    domain: str
    difficulty: float
    estimated_minutes: int
    fundamentals_depth: int | None = None
    interview_ready_depth: int | None = None
    fundamentals_target_label: str | None = None
    interview_ready_target_label: str | None = None
    scopes: list[CurriculumScope]
    module_key: str
    module_name: str
    topic_key: str
    topic_name: str
    subtopic_key: str
    subtopic_name: str
    order_index: int
    prerequisites: list[ConceptPrerequisiteResponse] = Field(default_factory=list)
    dependents: list[ConceptDependentResponse] = Field(default_factory=list)


class GraphNodeResponse(BaseModel):
    key: str
    name: str
    description: str
    module_key: str
    module_name: str
    topic_key: str
    subtopic_key: str
    difficulty: float
    estimated_minutes: int
    scopes: list[CurriculumScope]
    fundamentals_depth: int | None = None
    interview_ready_depth: int | None = None
    order_index: int


class GraphEdgeResponse(BaseModel):
    from_key: str
    to_key: str
    edge_type: EdgeType
    rationale: str


class CurriculumGraphResponse(BaseModel):
    curriculum_key: str
    version: str
    scope: CurriculumScope | None = None
    node_count: int
    edge_count: int
    nodes: list[GraphNodeResponse]
    edges: list[GraphEdgeResponse]


class ProgressPrerequisiteResponse(BaseModel):
    prerequisite_key: str
    name: str
    module_key: str
    edge_type: EdgeType
    rationale: str
    mastered: bool


class ConceptProgressResponse(BaseModel):
    key: str
    name: str
    description: str
    objectives: list[str]
    domain: str
    difficulty: float
    estimated_minutes: int
    fundamentals_depth: int | None = None
    interview_ready_depth: int | None = None
    scopes: list[CurriculumScope]
    target_depth: int
    target_depth_label: str
    module_key: str
    topic_key: str
    subtopic_key: str
    order_index: int
    mastery_label: str
    mastery_status: str
    evidence_count: int
    correct_answers: int
    wrong_answers: int
    prerequisites: list[ProgressPrerequisiteResponse] = Field(default_factory=list)
    hard_prerequisites_met: bool
    soft_prerequisites_met: bool
    locked: bool
    eligible: bool
    is_next: bool


class NextConceptResponse(ConceptProgressResponse):
    module_name: str
    reason: str
    reason_label: str
    unlocks_count: int


class ProgressSummaryResponse(BaseModel):
    total_concepts: int
    mastered_count: int
    learning_count: int
    weak_count: int
    not_started_count: int
    locked_count: int
    started_count: int
    eligible_count: int


class SubtopicProgressResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    concepts: list[ConceptProgressResponse]


class TopicProgressResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    subtopics: list[SubtopicProgressResponse]


class ModuleProgressResponse(BaseModel):
    key: str
    name: str
    description: str
    order_index: int
    summary: ProgressSummaryResponse
    status: str
    has_next: bool
    topics: list[TopicProgressResponse]


class WeakConceptResponse(BaseModel):
    key: str
    name: str
    module_key: str
    target_depth: int
    target_depth_label: str
    mastery_label: str
    evidence_count: int


class CurriculumProgressResponse(BaseModel):
    curriculum_key: str
    curriculum_version: str
    scope: CurriculumScope
    scope_source: str
    summary: ProgressSummaryResponse
    modules: list[ModuleProgressResponse]
    next_concept: NextConceptResponse | None = None
    weak_concepts: list[WeakConceptResponse] = Field(default_factory=list)
