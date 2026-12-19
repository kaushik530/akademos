from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from sqlalchemy.orm import Session

from app.algorithms.bkt import update_mastery
from app.models.assessment import Assessment, AssessmentQuestion, AssessmentResult
from app.models.concept import Concept
from app.models.learning import LearningSession
from app.models.progress import MasteryBreakdown, ProgressSnapshot
from app.models.resource import Resource
from app.models.roadmap import RoadmapItem
from app.models.student import Student

DSA_SUBJECTS = frozenset(
    {
        "dsa",
        "data structures and algorithms",
        "data structures & algorithms",
    }
)


def _is_dsa_subject(student: Student) -> bool:
    return (student.subject or "").strip().lower() in DSA_SUBJECTS


def _canonical_curriculum_concepts(db: Session, student: Student) -> list[Concept]:
    """Load the Day 9 canonical DSA curriculum for the learner's target scope.

    Legacy ``Student`` rows carry no saved onboarding track, so the learner's
    goal text selects Interview Ready when it mentions interviews; otherwise
    Fundamentals is used. Canonical rows are returned directly (not copied per
    learner) so there is a single curriculum source of truth.
    """
    from app.curriculum.curriculum_seed import ensure_curriculum_seeded

    ensure_curriculum_seeded(db)
    goal = (student.goal or "").lower()
    scope = "interview_ready" if "interview" in goal else "fundamentals"
    rows = (
        db.query(Concept)
        .filter(Concept.is_canonical.is_(True))
        .order_by(Concept.order_index)
        .all()
    )
    return [row for row in rows if scope in (row.scopes or [])]


def _student_concepts(db: Session, student: Student) -> list[Concept]:
    """Learner-scoped legacy concepts, or canonical DSA rows as a read-only fallback."""
    concepts = (
        db.query(Concept)
        .filter(Concept.student_id == student.id)
        .order_by(Concept.order_index, Concept.created_at)
        .all()
    )
    if concepts:
        return concepts
    if _is_dsa_subject(student):
        return _canonical_curriculum_concepts(db, student)
    return []


def _prerequisites_for(
    concept: Concept, canonical_by_key: dict[str, Concept]
) -> list[Concept]:
    """Hard prerequisites: legacy join table or canonical curriculum edges."""
    if concept.is_canonical:
        from app.curriculum.curriculum_validator import load_curriculum

        catalog = load_curriculum()
        return [
            canonical_by_key[key]
            for key in catalog.hard_prerequisites_of(concept.concept_key)
            if key in canonical_by_key
        ]
    return list(concept.prerequisites)


def slug(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value[:90] or "concept"


def status_for_mastery(mastery: float, locked: bool = False) -> str:
    if locked:
        return "locked"
    if mastery >= 80:
        return "mastered"
    if mastery < 45:
        return "weak"
    return "learning"


def extract_topics(text: str, limit: int = 24) -> list[tuple[str, str]]:
    """Extract likely concepts from headings and short definition-like lines."""
    lines = [re.sub(r"\s+", " ", x.strip()) for x in text.splitlines() if x.strip()]
    candidates: list[tuple[str, str]] = []
    seen: set[str] = set()
    for line in lines:
        clean = re.sub(r"^[#\-•*\d.)\s]+", "", line).strip()
        if not clean or len(clean) < 3 or len(clean) > 120:
            continue
        looks_like_heading = line.startswith("#") or line.isupper() or len(clean.split()) <= 8
        if not looks_like_heading:
            continue
        key = slug(clean)
        if key in seen or key in {"contents", "references", "introduction"}:
            continue
        seen.add(key)
        candidates.append((clean, " ".join(lines[max(0, lines.index(line)):max(0, lines.index(line))+3])[:500]))
        if len(candidates) >= limit:
            break
    return candidates


def build_concepts(db: Session, student: Student, resource_text: str | None = None) -> list[Concept]:
    """Return the learner's concept map.

    For DSA learners without uploaded material, the Day 9 canonical curriculum
    replaces the former generic five-stage placeholder scaffold. Concepts are
    never artificially chained so each becomes the next concept's sole
    prerequisite; canonical rows carry explicit curriculum prerequisite edges.
    """
    topics = extract_topics(resource_text or "")
    if not topics and _is_dsa_subject(student):
        return _canonical_curriculum_concepts(db, student)
    if not topics:
        # Non-DSA legacy fallback scaffold (the DSA fallback is canonical).
        base = [
            (f"{student.subject} foundations", f"Core terminology, principles, and mental models for {student.subject}."),
            (f"{student.subject} core concepts", f"The central concepts required for {student.goal or 'practical competence'} in {student.subject}."),
            (f"{student.subject} application", f"Applying {student.subject} concepts to standard problems and examples."),
            (f"{student.subject} problem solving", f"Solving unfamiliar problems using {student.subject}."),
            (f"{student.subject} project practice", f"Integrating {student.subject} knowledge into a substantial task."),
        ]
        topics = base

    concepts: list[Concept] = []
    cols = 3
    for index, (name, description) in enumerate(topics):
        key = slug(name)
        concept = db.query(Concept).filter(Concept.student_id == student.id, Concept.concept_key == key).first()
        if not concept:
            # A learner topic that matches a canonical key must not collide with
            # the canonical catalog row, so namespace legacy learner scaffolds.
            if db.query(Concept).filter(Concept.concept_key == key).first() is not None:
                key = f"learner-{student.id.hex[:8]}-{key}"
            concept = Concept(
                concept_key=key,
                student_id=student.id,
                name=name,
                mastery=0,
                status="learning" if index == 0 else "locked",
                difficulty=min(0.35 + index * 0.025, 0.9),
                x=(index % cols) * 260,
                y=(index // cols) * 170,
                description=description,
            )
            db.add(concept)
            db.flush()
        elif not concept.description:
            concept.description = description
        concepts.append(concept)
    db.commit()
    return concepts


def recompute_roadmap(db: Session, student: Student) -> list[RoadmapItem]:
    concepts = _student_concepts(db, student)
    canonical_by_key = {c.concept_key: c for c in concepts if c.is_canonical}
    prereqs_by_id = {
        c.id: _prerequisites_for(c, canonical_by_key) for c in concepts
    }
    existing = {item.concept_id: item for item in db.query(RoadmapItem).filter(RoadmapItem.student_id == student.id).all()}

    def priority(c: Concept) -> float:
        gap = 100 - c.mastery
        prereq_gap = sum(max(0, 70 - p.mastery) for p in prereqs_by_id.get(c.id, []))
        goal_bonus = 20 if student.goal and ("exam" in student.goal.lower() or "interview" in student.goal.lower()) and c.difficulty < 0.8 else 0
        return gap + prereq_gap * 0.7 + goal_bonus + c.difficulty * 10

    ranked = sorted(concepts, key=priority, reverse=True)

    if concepts and concepts[0].is_canonical:
        # Canonical rows have no legacy mastery field; keep curriculum order.
        ordered = sorted(concepts, key=lambda c: c.order_index if c.order_index is not None else 0)
    else:
        # Only concepts whose prerequisites are sufficiently learned are actionable.
        ordered = []
        for concept in ranked:
            if all(p.mastery >= 60 for p in prereqs_by_id.get(concept.id, [])) or not prereqs_by_id.get(concept.id):
                ordered.append(concept)
        for concept in ranked:
            if concept not in ordered:
                ordered.append(concept)

    keep_ids = set()
    for index, concept in enumerate(ordered):
        keep_ids.add(concept.id)
        prereqs = prereqs_by_id.get(concept.id, [])
        blocked = any(p.mastery < 60 for p in prereqs)
        if concept.mastery >= 80:
            status = "done"
        elif index == 0 and not blocked:
            status = "current"
        else:
            status = "upcoming"
        minutes = concept.estimated_minutes or max(15, round((0.75 + (concept.difficulty or 0.5)) * 35))
        item = existing.get(concept.id)
        if not item:
            item = RoadmapItem(student_id=student.id, concept_id=concept.id)
            db.add(item)
        item.title = concept.name
        item.meta = "Knowledge gap" if concept.mastery < 45 else ("Prerequisite" if prereqs else "Foundation")
        item.mastery = concept.mastery
        item.status = status
        item.time = f"{minutes} min"
        item.description = concept.description or "Build and test this concept."
        item.order_index = index

    for item in existing.values():
        if item.concept_id not in keep_ids:
            db.delete(item)
    db.commit()
    return db.query(RoadmapItem).filter(RoadmapItem.student_id == student.id).order_by(RoadmapItem.order_index).all()


def update_student_progress(db: Session, student: Student) -> None:
    concepts = _student_concepts(db, student)
    student.total_concepts = len(concepts)
    student.concepts_mastered = sum(c.mastery >= 80 for c in concepts)
    student.overall_mastery = round(sum(c.mastery for c in concepts) / len(concepts), 1) if concepts else 0
    student.study_time_planned_hours = round(student.plan_days * student.study_hours_per_day * 5 / 7, 1)

    snapshot = ProgressSnapshot(
        student_id=student.id,
        overall_mastery=student.overall_mastery,
        study_time_hours=student.study_time_hours,
        assessments=db.query(Assessment).filter(Assessment.student_id == student.id, Assessment.status == "completed").count(),
        accuracy=0,
        reviews_due=sum(c.mastery < 60 for c in concepts),
    )
    db.add(snapshot)
    db.query(MasteryBreakdown).filter(MasteryBreakdown.student_id == student.id).delete()
    for c in concepts:
        db.add(MasteryBreakdown(student_id=student.id, concept_id=c.id, name=c.name, value=c.mastery))
    db.commit()


def create_diagnostic(db: Session, student: Student) -> Assessment:
    existing = db.query(Assessment).filter(Assessment.student_id == student.id, Assessment.status == "pending").first()
    if existing:
        return existing
    concepts = _student_concepts(db, student)
    questions = []
    for index, concept in enumerate(concepts[: min(8, len(concepts))]):
        description = concept.description or f"the core idea behind {concept.name}"
        questions.append((
            f"Which statement best describes {concept.name}?",
            [description, f"A topic unrelated to {student.subject}.", "A database storage setting only.", "A scheduling preference."],
            0,
        ))
    assessment = Assessment(student_id=student.id, title="Diagnostic assessment", status="pending")
    db.add(assessment)
    db.flush()
    for index, (question, options, answer) in enumerate(questions):
        db.add(AssessmentQuestion(assessment_id=assessment.id, question=question, options=options, answer_index=answer, order_index=index))
    db.commit()
    db.refresh(assessment)
    return assessment


def submit_assessment(db: Session, assessment: Assessment, answers: list[int]) -> dict:
    if assessment.status == "completed" and assessment.result:
        return {"assessment": assessment, "result": assessment.result}
    questions = sorted(assessment.questions, key=lambda q: q.order_index)
    correct = 0
    touched: list[Concept] = []
    concepts = (
        db.query(Concept)
        .filter(
            Concept.student_id == assessment.student_id,
            Concept.is_canonical.is_(False),
        )
        .order_by(Concept.order_index, Concept.created_at)
        .all()
    )
    canonical_by_key = {
        c.concept_key: c
        for c in db.query(Concept).filter(Concept.is_canonical.is_(True)).all()
    }
    for i, question in enumerate(questions):
        is_correct = i < len(answers) and answers[i] == question.answer_index
        correct += int(is_correct)
        if i < len(concepts):
            concept = concepts[i]
            concept.mastery = round(update_mastery(concept.mastery / 100, is_correct) * 100, 1)
            prereqs = _prerequisites_for(concept, canonical_by_key)
            concept.status = status_for_mastery(concept.mastery, any(p.mastery < 45 for p in prereqs))
            touched.append(concept)
    score = round((correct / len(questions)) * 100) if questions else 0
    assessment.status = "completed"
    assessment.completed_at = datetime.now(timezone.utc)
    result = AssessmentResult(
        assessment_id=assessment.id,
        new_mastery=score,
        delta=f"{correct} / {len(questions)} correct",
        summary="Mastery estimates were updated from the diagnostic answers and the learning path was recalculated.",
    )
    db.add(result)
    db.commit()
    student = db.query(Student).filter(Student.id == assessment.student_id).first()
    update_student_progress(db, student)
    recompute_roadmap(db, student)
    db.refresh(assessment)
    return {"assessment": assessment, "result": result}
