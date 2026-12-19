"""Tests for canonical curriculum integration in the legacy adaptive service.

The legacy ``app.api.routes`` router is unmounted for security, but its service
functions remain part of the codebase. For DSA learners without uploaded
material they must use the Day 9 canonical curriculum instead of the former
generic five-stage placeholder scaffold, without duplicating curriculum rows or
mutating canonical mastery values.
"""

from __future__ import annotations

import uuid

from app.models import (
    Assessment,
    AssessmentQuestion,
    AssessmentResult,
    Concept,
    MasteryBreakdown,
    ProgressSnapshot,
    RoadmapItem,
    Student,
)
from app.services.adaptive_service import (
    build_concepts,
    create_diagnostic,
    recompute_roadmap,
    submit_assessment,
    update_student_progress,
)


def _make_student(db, *, subject: str, goal: str) -> Student:
    student = Student(
        id=uuid.uuid4(),
        name=f"Legacy {subject} Learner",
        subject=subject,
        goal=goal,
    )
    db.add(student)
    db.commit()
    return student


def _cleanup(db, student_ids: list[uuid.UUID]) -> None:
    db.rollback()
    for student_id in student_ids:
        assessment_ids = [
            row[0]
            for row in db.query(Assessment.id)
            .filter(Assessment.student_id == student_id)
            .all()
        ]
        if assessment_ids:
            db.query(AssessmentResult).filter(
                AssessmentResult.assessment_id.in_(assessment_ids)
            ).delete(synchronize_session=False)
            db.query(AssessmentQuestion).filter(
                AssessmentQuestion.assessment_id.in_(assessment_ids)
            ).delete(synchronize_session=False)
            db.query(Assessment).filter(
                Assessment.id.in_(assessment_ids)
            ).delete(synchronize_session=False)
        db.query(RoadmapItem).filter(RoadmapItem.student_id == student_id).delete(
            synchronize_session=False
        )
        db.query(MasteryBreakdown).filter(
            MasteryBreakdown.student_id == student_id
        ).delete(synchronize_session=False)
        db.query(ProgressSnapshot).filter(
            ProgressSnapshot.student_id == student_id
        ).delete(synchronize_session=False)
        db.query(Concept).filter(Concept.student_id == student_id).delete(
            synchronize_session=False
        )
        db.query(Student).filter(Student.id == student_id).delete(
            synchronize_session=False
        )
    db.commit()


def test_dsa_learner_uses_canonical_curriculum_instead_of_generic_fallback(
    client, db_session
):
    student_ids: list[uuid.UUID] = []
    try:
        fundamentals_student = _make_student(
            db_session, subject="DSA", goal="Master data structures and algorithms"
        )
        interview_student = _make_student(
            db_session, subject="Data Structures and Algorithms", goal="Interview prep"
        )
        student_ids = [fundamentals_student.id, interview_student.id]

        canonical_before = (
            db_session.query(Concept).filter(Concept.is_canonical.is_(True)).count()
        )

        fundamentals = build_concepts(db_session, fundamentals_student)
        assert len(fundamentals) == 57
        assert all(concept.is_canonical for concept in fundamentals)
        assert all(concept.student_id is None for concept in fundamentals)
        names = {concept.name for concept in fundamentals}
        assert "DSA foundations" not in names
        assert "DSA problem solving" not in names
        assert {"Arrays", "Recursion", "Heaps", "Graphs / BFS and DFS"} <= names
        assert not {"DIJK", "DP", "GRAPH_MST", "TREE_LCA"} & {
            concept.concept_key for concept in fundamentals
        }
        order = [concept.order_index for concept in fundamentals]
        assert order == sorted(order)
        assert fundamentals[0].concept_key == "BIGO"

        interview = build_concepts(db_session, interview_student)
        assert len(interview) == 61
        assert all(concept.is_canonical for concept in interview)
        interview_keys = {concept.concept_key for concept in interview}
        assert {"DIJK", "DP", "GRAPH_MST", "TREE_LCA"} <= interview_keys
        assert {"ARR", "STKQ", "GRAPH", "MEMO"} <= interview_keys
        assert [concept.order_index for concept in interview] == sorted(
            concept.order_index for concept in interview
        )

        # Calling build_concepts again is read-only: no per-learner copies or
        # duplicate curriculum rows are created.
        assert build_concepts(db_session, interview_student)[0].id == interview[0].id
        canonical_after = (
            db_session.query(Concept).filter(Concept.is_canonical.is_(True)).count()
        )
        assert canonical_after == canonical_before == 61
        assert (
            db_session.query(Concept)
            .filter(Concept.student_id == interview_student.id)
            .count()
            == 0
        )
        assert (
            db_session.query(Concept)
            .filter(Concept.student_id == fundamentals_student.id)
            .count()
            == 0
        )

        # Roadmap items point at the canonical rows, use real curriculum
        # durations, and keep prerequisites explicit instead of chaining all
        # 61 concepts as the next one's prerequisite.
        roadmap = recompute_roadmap(db_session, interview_student)
        assert len(roadmap) == 61
        assert {item.concept_id for item in roadmap} == {
            concept.id for concept in interview
        }
        assert roadmap[0].title == "Big-O / Time Complexity"
        assert roadmap[0].status == "current"
        assert roadmap[0].time == "30 min"
        assert all(item.status in {"current", "upcoming", "done"} for item in roadmap)
        assert sum(1 for item in roadmap if item.status == "current") == 1
        assert sum(1 for item in roadmap if item.status == "upcoming") == 60
        arr_item = next(item for item in roadmap if item.title == "Arrays")
        assert arr_item.time == "25 min"
        assert arr_item.description
        for student in (fundamentals_student, interview_student):
            assert (
                db_session.query(Concept)
                .filter(Concept.student_id == student.id)
                .count()
                == 0
            )
    finally:
        _cleanup(db_session, student_ids)


def test_diagnostic_and_progress_never_mutate_canonical_concept_rows(
    client, db_session
):
    student_ids: list[uuid.UUID] = []
    try:
        student = _make_student(
            db_session, subject="dsa", goal="Learn DSA fundamentals"
        )
        student_ids = [student.id]

        concepts = build_concepts(db_session, student)
        snapshot_rows = [
            (
                concept.id,
                concept.concept_key,
                concept.mastery,
                concept.status,
                concept.name,
                concept.description,
                concept.is_canonical,
            )
            for concept in db_session.query(Concept)
            .filter(Concept.is_canonical.is_(True))
            .order_by(Concept.order_index)
            .all()
        ]

        assessment = create_diagnostic(db_session, student)
        assert assessment.status == "pending"
        questions = sorted(assessment.questions, key=lambda q: q.order_index)
        assert len(questions) == 8
        first_eight = sorted(concepts, key=lambda c: c.order_index)[:8]
        for question, concept in zip(questions, first_eight):
            assert concept.name in question.question
            assert question.options[question.answer_index] == concept.description

        # Re-requesting the diagnostic while pending returns the same one.
        assert create_diagnostic(db_session, student).id == assessment.id

        answers = [question.answer_index for question in questions]
        result = submit_assessment(db_session, assessment, answers)
        assert result["assessment"].status == "completed"
        assert result["result"].new_mastery == 100
        # Diagnostic questions came from canonical KCs, but the legacy grading
        # path must not write mastery onto canonical curriculum rows.
        assert result["assessment"].concept_id is None

        db_session.expire_all()
        after_rows = [
            (
                concept.id,
                concept.concept_key,
                concept.mastery,
                concept.status,
                concept.name,
                concept.description,
                concept.is_canonical,
            )
            for concept in db_session.query(Concept)
            .filter(Concept.is_canonical.is_(True))
            .order_by(Concept.order_index)
            .all()
        ]
        assert after_rows == snapshot_rows
        assert (
            db_session.query(Concept)
            .filter(Concept.student_id == student.id)
            .count()
            == 0
        )

        # Progress snapshots/breakdowns can still be written from canonical
        # reads; canonical rows remain untouched afterwards.
        update_student_progress(db_session, student)
        db_session.refresh(student)
        assert student.total_concepts == 57
        assert student.concepts_mastered == 0
        assert student.overall_mastery == 0
        assert (
            db_session.query(MasteryBreakdown)
            .filter(MasteryBreakdown.student_id == student.id)
            .count()
            == 57
        )
        assert (
            db_session.query(ProgressSnapshot)
            .filter(ProgressSnapshot.student_id == student.id)
            .count()
            >= 1
        )
        db_session.expire_all()
        unchanged_rows = [
            (
                concept.id,
                concept.concept_key,
                concept.mastery,
                concept.status,
                concept.name,
                concept.description,
                concept.is_canonical,
            )
            for concept in db_session.query(Concept)
            .filter(Concept.is_canonical.is_(True))
            .order_by(Concept.order_index)
            .all()
        ]
        assert unchanged_rows == snapshot_rows
    finally:
        _cleanup(db_session, student_ids)


def test_non_dsa_subject_and_uploaded_resource_paths_still_work(client, db_session):
    student_ids: list[uuid.UUID] = []
    try:
        sql_student = _make_student(
            db_session, subject="SQL", goal="Prepare for a database exam"
        )
        resource_student = _make_student(
            db_session, subject="DSA", goal="Learn from my notes"
        )
        student_ids = [sql_student.id, resource_student.id]

        sql_concepts = build_concepts(db_session, sql_student)
        assert len(sql_concepts) == 5
        assert all(concept.is_canonical is False for concept in sql_concepts)
        assert all(concept.student_id == sql_student.id for concept in sql_concepts)
        assert sql_concepts[0].name == "SQL foundations"
        assert sql_concepts[0].status == "learning"
        assert all(concept.status == "locked" for concept in sql_concepts[1:])

        # An uploaded resource with headings uses the learner's extracted
        # topics, not the canonical fallback, and never collides with
        # canonical concept keys.
        resource_text = """
        # Arrays
        Contiguous indexed storage enables constant-time access by position and supports traversal across every element in order.
        # Dynamic Programming
        Dynamic programming combines cached subproblem solutions to avoid recomputing overlapping work across recursive branches.
        """
        uploaded = build_concepts(db_session, resource_student, resource_text)
        assert [concept.name for concept in uploaded] == ["Arrays", "Dynamic Programming"]
        assert all(concept.is_canonical is False for concept in uploaded)
        assert all(concept.student_id == resource_student.id for concept in uploaded)
        # Learner rows never collide with the canonical concept_key namespace.
        assert len({concept.concept_key for concept in uploaded}) == 2
        assert all(
            db_session.query(Concept).filter(Concept.concept_key == concept.concept_key).count() == 1
            for concept in uploaded
        )
        assert [
            concept.id
            for concept in db_session.query(Concept)
            .filter(Concept.is_canonical.is_(True))
            .all()
        ]
        assert (
            db_session.query(Concept)
            .filter(Concept.is_canonical.is_(True), Concept.student_id.isnot(None))
            .count()
            == 0
        )
        # Rebuilding from the same resource reuses the learner-scoped rows.
        rebuilt = build_concepts(db_session, resource_student, resource_text)
        assert [concept.id for concept in rebuilt] == [concept.id for concept in uploaded]
    finally:
        _cleanup(db_session, student_ids)
