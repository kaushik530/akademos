"""Idempotent database seeding for the canonical Day 9 curriculum.

Seeding upserts the validated catalog into PostgreSQL. It never touches
``users``, ``learner_preferences``, ``responses``, ``bkt_state`` or
``bkt_trace`` and never resets learner mastery. Existing legacy
learner-scoped ``Concept`` rows are preserved: if a legacy row shares a
``concept_key`` with a canonical KC, that row is adopted in place (same id,
student_id, mastery and status) and enriched with curriculum metadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.curriculum.curriculum_validator import (
    CurriculumCatalog,
    load_curriculum,
)
from app.models.concept import Concept
from app.models.curriculum import (
    CurriculumModule,
    CurriculumPrerequisite,
    CurriculumSubtopic,
    CurriculumTopic,
)


@dataclass
class SeedReport:
    modules: int = 0
    topics: int = 0
    subtopics: int = 0
    concepts: int = 0
    prerequisites: int = 0
    created: dict[str, int] = field(
        default_factory=lambda: {
            "modules": 0,
            "topics": 0,
            "subtopics": 0,
            "concepts": 0,
            "prerequisites": 0,
        }
    )
    updated: dict[str, int] = field(
        default_factory=lambda: {
            "modules": 0,
            "topics": 0,
            "subtopics": 0,
            "concepts": 0,
            "prerequisites": 0,
        }
    )
    adopted_legacy_concepts: list[str] = field(default_factory=list)


def _assign_if_changed(obj, field_name: str, value) -> bool:
    if getattr(obj, field_name) != value:
        setattr(obj, field_name, value)
        return True
    return False


def _layout_position(module_index: int, concept_index_in_module: int) -> tuple[int, int]:
    """Deterministic module-clustered coordinates for legacy graph rendering."""
    column = module_index % 4
    row = module_index // 4
    return (column * 380 + (concept_index_in_module % 2) * 170, row * 760 + (concept_index_in_module // 2) * 130)


def seed_curriculum(
    db: Session,
    catalog: CurriculumCatalog | None = None,
) -> SeedReport:
    """Upsert the full canonical curriculum atomically; safe to re-run."""
    resolved = catalog if catalog is not None else load_curriculum()
    report = SeedReport()

    modules = {row.key: row for row in db.query(CurriculumModule).all()}
    topics = {row.key: row for row in db.query(CurriculumTopic).all()}
    subtopics = {row.key: row for row in db.query(CurriculumSubtopic).all()}
    concepts = {row.concept_key: row for row in db.query(Concept).all()}
    edges = {
        (row.from_concept_key, row.to_concept_key): row
        for row in db.query(CurriculumPrerequisite).all()
    }

    for module_index, module_spec in enumerate(resolved.modules):
        row = modules.get(module_spec.key)
        if row is None:
            row = CurriculumModule(
                key=module_spec.key,
                name=module_spec.name,
                description=module_spec.description,
                order_index=module_index,
                domain="dsa",
            )
            db.add(row)
            modules[module_spec.key] = row
            report.created["modules"] += 1
        else:
            changed = False
            changed |= _assign_if_changed(row, "name", module_spec.name)
            changed |= _assign_if_changed(row, "description", module_spec.description)
            changed |= _assign_if_changed(row, "order_index", module_index)
            changed |= _assign_if_changed(row, "domain", "dsa")
            if changed:
                report.updated["modules"] += 1
    db.flush()

    for module_spec in resolved.modules:
        for topic_index, topic_spec in enumerate(module_spec.topics):
            row = topics.get(topic_spec.key)
            if row is None:
                row = CurriculumTopic(
                    key=topic_spec.key,
                    name=topic_spec.name,
                    description=topic_spec.description,
                    order_index=topic_index,
                    module_key=module_spec.key,
                )
                db.add(row)
                topics[topic_spec.key] = row
                report.created["topics"] += 1
            else:
                changed = False
                changed |= _assign_if_changed(row, "name", topic_spec.name)
                changed |= _assign_if_changed(row, "description", topic_spec.description)
                changed |= _assign_if_changed(row, "order_index", topic_index)
                changed |= _assign_if_changed(row, "module_key", module_spec.key)
                if changed:
                    report.updated["topics"] += 1
    db.flush()

    for module_spec in resolved.modules:
        for topic_spec in module_spec.topics:
            for subtopic_index, subtopic_spec in enumerate(topic_spec.subtopics):
                row = subtopics.get(subtopic_spec.key)
                if row is None:
                    row = CurriculumSubtopic(
                        key=subtopic_spec.key,
                        name=subtopic_spec.name,
                        description=subtopic_spec.description,
                        order_index=subtopic_index,
                        module_key=module_spec.key,
                        topic_key=topic_spec.key,
                    )
                    db.add(row)
                    subtopics[subtopic_spec.key] = row
                    report.created["subtopics"] += 1
                else:
                    changed = False
                    changed |= _assign_if_changed(row, "name", subtopic_spec.name)
                    changed |= _assign_if_changed(row, "description", subtopic_spec.description)
                    changed |= _assign_if_changed(row, "order_index", subtopic_index)
                    changed |= _assign_if_changed(row, "module_key", module_spec.key)
                    changed |= _assign_if_changed(row, "topic_key", topic_spec.key)
                    if changed:
                        report.updated["subtopics"] += 1
    db.flush()

    for module_index, module_spec in enumerate(resolved.modules):
        concept_index = 0
        for topic_spec in module_spec.topics:
            for subtopic_spec in topic_spec.subtopics:
                for concept_spec in subtopic_spec.concepts:
                    x, y = _layout_position(module_index, concept_index)
                    concept_index += 1
                    scopes = list(concept_spec.scopes)
                    row = concepts.get(concept_spec.key)
                    if row is None:
                        row = Concept(
                            concept_key=concept_spec.key,
                            student_id=None,
                            name=concept_spec.name,
                            mastery=0.0,
                            status="locked",
                            difficulty=concept_spec.difficulty,
                            x=x,
                            y=y,
                            description=concept_spec.description,
                            is_canonical=True,
                            module_key=module_spec.key,
                            topic_key=topic_spec.key,
                            subtopic_key=subtopic_spec.key,
                            domain=concept_spec.domain,
                            objectives=list(concept_spec.objectives),
                            estimated_minutes=concept_spec.estimated_minutes,
                            fundamentals_depth=concept_spec.fundamentals_depth,
                            interview_ready_depth=concept_spec.interview_ready_depth,
                            scopes=scopes,
                            order_index=concept_spec.order_index,
                        )
                        db.add(row)
                        concepts[concept_spec.key] = row
                        report.created["concepts"] += 1
                    else:
                        if not row.is_canonical:
                            report.adopted_legacy_concepts.append(concept_spec.key)
                        # Deliberately never write mastery/status/student_id here:
                        # existing learner state and IDs are preserved.
                        _assign_if_changed(row, "is_canonical", True)
                        _assign_if_changed(row, "name", concept_spec.name)
                        _assign_if_changed(row, "description", concept_spec.description)
                        _assign_if_changed(row, "difficulty", concept_spec.difficulty)
                        _assign_if_changed(row, "x", x)
                        _assign_if_changed(row, "y", y)
                        _assign_if_changed(row, "module_key", module_spec.key)
                        _assign_if_changed(row, "topic_key", topic_spec.key)
                        _assign_if_changed(row, "subtopic_key", subtopic_spec.key)
                        _assign_if_changed(row, "domain", concept_spec.domain)
                        _assign_if_changed(row, "objectives", list(concept_spec.objectives))
                        _assign_if_changed(row, "estimated_minutes", concept_spec.estimated_minutes)
                        _assign_if_changed(row, "fundamentals_depth", concept_spec.fundamentals_depth)
                        _assign_if_changed(row, "interview_ready_depth", concept_spec.interview_ready_depth)
                        _assign_if_changed(row, "scopes", scopes)
                        _assign_if_changed(row, "order_index", concept_spec.order_index)
                        report.updated["concepts"] += 1 if row in db.dirty else 0
    db.flush()

    expected_pairs: set[tuple[str, str]] = set()
    for edge_spec in resolved.edges:
        pair = (edge_spec.from_key, edge_spec.to_key)
        expected_pairs.add(pair)
        row = edges.get(pair)
        if row is None:
            row = CurriculumPrerequisite(
                from_concept_key=edge_spec.from_key,
                to_concept_key=edge_spec.to_key,
                edge_type=edge_spec.edge_type,
                rationale=edge_spec.rationale,
            )
            db.add(row)
            edges[pair] = row
            report.created["prerequisites"] += 1
        else:
            changed = False
            changed |= _assign_if_changed(row, "edge_type", edge_spec.edge_type)
            changed |= _assign_if_changed(row, "rationale", edge_spec.rationale)
            if changed:
                report.updated["prerequisites"] += 1

    for pair, row in edges.items():
        if pair not in expected_pairs:
            db.delete(row)

    db.commit()

    report.modules = len(resolved.modules)
    report.topics = sum(len(module.topics) for module in resolved.modules)
    report.subtopics = sum(
        len(topic.subtopics) for module in resolved.modules for topic in module.topics
    )
    report.concepts = len(resolved.concepts)
    report.prerequisites = len(resolved.edges)
    return report


def curriculum_is_current(db: Session, catalog: CurriculumCatalog | None = None) -> bool:
    """Cheap completeness check used at startup to avoid redundant upserts."""
    resolved = catalog if catalog is not None else load_curriculum()
    module_count = db.query(CurriculumModule).count()
    topic_count = db.query(CurriculumTopic).count()
    subtopic_count = db.query(CurriculumSubtopic).count()
    concept_count = (
        db.query(Concept).filter(Concept.is_canonical.is_(True)).count()
    )
    edge_count = db.query(CurriculumPrerequisite).count()
    expected_topics = sum(len(module.topics) for module in resolved.modules)
    expected_subtopics = sum(
        len(topic.subtopics) for module in resolved.modules for topic in module.topics
    )
    return (
        module_count == len(resolved.modules)
        and topic_count == expected_topics
        and subtopic_count == expected_subtopics
        and concept_count == len(resolved.concepts)
        and edge_count == len(resolved.edges)
    )


def ensure_curriculum_seeded(db: Session) -> SeedReport | None:
    """Seed the catalog if the database does not yet contain the full catalog."""
    catalog = load_curriculum()
    if curriculum_is_current(db, catalog):
        return None
    return seed_curriculum(db, catalog)


__all__ = [
    "SeedReport",
    "curriculum_is_current",
    "ensure_curriculum_seeded",
    "seed_curriculum",
]
