"""Validation and in-memory catalog assembly for the Day 9 DSA curriculum."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property, lru_cache
from typing import Any, Iterable, Mapping, Sequence

from app.algorithms.graph import top_kahn_order
from app.curriculum.dsa_curriculum import (
    CURRICULUM_DESCRIPTION,
    CURRICULUM_KEY,
    CURRICULUM_TITLE,
    CURRICULUM_VERSION,
    EXISTING_KC_MAPPING,
    MODULES,
    PROFICIENCY_BY_LEVEL,
    SCOPES,
)
from app.curriculum.dsa_prerequisites import DSA_PREREQUISITES

EXPECTED_MODULE_COUNT = 13
ALLOWED_EDGE_TYPES = frozenset({"hard", "soft"})
_ALLOWED_BOUNDARY_SCOPES = frozenset({"fundamentals", "interview_ready"})

_KC_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_SLUG_KEY_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

_KC_REQUIRED_FIELDS = {
    "key",
    "name",
    "description",
    "objectives",
    "domain",
    "difficulty",
    "estimated_minutes",
    "fundamentals_depth",
    "interview_ready_depth",
}
_EDGE_REQUIRED_FIELDS = {"from_key", "to_key", "edge_type", "rationale"}


class CurriculumValidationError(ValueError):
    """Raised when the curriculum hierarchy, scopes or prerequisite DAG is invalid."""


@dataclass(frozen=True)
class ConceptSpec:
    key: str
    name: str
    description: str
    objectives: tuple[str, ...]
    domain: str
    difficulty: float
    estimated_minutes: int
    fundamentals_depth: int | None
    interview_ready_depth: int | None
    module_key: str
    topic_key: str
    subtopic_key: str
    order_index: int

    @property
    def scopes(self) -> tuple[str, ...]:
        found: list[str] = []
        if self.fundamentals_depth is not None:
            found.append("fundamentals")
        if self.interview_ready_depth is not None:
            found.append("interview_ready")
        return tuple(found)

    def target_depth(self, scope: str) -> int | None:
        if scope == "fundamentals":
            return self.fundamentals_depth
        if scope == "interview_ready":
            return self.interview_ready_depth
        raise ValueError(f"Unsupported curriculum scope: {scope!r}.")

    def target_depth_label(self, scope: str) -> str | None:
        depth = self.target_depth(scope)
        if depth is None:
            return None
        level = PROFICIENCY_BY_LEVEL[depth]
        return f"L{depth} {level['name']}"


@dataclass(frozen=True)
class SubtopicSpec:
    key: str
    name: str
    description: str
    order_index: int
    module_key: str
    topic_key: str
    concepts: tuple[ConceptSpec, ...]


@dataclass(frozen=True)
class TopicSpec:
    key: str
    name: str
    description: str
    order_index: int
    module_key: str
    subtopics: tuple[SubtopicSpec, ...]


@dataclass(frozen=True)
class ModuleSpec:
    key: str
    name: str
    description: str
    order_index: int
    topics: tuple[TopicSpec, ...]


@dataclass(frozen=True)
class PrerequisiteEdgeSpec:
    from_key: str
    to_key: str
    edge_type: str
    rationale: str


@dataclass(frozen=True)
class CurriculumCatalog:
    modules: tuple[ModuleSpec, ...]
    concepts: tuple[ConceptSpec, ...]
    edges: tuple[PrerequisiteEdgeSpec, ...]

    @cached_property
    def concepts_by_key(self) -> dict[str, ConceptSpec]:
        return {concept.key: concept for concept in self.concepts}

    @cached_property
    def modules_by_key(self) -> dict[str, ModuleSpec]:
        return {module.key: module for module in self.modules}

    @cached_property
    def _edges_by_target(self) -> dict[str, tuple[PrerequisiteEdgeSpec, ...]]:
        grouped: dict[str, list[PrerequisiteEdgeSpec]] = {}
        for edge in self.edges:
            grouped.setdefault(edge.to_key, []).append(edge)
        return {key: tuple(value) for key, value in grouped.items()}

    @cached_property
    def _edges_by_source(self) -> dict[str, tuple[PrerequisiteEdgeSpec, ...]]:
        grouped: dict[str, list[PrerequisiteEdgeSpec]] = {}
        for edge in self.edges:
            grouped.setdefault(edge.from_key, []).append(edge)
        return {key: tuple(value) for key, value in grouped.items()}

    @property
    def concept_keys(self) -> set[str]:
        return set(self.concepts_by_key)

    def get_concept(self, concept_key: str) -> ConceptSpec:
        try:
            return self.concepts_by_key[concept_key]
        except KeyError as exc:
            raise KeyError(f"Unknown concept key: {concept_key!r}.") from exc

    def concepts_in_scope(self, scope: str) -> tuple[ConceptSpec, ...]:
        if scope not in SCOPES:
            raise CurriculumValidationError(f"Unknown curriculum scope: {scope!r}.")
        return tuple(
            concept
            for concept in self.concepts
            if concept.target_depth(scope) is not None
        )

    def scope_concept_keys(self, scope: str) -> set[str]:
        return {concept.key for concept in self.concepts_in_scope(scope)}

    def prerequisites_of(self, concept_key: str) -> tuple[PrerequisiteEdgeSpec, ...]:
        self.get_concept(concept_key)
        return self._edges_by_target.get(concept_key, ())

    def hard_prerequisites_of(self, concept_key: str) -> tuple[str, ...]:
        return tuple(
            sorted(
                edge.from_key
                for edge in self.prerequisites_of(concept_key)
                if edge.edge_type == "hard"
            )
        )

    def soft_prerequisites_of(self, concept_key: str) -> tuple[str, ...]:
        return tuple(
            sorted(
                edge.from_key
                for edge in self.prerequisites_of(concept_key)
                if edge.edge_type == "soft"
            )
        )

    def dependents_of(self, concept_key: str) -> tuple[PrerequisiteEdgeSpec, ...]:
        self.get_concept(concept_key)
        return self._edges_by_source.get(concept_key, ())

    def root_concepts(self) -> tuple[ConceptSpec, ...]:
        return tuple(
            concept
            for concept in self.concepts
            if not self.prerequisites_of(concept.key)
        )

    def topological_order(self) -> tuple[str, ...]:
        priority = {concept.key: index for index, concept in enumerate(self.concepts)}
        order = top_kahn_order(
            [concept.key for concept in self.concepts],
            [(edge.from_key, edge.to_key) for edge in self.edges],
            priority=priority,
        )
        return tuple(order)

    def scope_counts(self) -> dict[str, int]:
        return {
            scope: sum(
                1 for concept in self.concepts if concept.target_depth(scope) is not None
            )
            for scope in SCOPES
        }


def _require_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CurriculumValidationError(f"{label} must be a non-empty string.")
    return value.strip()


def _validate_key(value: Any, label: str, pattern: re.Pattern[str]) -> str:
    key = _require_text(value, label)
    if not pattern.match(key):
        raise CurriculumValidationError(f"{label} has an invalid stable key: {key!r}.")
    return key


def _validate_depth(
    value: Any,
    label: str,
    *,
    allowed_min: int,
    allowed_max: int,
) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise CurriculumValidationError(f"{label} must be an integer or null, got {value!r}.")
    if not allowed_min <= value <= allowed_max:
        raise CurriculumValidationError(
            f"{label} must be between L{allowed_min} and L{allowed_max}, got L{value}."
        )
    return value


def _validate_concept(
    raw: Any,
    *,
    module_key: str,
    topic_key: str,
    subtopic_key: str,
    order_index: int,
) -> ConceptSpec:
    if not isinstance(raw, Mapping):
        raise CurriculumValidationError("Each concept must be a mapping.")
    missing = _KC_REQUIRED_FIELDS - set(raw)
    if missing:
        raise CurriculumValidationError(
            f"Concept is missing required fields: {sorted(missing)}."
        )
    extra = set(raw) - _KC_REQUIRED_FIELDS
    if extra:
        raise CurriculumValidationError(
            f"Concept has unknown fields: {sorted(extra)}."
        )

    key = _validate_key(raw["key"], "Concept key", _KC_KEY_RE)
    name = _require_text(raw["name"], f"Concept {key} name")
    description = _require_text(raw["description"], f"Concept {key} description")
    domain = _require_text(raw["domain"], f"Concept {key} domain")

    raw_objectives = raw["objectives"]
    if not isinstance(raw_objectives, (list, tuple)) or not raw_objectives:
        raise CurriculumValidationError(
            f"Concept {key} must define at least one learning objective."
        )
    objectives: list[str] = []
    for objective in raw_objectives:
        cleaned = _require_text(objective, f"Concept {key} objective")
        if cleaned in objectives:
            raise CurriculumValidationError(f"Concept {key} has a duplicate objective.")
        objectives.append(cleaned)

    difficulty = raw["difficulty"]
    if isinstance(difficulty, bool) or not isinstance(difficulty, (int, float)):
        raise CurriculumValidationError(f"Concept {key} difficulty must be numeric.")
    if difficulty <= 0:
        raise CurriculumValidationError(f"Concept {key} difficulty must be positive.")

    minutes = raw["estimated_minutes"]
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
        raise CurriculumValidationError(
            f"Concept {key} estimated_minutes must be a positive integer."
        )

    fundamentals_depth = _validate_depth(
        raw["fundamentals_depth"],
        f"Concept {key} fundamentals_depth",
        allowed_min=1,
        allowed_max=3,
    )
    interview_ready_depth = _validate_depth(
        raw["interview_ready_depth"],
        f"Concept {key} interview_ready_depth",
        allowed_min=3,
        allowed_max=5,
    )
    if fundamentals_depth is None and interview_ready_depth is None:
        raise CurriculumValidationError(
            f"Concept {key} must belong to at least one curriculum scope."
        )
    if fundamentals_depth is not None and interview_ready_depth is None:
        raise CurriculumValidationError(
            f"Concept {key} is in Fundamentals but missing an Interview Ready target depth."
        )
    if (
        fundamentals_depth is not None
        and interview_ready_depth is not None
        and interview_ready_depth < fundamentals_depth
    ):
        raise CurriculumValidationError(
            f"Concept {key} Interview Ready depth cannot be shallower than Fundamentals."
        )

    return ConceptSpec(
        key=key,
        name=name,
        description=description,
        objectives=tuple(objectives),
        domain=domain,
        difficulty=float(difficulty),
        estimated_minutes=minutes,
        fundamentals_depth=fundamentals_depth,
        interview_ready_depth=interview_ready_depth,
        module_key=module_key,
        topic_key=topic_key,
        subtopic_key=subtopic_key,
        order_index=order_index,
    )


def validate_curriculum(
    modules: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    *,
    expected_module_count: int = EXPECTED_MODULE_COUNT,
) -> CurriculumCatalog:
    """Validate hierarchy, keys, scopes, references and acyclicity."""
    if not isinstance(modules, Sequence) or isinstance(modules, (str, bytes)):
        raise CurriculumValidationError("Modules must be a sequence.")
    if len(modules) != expected_module_count:
        raise CurriculumValidationError(
            f"Curriculum must contain exactly {expected_module_count} modules, got {len(modules)}."
        )

    seen_module_keys: set[str] = set()
    seen_topic_keys: set[str] = set()
    seen_subtopic_keys: set[str] = set()
    seen_concept_keys: set[str] = set()

    built_modules: list[ModuleSpec] = []
    flat_concepts: list[ConceptSpec] = []
    concept_order = 0

    for module_index, raw_module in enumerate(modules):
        if not isinstance(raw_module, Mapping):
            raise CurriculumValidationError("Each module must be a mapping.")
        module_key = _validate_key(
            raw_module.get("key"), f"Module[{module_index}] key", _SLUG_KEY_RE
        )
        if module_key in seen_module_keys:
            raise CurriculumValidationError(f"Duplicate module key: {module_key!r}.")
        seen_module_keys.add(module_key)
        module_name = _require_text(raw_module.get("name"), f"Module {module_key} name")
        module_description = _require_text(
            raw_module.get("description"), f"Module {module_key} description"
        )

        raw_topics = raw_module.get("topics")
        if not isinstance(raw_topics, Sequence) or isinstance(raw_topics, (str, bytes)) or not raw_topics:
            raise CurriculumValidationError(f"Module {module_key} must contain topics.")

        built_topics: list[TopicSpec] = []
        for topic_index, raw_topic in enumerate(raw_topics):
            if not isinstance(raw_topic, Mapping):
                raise CurriculumValidationError("Each topic must be a mapping.")
            topic_key = _validate_key(
                raw_topic.get("key"),
                f"Topic[{topic_index}] key in module {module_key}",
                _SLUG_KEY_RE,
            )
            if topic_key in seen_topic_keys:
                raise CurriculumValidationError(f"Duplicate topic key: {topic_key!r}.")
            seen_topic_keys.add(topic_key)
            topic_name = _require_text(raw_topic.get("name"), f"Topic {topic_key} name")
            topic_description = _require_text(
                raw_topic.get("description"), f"Topic {topic_key} description"
            )

            raw_subtopics = raw_topic.get("subtopics")
            if (
                not isinstance(raw_subtopics, Sequence)
                or isinstance(raw_subtopics, (str, bytes))
                or not raw_subtopics
            ):
                raise CurriculumValidationError(f"Topic {topic_key} must contain subtopics.")

            built_subtopics: list[SubtopicSpec] = []
            for subtopic_index, raw_subtopic in enumerate(raw_subtopics):
                if not isinstance(raw_subtopic, Mapping):
                    raise CurriculumValidationError("Each subtopic must be a mapping.")
                subtopic_key = _validate_key(
                    raw_subtopic.get("key"),
                    f"Subtopic[{subtopic_index}] key in topic {topic_key}",
                    _SLUG_KEY_RE,
                )
                if subtopic_key in seen_subtopic_keys:
                    raise CurriculumValidationError(
                        f"Duplicate subtopic key: {subtopic_key!r}."
                    )
                seen_subtopic_keys.add(subtopic_key)
                subtopic_name = _require_text(
                    raw_subtopic.get("name"), f"Subtopic {subtopic_key} name"
                )
                subtopic_description = _require_text(
                    raw_subtopic.get("description"), f"Subtopic {subtopic_key} description"
                )

                raw_concepts = raw_subtopic.get("concepts")
                if (
                    not isinstance(raw_concepts, Sequence)
                    or isinstance(raw_concepts, (str, bytes))
                    or not raw_concepts
                ):
                    raise CurriculumValidationError(
                        f"Subtopic {subtopic_key} must contain knowledge components."
                    )

                built_concepts: list[ConceptSpec] = []
                for raw_concept in raw_concepts:
                    concept = _validate_concept(
                        raw_concept,
                        module_key=module_key,
                        topic_key=topic_key,
                        subtopic_key=subtopic_key,
                        order_index=concept_order,
                    )
                    if concept.key in seen_concept_keys:
                        raise CurriculumValidationError(
                            f"Duplicate concept key: {concept.key!r}."
                        )
                    seen_concept_keys.add(concept.key)
                    built_concepts.append(concept)
                    flat_concepts.append(concept)
                    concept_order += 1

                built_subtopics.append(
                    SubtopicSpec(
                        key=subtopic_key,
                        name=subtopic_name,
                        description=subtopic_description,
                        order_index=subtopic_index,
                        module_key=module_key,
                        topic_key=topic_key,
                        concepts=tuple(built_concepts),
                    )
                )

            built_topics.append(
                TopicSpec(
                    key=topic_key,
                    name=topic_name,
                    description=topic_description,
                    order_index=topic_index,
                    module_key=module_key,
                    subtopics=tuple(built_subtopics),
                )
            )

        fundamentals_in_module = [
            concept
            for topic in built_topics
            for subtopic in topic.subtopics
            for concept in subtopic.concepts
            if concept.fundamentals_depth is not None
        ]
        if not fundamentals_in_module:
            raise CurriculumValidationError(
                f"Module {module_key} has no Fundamentals knowledge components."
            )

        built_modules.append(
            ModuleSpec(
                key=module_key,
                name=module_name,
                description=module_description,
                order_index=module_index,
                topics=tuple(built_topics),
            )
        )

    for scope in SCOPES:
        if not any(concept.target_depth(scope) is not None for concept in flat_concepts):
            raise CurriculumValidationError(f"Scope {scope!r} has no knowledge components.")

    if not isinstance(edges, Sequence) or isinstance(edges, (str, bytes)):
        raise CurriculumValidationError("Prerequisite edges must be a sequence.")

    built_edges: list[PrerequisiteEdgeSpec] = []
    seen_pairs: set[tuple[str, str]] = set()
    for edge_index, raw_edge in enumerate(edges):
        if not isinstance(raw_edge, Mapping):
            raise CurriculumValidationError("Each prerequisite edge must be a mapping.")
        missing = _EDGE_REQUIRED_FIELDS - set(raw_edge)
        if missing:
            raise CurriculumValidationError(
                f"Prerequisite edge[{edge_index}] is missing fields: {sorted(missing)}."
            )
        extra = set(raw_edge) - _EDGE_REQUIRED_FIELDS
        if extra:
            raise CurriculumValidationError(
                f"Prerequisite edge[{edge_index}] has unknown fields: {sorted(extra)}."
            )
        source = _require_text(raw_edge["from_key"], f"Edge[{edge_index}] from_key")
        target = _require_text(raw_edge["to_key"], f"Edge[{edge_index}] to_key")
        edge_type = _require_text(raw_edge["edge_type"], f"Edge[{edge_index}] edge_type")
        rationale = _require_text(raw_edge["rationale"], f"Edge[{edge_index}] rationale")
        if source not in seen_concept_keys:
            raise CurriculumValidationError(
                f"Prerequisite edge references unknown source concept: {source!r}."
            )
        if target not in seen_concept_keys:
            raise CurriculumValidationError(
                f"Prerequisite edge references unknown target concept: {target!r}."
            )
        if source == target:
            raise CurriculumValidationError(f"Self prerequisite edge is not allowed: {source!r}.")
        if edge_type not in ALLOWED_EDGE_TYPES:
            raise CurriculumValidationError(
                f"Unsupported prerequisite edge type: {edge_type!r}."
            )
        pair = (source, target)
        if pair in seen_pairs:
            raise CurriculumValidationError(
                f"Duplicate prerequisite edge: {source} -> {target}."
            )
        seen_pairs.add(pair)
        built_edges.append(
            PrerequisiteEdgeSpec(
                from_key=source,
                to_key=target,
                edge_type=edge_type,
                rationale=rationale,
            )
        )

    try:
        top_kahn_order(
            [concept.key for concept in flat_concepts],
            [(edge.from_key, edge.to_key) for edge in built_edges],
            priority={concept.key: concept.order_index for concept in flat_concepts},
        )
    except ValueError as exc:
        raise CurriculumValidationError(str(exc)) from exc

    return CurriculumCatalog(
        modules=tuple(built_modules),
        concepts=tuple(flat_concepts),
        edges=tuple(built_edges),
    )


def validate_existing_kc_mapping(
    catalog: CurriculumCatalog,
    mapping: Mapping[str, Mapping[str, str]] = EXISTING_KC_MAPPING,
) -> None:
    """Ensure every legacy Day 1-8 KC is honestly mapped into the new catalog."""
    if len(mapping) != 10:
        raise CurriculumValidationError(
            f"Existing KC mapping must cover exactly 10 legacy KCs, got {len(mapping)}."
        )
    for legacy_key, entry in mapping.items():
        concept = catalog.concepts_by_key.get(legacy_key)
        if concept is None:
            raise CurriculumValidationError(
                f"Legacy KC {legacy_key!r} is missing from the curriculum."
            )
        action = entry.get("action")
        if action not in {"REUSE", "EXPAND"}:
            raise CurriculumValidationError(
                f"Legacy KC {legacy_key!r} has invalid mapping action {action!r}."
            )
        if entry.get("legacy_name") != concept.name:
            raise CurriculumValidationError(
                f"Legacy KC {legacy_key!r} name changed from {entry.get('legacy_name')!r} "
                f"to {concept.name!r}."
            )
        if not entry.get("placement") or not entry.get("notes"):
            raise CurriculumValidationError(
                f"Legacy KC {legacy_key!r} mapping must document placement and notes."
            )


def classify_curriculum_changes(
    catalog: CurriculumCatalog,
    mapping: Mapping[str, Mapping[str, str]] = EXISTING_KC_MAPPING,
) -> list[dict[str, Any]]:
    """Return REUSE/EXPAND/ADD classification for every KC in catalog order."""
    rows: list[dict[str, Any]] = []
    for concept in catalog.concepts:
        entry = mapping.get(concept.key)
        if entry is not None:
            action = entry["action"]
            notes = entry["notes"]
        else:
            action = "ADD"
            notes = (
                f"New knowledge component in module {concept.module_key}; "
                "authored for the Day 9 curriculum."
            )
        rows.append(
            {
                "concept_key": concept.key,
                "name": concept.name,
                "action": action,
                "module_key": concept.module_key,
                "topic_key": concept.topic_key,
                "subtopic_key": concept.subtopic_key,
                "scopes": list(concept.scopes),
                "notes": notes,
            }
        )
    return rows


def catalog_to_metadata(catalog: CurriculumCatalog) -> dict[str, Any]:
    """Static curriculum metadata shared by services and API serializers."""
    return {
        "curriculum_key": CURRICULUM_KEY,
        "version": CURRICULUM_VERSION,
        "title": CURRICULUM_TITLE,
        "description": CURRICULUM_DESCRIPTION,
        "module_count": len(catalog.modules),
        "concept_count": len(catalog.concepts),
        "topic_count": sum(len(module.topics) for module in catalog.modules),
        "subtopic_count": sum(
            len(topic.subtopics)
            for module in catalog.modules
            for topic in module.topics
        ),
        "edge_count": len(catalog.edges),
        "scope_counts": catalog.scope_counts(),
        "scopes": list(SCOPES),
    }


@lru_cache(maxsize=1)
def load_curriculum() -> CurriculumCatalog:
    """Validate and freely cache the canonical DSA catalog."""
    catalog = validate_curriculum(MODULES, DSA_PREREQUISITES)
    validate_existing_kc_mapping(catalog)
    return catalog


__all__ = [
    "ALLOWED_EDGE_TYPES",
    "EXPECTED_MODULE_COUNT",
    "ConceptSpec",
    "CurriculumCatalog",
    "CurriculumValidationError",
    "ModuleSpec",
    "PrerequisiteEdgeSpec",
    "SubtopicSpec",
    "TopicSpec",
    "catalog_to_metadata",
    "classify_curriculum_changes",
    "load_curriculum",
    "validate_curriculum",
    "validate_existing_kc_mapping",
]
