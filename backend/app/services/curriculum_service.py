"""Read-side service for the canonical Day 9 DSA curriculum.

Catalog endpoints are served from the seeded PostgreSQL tables (and validated
on load), never from learner progress. The progress endpoint combines the
canonical curriculum with the authenticated learner's existing ``bkt_state``
evidence only; it never writes mastery and never exposes raw probabilities.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.curriculum.adaptive import build_progress_payload, normalize_scope
from app.curriculum.curriculum_seed import curriculum_is_current, seed_curriculum
from app.curriculum.curriculum_validator import (
    ConceptSpec,
    CurriculumCatalog,
    load_curriculum,
    validate_curriculum,
)
from app.curriculum.dsa_curriculum import (
    CURRICULUM_DESCRIPTION,
    CURRICULUM_KEY,
    CURRICULUM_TITLE,
    CURRICULUM_VERSION,
    PROFICIENCY_BY_LEVEL,
    PROFICIENCY_LEVELS,
    SCOPE_METADATA,
    SCOPES,
)
from app.models.bkt import BKTState
from app.models.concept import Concept
from app.models.curriculum import (
    CurriculumModule,
    CurriculumPrerequisite,
    CurriculumSubtopic,
    CurriculumTopic,
)
from app.models.learner_preferences import LearnerPreferences
from app.models.user import User

DEFAULT_SCOPE = "interview_ready"


class CurriculumNotFoundError(LookupError):
    """Raised when a module or concept key is unknown (or outside a scope)."""


def _depth_label(depth: int | None) -> str | None:
    if depth is None:
        return None
    level = PROFICIENCY_BY_LEVEL[depth]
    return f"L{depth} {level['name']}"


def load_catalog_from_db(db: Session) -> CurriculumCatalog:
    """Load and re-validate the canonical curriculum stored in PostgreSQL.

    If the database has not been seeded yet (or is incomplete), the catalog is
    seeded idempotently first. The returned catalog is reconstructed from the
    persisted rows so API responses reflect the database contents.
    """
    canonical = load_curriculum()
    if not curriculum_is_current(db, canonical):
        seed_curriculum(db, canonical)

    modules = (
        db.query(CurriculumModule)
        .order_by(CurriculumModule.order_index, CurriculumModule.id)
        .all()
    )
    topics = (
        db.query(CurriculumTopic)
        .order_by(CurriculumTopic.order_index, CurriculumTopic.id)
        .all()
    )
    subtopics = (
        db.query(CurriculumSubtopic)
        .order_by(CurriculumSubtopic.order_index, CurriculumSubtopic.id)
        .all()
    )
    concepts = (
        db.query(Concept)
        .filter(Concept.is_canonical.is_(True))
        .order_by(Concept.order_index, Concept.id)
        .all()
    )
    edges = db.query(CurriculumPrerequisite).order_by(CurriculumPrerequisite.id).all()

    topics_by_module: dict[str, list[CurriculumTopic]] = {}
    for topic in topics:
        topics_by_module.setdefault(topic.module_key, []).append(topic)
    subtopics_by_topic: dict[str, list[CurriculumSubtopic]] = {}
    for subtopic in subtopics:
        subtopics_by_topic.setdefault(subtopic.topic_key, []).append(subtopic)
    concepts_by_subtopic: dict[str, list[Concept]] = {}
    for concept in concepts:
        if concept.subtopic_key is None:
            raise ValueError(
                f"Canonical concept {concept.concept_key!r} is missing its subtopic_key."
            )
        concepts_by_subtopic.setdefault(concept.subtopic_key, []).append(concept)

    raw_modules: list[dict[str, Any]] = []
    for module in modules:
        raw_topics: list[dict[str, Any]] = []
        for topic in sorted(
            topics_by_module.get(module.key, []),
            key=lambda row: (row.order_index, row.id),
        ):
            raw_subtopics: list[dict[str, Any]] = []
            for subtopic in sorted(
                subtopics_by_topic.get(topic.key, []),
                key=lambda row: (row.order_index, row.id),
            ):
                raw_concepts: list[dict[str, Any]] = []
                for concept in sorted(
                    concepts_by_subtopic.get(subtopic.key, []),
                    key=lambda row: (row.order_index, row.id),
                ):
                    raw_concepts.append(
                        {
                            "key": concept.concept_key,
                            "name": concept.name,
                            "description": concept.description or "",
                            "objectives": list(concept.objectives or []),
                            "domain": concept.domain or "",
                            "difficulty": concept.difficulty,
                            "estimated_minutes": concept.estimated_minutes,
                            "fundamentals_depth": concept.fundamentals_depth,
                            "interview_ready_depth": concept.interview_ready_depth,
                        }
                    )
                raw_subtopics.append(
                    {
                        "key": subtopic.key,
                        "name": subtopic.name,
                        "description": subtopic.description,
                        "concepts": raw_concepts,
                    }
                )
            raw_topics.append(
                {
                    "key": topic.key,
                    "name": topic.name,
                    "description": topic.description,
                    "subtopics": raw_subtopics,
                }
            )
        raw_modules.append(
            {
                "key": module.key,
                "name": module.name,
                "description": module.description,
                "topics": raw_topics,
            }
        )

    raw_edges = [
        {
            "from_key": edge.from_concept_key,
            "to_key": edge.to_concept_key,
            "edge_type": edge.edge_type,
            "rationale": edge.rationale,
        }
        for edge in edges
    ]
    return validate_curriculum(raw_modules, raw_edges)


def _validate_scope_argument(scope: str | None) -> str | None:
    if scope is None:
        return None
    return normalize_scope(scope)


def _all_module_concepts(module) -> list[ConceptSpec]:
    return [
        concept
        for topic in module.topics
        for subtopic in topic.subtopics
        for concept in subtopic.concepts
    ]


def _module_summary(
    module,
    scope: str | None = None,
) -> dict[str, Any]:
    all_concepts = _all_module_concepts(module)
    selected = [
        concept for concept in all_concepts if scope is None or scope in concept.scopes
    ]
    topic_count = sum(
        1
        for topic in module.topics
        if any(
            scope is None or scope in concept.scopes
            for subtopic in topic.subtopics
            for concept in subtopic.concepts
        )
    )
    subtopic_count = sum(
        1
        for topic in module.topics
        for subtopic in topic.subtopics
        if any(scope is None or scope in concept.scopes for concept in subtopic.concepts)
    )
    return {
        "key": module.key,
        "name": module.name,
        "description": module.description,
        "order_index": module.order_index,
        "topic_count": topic_count,
        "subtopic_count": subtopic_count,
        "concept_count": len(selected),
        "fundamentals_concept_count": sum(
            1 for concept in all_concepts if "fundamentals" in concept.scopes
        ),
        "interview_ready_concept_count": sum(
            1 for concept in all_concepts if "interview_ready" in concept.scopes
        ),
        "estimated_minutes": sum(
            concept.estimated_minutes for concept in selected
        ),
        "scopes": [
            candidate
            for candidate in SCOPES
            if any(candidate in concept.scopes for concept in all_concepts)
        ],
    }


def _concept_prerequisites(
    catalog: CurriculumCatalog, concept_key: str
) -> list[dict[str, Any]]:
    rows = []
    edges = sorted(
        catalog.prerequisites_of(concept_key),
        key=lambda edge: (
            0 if edge.edge_type == "hard" else 1,
            catalog.concepts_by_key[edge.from_key].order_index,
        ),
    )
    for edge in edges:
        prerequisite = catalog.concepts_by_key[edge.from_key]
        rows.append(
            {
                "prerequisite_key": prerequisite.key,
                "name": prerequisite.name,
                "edge_type": edge.edge_type,
                "rationale": edge.rationale,
                "module_key": prerequisite.module_key,
                "module_name": catalog.modules_by_key[prerequisite.module_key].name,
                "order_index": prerequisite.order_index,
            }
        )
    return rows


def _concept_dependents(
    catalog: CurriculumCatalog, concept_key: str
) -> list[dict[str, Any]]:
    rows = []
    edges = sorted(
        catalog.dependents_of(concept_key),
        key=lambda edge: (
            0 if edge.edge_type == "hard" else 1,
            catalog.concepts_by_key[edge.to_key].order_index,
        ),
    )
    for edge in edges:
        dependent = catalog.concepts_by_key[edge.to_key]
        rows.append(
            {
                "concept_key": dependent.key,
                "name": dependent.name,
                "edge_type": edge.edge_type,
                "rationale": edge.rationale,
                "module_key": dependent.module_key,
                "module_name": catalog.modules_by_key[dependent.module_key].name,
                "order_index": dependent.order_index,
            }
        )
    return rows


def _concept_catalog_item(
    catalog: CurriculumCatalog, concept: ConceptSpec
) -> dict[str, Any]:
    return {
        "key": concept.key,
        "name": concept.name,
        "description": concept.description,
        "objectives": list(concept.objectives),
        "domain": concept.domain,
        "difficulty": concept.difficulty,
        "estimated_minutes": concept.estimated_minutes,
        "fundamentals_depth": concept.fundamentals_depth,
        "interview_ready_depth": concept.interview_ready_depth,
        "fundamentals_target_label": _depth_label(concept.fundamentals_depth),
        "interview_ready_target_label": _depth_label(concept.interview_ready_depth),
        "scopes": list(concept.scopes),
        "module_key": concept.module_key,
        "topic_key": concept.topic_key,
        "subtopic_key": concept.subtopic_key,
        "order_index": concept.order_index,
        "prerequisites": _concept_prerequisites(catalog, concept.key),
    }


def get_overview(db: Session, scope: str | None = None) -> dict[str, Any]:
    """Curriculum metadata plus high-level module summaries (catalog only)."""
    resolved_scope = _validate_scope_argument(scope)
    catalog = load_catalog_from_db(db)
    included = [
        concept
        for concept in catalog.concepts
        if resolved_scope is None or resolved_scope in concept.scopes
    ]
    included_keys = {concept.key for concept in included}

    module_summaries = []
    for module in catalog.modules:
        summary = _module_summary(module, resolved_scope)
        if resolved_scope is not None and summary["concept_count"] == 0:
            continue
        module_summaries.append(summary)

    scope_infos = [
        {
            **SCOPE_METADATA[scope_key],
            "concept_count": sum(
                1 for concept in catalog.concepts if scope_key in concept.scopes
            ),
        }
        for scope_key in SCOPES
    ]
    return {
        "curriculum_key": CURRICULUM_KEY,
        "version": CURRICULUM_VERSION,
        "title": CURRICULUM_TITLE,
        "description": CURRICULUM_DESCRIPTION,
        "scope": resolved_scope,
        "module_count": len(module_summaries),
        "topic_count": sum(row["topic_count"] for row in module_summaries),
        "subtopic_count": sum(row["subtopic_count"] for row in module_summaries),
        "concept_count": len(included),
        "edge_count": sum(
            1
            for edge in catalog.edges
            if edge.from_key in included_keys and edge.to_key in included_keys
        ),
        "scopes": scope_infos,
        "proficiency_levels": [dict(level) for level in PROFICIENCY_LEVELS],
        "modules": module_summaries,
    }


def list_modules(db: Session, scope: str | None = None) -> dict[str, Any]:
    """List curriculum modules with summary counts."""
    resolved_scope = _validate_scope_argument(scope)
    catalog = load_catalog_from_db(db)
    module_summaries = []
    for module in catalog.modules:
        summary = _module_summary(module, resolved_scope)
        if resolved_scope is not None and summary["concept_count"] == 0:
            continue
        module_summaries.append(summary)
    return {
        "curriculum_key": CURRICULUM_KEY,
        "version": CURRICULUM_VERSION,
        "scope": resolved_scope,
        "module_count": len(module_summaries),
        "concept_count": sum(row["concept_count"] for row in module_summaries),
        "modules": module_summaries,
    }


def get_module(
    db: Session, module_key: str, scope: str | None = None
) -> dict[str, Any]:
    """Return one module with its full topic -> subtopic -> concept hierarchy."""
    resolved_scope = _validate_scope_argument(scope)
    catalog = load_catalog_from_db(db)
    module = catalog.modules_by_key.get(module_key)
    if module is None:
        raise CurriculumNotFoundError(f"Unknown curriculum module: {module_key!r}.")

    topics_payload: list[dict[str, Any]] = []
    total_concepts = 0
    total_minutes = 0
    for topic in module.topics:
        subtopics_payload: list[dict[str, Any]] = []
        for subtopic in topic.subtopics:
            concepts = [
                concept
                for concept in subtopic.concepts
                if resolved_scope is None or resolved_scope in concept.scopes
            ]
            if not concepts:
                continue
            total_concepts += len(concepts)
            total_minutes += sum(concept.estimated_minutes for concept in concepts)
            subtopics_payload.append(
                {
                    "key": subtopic.key,
                    "name": subtopic.name,
                    "description": subtopic.description,
                    "order_index": subtopic.order_index,
                    "concepts": [
                        _concept_catalog_item(catalog, concept)
                        for concept in concepts
                    ],
                }
            )
        if not subtopics_payload:
            continue
        topics_payload.append(
            {
                "key": topic.key,
                "name": topic.name,
                "description": topic.description,
                "order_index": topic.order_index,
                "subtopics": subtopics_payload,
            }
        )

    if not topics_payload:
        scope_note = (
            f" in the {resolved_scope!r} scope" if resolved_scope is not None else ""
        )
        raise CurriculumNotFoundError(
            f"Curriculum module {module_key!r} has no concepts{scope_note}."
        )

    all_concepts = _all_module_concepts(module)
    return {
        "key": module.key,
        "name": module.name,
        "description": module.description,
        "order_index": module.order_index,
        "domain": "dsa",
        "topic_count": len(topics_payload),
        "subtopic_count": sum(len(topic["subtopics"]) for topic in topics_payload),
        "concept_count": total_concepts,
        "estimated_minutes": total_minutes,
        "scopes": [
            candidate
            for candidate in SCOPES
            if any(candidate in concept.scopes for concept in all_concepts)
        ],
        "topics": topics_payload,
    }


def get_concept(
    db: Session, concept_key: str, scope: str | None = None
) -> dict[str, Any]:
    """Return full catalog detail for one knowledge component."""
    resolved_scope = _validate_scope_argument(scope)
    catalog = load_catalog_from_db(db)
    concept = catalog.concepts_by_key.get(concept_key)
    if concept is None:
        raise CurriculumNotFoundError(f"Unknown concept: {concept_key!r}.")
    if resolved_scope is not None and resolved_scope not in concept.scopes:
        raise CurriculumNotFoundError(
            f"Concept {concept_key!r} is not part of the {resolved_scope!r} scope."
        )

    module = catalog.modules_by_key[concept.module_key]
    topic_name = ""
    subtopic_name = ""
    for topic in module.topics:
        if topic.key == concept.topic_key:
            topic_name = topic.name
            for subtopic in topic.subtopics:
                if subtopic.key == concept.subtopic_key:
                    subtopic_name = subtopic.name
                    break
            break

    return {
        "key": concept.key,
        "name": concept.name,
        "description": concept.description,
        "objectives": list(concept.objectives),
        "domain": concept.domain,
        "difficulty": concept.difficulty,
        "estimated_minutes": concept.estimated_minutes,
        "fundamentals_depth": concept.fundamentals_depth,
        "interview_ready_depth": concept.interview_ready_depth,
        "fundamentals_target_label": _depth_label(concept.fundamentals_depth),
        "interview_ready_target_label": _depth_label(concept.interview_ready_depth),
        "scopes": list(concept.scopes),
        "module_key": module.key,
        "module_name": module.name,
        "topic_key": concept.topic_key,
        "topic_name": topic_name,
        "subtopic_key": concept.subtopic_key,
        "subtopic_name": subtopic_name,
        "order_index": concept.order_index,
        "prerequisites": _concept_prerequisites(catalog, concept.key),
        "dependents": _concept_dependents(catalog, concept.key),
    }


def get_graph(db: Session, scope: str | None = None) -> dict[str, Any]:
    """Return the prerequisite graph (nodes + real typed edges)."""
    resolved_scope = _validate_scope_argument(scope)
    catalog = load_catalog_from_db(db)
    included = [
        concept
        for concept in catalog.concepts
        if resolved_scope is None or resolved_scope in concept.scopes
    ]
    included_keys = {concept.key for concept in included}
    order = {concept.key: concept.order_index for concept in included}

    nodes = [
        {
            "key": concept.key,
            "name": concept.name,
            "description": concept.description,
            "module_key": concept.module_key,
            "module_name": catalog.modules_by_key[concept.module_key].name,
            "topic_key": concept.topic_key,
            "subtopic_key": concept.subtopic_key,
            "difficulty": concept.difficulty,
            "estimated_minutes": concept.estimated_minutes,
            "scopes": list(concept.scopes),
            "fundamentals_depth": concept.fundamentals_depth,
            "interview_ready_depth": concept.interview_ready_depth,
            "order_index": concept.order_index,
        }
        for concept in included
    ]
    included_edges = sorted(
        (
            edge
            for edge in catalog.edges
            if edge.from_key in included_keys and edge.to_key in included_keys
        ),
        key=lambda edge: (order[edge.from_key], order[edge.to_key]),
    )
    edges = [
        {
            "from_key": edge.from_key,
            "to_key": edge.to_key,
            "edge_type": edge.edge_type,
            "rationale": edge.rationale,
        }
        for edge in included_edges
    ]
    return {
        "curriculum_key": CURRICULUM_KEY,
        "version": CURRICULUM_VERSION,
        "scope": resolved_scope,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def resolve_scope(
    db: Session, user: User, scope: str | None
) -> tuple[str, str]:
    """Resolve the effective scope and record where it came from."""
    if scope is not None:
        return normalize_scope(scope), "query"
    preferences = (
        db.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user.id)
        .one_or_none()
    )
    if preferences is not None and preferences.desired_depth in SCOPES:
        return preferences.desired_depth, "preferences"
    return DEFAULT_SCOPE, "default"


def get_progress(
    db: Session, user: User, scope: str | None = None
) -> dict[str, Any]:
    """Combine the canonical curriculum with the learner's existing BKT state."""
    catalog = load_catalog_from_db(db)
    resolved_scope, scope_source = resolve_scope(db, user, scope)
    states = (
        db.query(BKTState).filter(BKTState.user_id == user.id).all()
    )
    evidence = {
        state.kc_id: {
            "p_known": state.p_known,
            "total_answers": state.total_answers,
            "correct_answers": state.correct_answers,
            "wrong_answers": state.wrong_answers,
        }
        for state in states
    }
    return build_progress_payload(
        catalog,
        resolved_scope,
        evidence,
        scope_source=scope_source,
    )


def next_eligible_concept(
    db: Session, user: User, scope: str | None = None
) -> dict[str, Any] | None:
    """Return the adaptive engine's next eligible concept for the learner."""
    return get_progress(db, user, scope=scope)["next_concept"]


__all__ = [
    "CurriculumNotFoundError",
    "DEFAULT_SCOPE",
    "get_concept",
    "get_graph",
    "get_module",
    "get_overview",
    "get_progress",
    "list_modules",
    "load_catalog_from_db",
    "next_eligible_concept",
    "resolve_scope",
]
