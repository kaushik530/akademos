"""Database tests for Day 9 curriculum persistence, seeding and migrations."""

from __future__ import annotations

import uuid

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from app.curriculum.curriculum_seed import (
    curriculum_is_current,
    ensure_curriculum_seeded,
    seed_curriculum,
)
from app.curriculum.curriculum_validator import (
    catalog_to_metadata,
    load_curriculum,
)
from app.curriculum.dsa_prerequisites import DSA_PREREQUISITES
from app.content.questions import load_questions
from app.database import SessionLocal
from app.migrations import apply_startup_migrations
from app.models import (
    BKTState,
    BKTTrace,
    Concept,
    CurriculumModule,
    CurriculumPrerequisite,
    CurriculumSubtopic,
    CurriculumTopic,
    LearnerPreferences,
    Response,
    Student,
    User,
)
from app.models.concept import concept_prerequisites
from app.services import curriculum_service


def _wipe_curriculum(db) -> None:
    """Delete only canonical curriculum rows (simulates an unseeded DB)."""
    db.execute(concept_prerequisites.delete())
    db.query(CurriculumPrerequisite).delete()
    db.query(Concept).filter(Concept.is_canonical.is_(True)).delete()
    db.query(CurriculumSubtopic).delete()
    db.query(CurriculumTopic).delete()
    db.query(CurriculumModule).delete()
    db.commit()


def _table_counts(db) -> dict[str, int]:
    return {
        "modules": db.query(CurriculumModule).count(),
        "topics": db.query(CurriculumTopic).count(),
        "subtopics": db.query(CurriculumSubtopic).count(),
        "canonical_concepts": db.query(Concept).filter(Concept.is_canonical.is_(True)).count(),
        "edges": db.query(CurriculumPrerequisite).count(),
    }


def _application_snapshot(db, user_id: int) -> dict:
    db.expire_all()

    def rows(query):
        return [tuple(row) for row in query.all()]

    return {
        "user": rows(
            db.query(User.id, User.name, User.email, User.password_hash, User.created_at)
            .filter(User.id == user_id)
            .order_by(User.id)
        ),
        "preferences": rows(
            db.query(
                LearnerPreferences.id,
                LearnerPreferences.user_id,
                LearnerPreferences.desired_depth,
                LearnerPreferences.daily_study_minutes,
                LearnerPreferences.available_days,
                LearnerPreferences.target_date,
                LearnerPreferences.updated_at,
            )
            .filter(LearnerPreferences.user_id == user_id)
            .order_by(LearnerPreferences.id)
        ),
        "responses": rows(
            db.query(
                Response.id,
                Response.user_id,
                Response.question_id,
                Response.primary_kc,
                Response.answer,
                Response.correct,
                Response.request_id,
                Response.submitted_at,
            )
            .filter(Response.user_id == user_id)
            .order_by(Response.id)
        ),
        "bkt_state": rows(
            db.query(
                BKTState.id,
                BKTState.user_id,
                BKTState.kc_id,
                BKTState.p_known,
                BKTState.total_answers,
                BKTState.correct_answers,
                BKTState.wrong_answers,
                BKTState.parameter_version,
                BKTState.updated_at,
            )
            .filter(BKTState.user_id == user_id)
            .order_by(BKTState.id)
        ),
        "bkt_trace": rows(
            db.query(
                BKTTrace.id,
                BKTTrace.response_id,
                BKTTrace.user_id,
                BKTTrace.kc_id,
                BKTTrace.p_before,
                BKTTrace.p_after,
                BKTTrace.label_after,
                BKTTrace.parameter_version,
            )
            .filter(BKTTrace.user_id == user_id)
            .order_by(BKTTrace.id)
        ),
    }


def test_startup_seeds_full_catalog_into_postgres(client, db_session):
    assert _table_counts(db_session) == {
        "modules": 13,
        "topics": 31,
        "subtopics": 56,
        "canonical_concepts": 61,
        "edges": 99,
    }
    assert curriculum_is_current(db_session) is True
    assert ensure_curriculum_seeded(db_session) is None

    modules = (
        db_session.query(CurriculumModule)
        .order_by(CurriculumModule.order_index)
        .all()
    )
    assert [row.key for row in modules] == [
        module.key for module in load_curriculum().modules
    ]
    assert all(row.domain == "dsa" for row in modules)

    canonical = (
        db_session.query(Concept)
        .filter(Concept.is_canonical.is_(True))
        .order_by(Concept.order_index)
        .all()
    )
    assert len(canonical) == 61
    assert all(row.student_id is None for row in canonical)
    by_key = {row.concept_key: row for row in canonical}
    arr = by_key["ARR"]
    assert arr.name == "Arrays"
    assert arr.module_key == "arrays-and-strings"
    assert arr.topic_key == "array-fundamentals"
    assert arr.subtopic_key == "indexing-and-traversal"
    assert arr.objectives and isinstance(arr.objectives, list)
    assert arr.fundamentals_depth == 3
    assert arr.interview_ready_depth == 4
    assert arr.scopes == ["fundamentals", "interview_ready"]
    assert arr.estimated_minutes == 25
    assert by_key["DIJK"].scopes == ["interview_ready"]
    assert by_key["DIJK"].fundamentals_depth is None

    edges = db_session.query(CurriculumPrerequisite).all()
    stored_edges = {
        (row.from_concept_key, row.to_concept_key): (row.edge_type, row.rationale)
        for row in edges
    }
    expected_edges = {
        (edge["from_key"], edge["to_key"]): (edge["edge_type"], edge["rationale"])
        for edge in DSA_PREREQUISITES
    }
    assert stored_edges == expected_edges
    assert stored_edges[("ARR", "HEAP")] == (
        "hard",
        "Binary heaps store parent-child relationships using array index arithmetic.",
    )


def test_seeding_is_idempotent_and_preserves_row_ids(client, db_session):
    ensure_curriculum_seeded(db_session)
    module_ids = {
        row.key: row.id for row in db_session.query(CurriculumModule).all()
    }
    concept_ids = {
        row.concept_key: row.id
        for row in db_session.query(Concept)
        .filter(Concept.is_canonical.is_(True))
        .all()
    }
    edge_ids = {
        (row.from_concept_key, row.to_concept_key): row.id
        for row in db_session.query(CurriculumPrerequisite).all()
    }
    before = _table_counts(db_session)

    for _ in range(2):
        report = seed_curriculum(db_session)
        assert report.created == {
            "modules": 0,
            "topics": 0,
            "subtopics": 0,
            "concepts": 0,
            "prerequisites": 0,
        }
        assert report.updated == {
            "modules": 0,
            "topics": 0,
            "subtopics": 0,
            "concepts": 0,
            "prerequisites": 0,
        }
        assert report.adopted_legacy_concepts == []
        assert report.modules == 13
        assert report.topics == 31
        assert report.subtopics == 56
        assert report.concepts == 61
        assert report.prerequisites == 99
        assert _table_counts(db_session) == before

    assert {
        row.key: row.id for row in db_session.query(CurriculumModule).all()
    } == module_ids
    assert {
        row.concept_key: row.id
        for row in db_session.query(Concept)
        .filter(Concept.is_canonical.is_(True))
        .all()
    } == concept_ids
    assert {
        (row.from_concept_key, row.to_concept_key): row.id
        for row in db_session.query(CurriculumPrerequisite).all()
    } == edge_ids


def test_seeding_preserves_learners_assessment_history_bkt_and_preferences(
    client, db_session, user_factory
):
    user, headers = user_factory(name="Preserved Learner")
    onboarding = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": "interview_ready",
            "daily_study_minutes": 45,
            "available_days": ["monday", "wednesday"],
        },
    )
    assert onboarding.status_code == 200, onboarding.text

    # Submit two genuine ARR answers so real responses/BKT rows exist.
    bank = {question.id: question for question in load_questions()}
    answered = 0
    for _ in range(2):
        next_response = client.get("/api/assessments", headers=headers)
        assert next_response.status_code == 200, next_response.text
        question_payload = next_response.json()["question"]
        record = bank[question_payload["id"]]
        assert record.kc == "ARR"
        submit = client.post(
            "/api/assessments/submit",
            headers=headers,
            json={
                "question_id": record.id,
                "answer": record.answer.expected,
                "request_id": str(uuid.uuid4()),
            },
        )
        assert submit.status_code == 200, submit.text
        answered += 1
    assert answered == 2

    progress_before = client.get("/api/curriculum/progress", headers=headers)
    assert progress_before.status_code == 200, progress_before.text
    progress_body = progress_before.json()
    assert progress_body["scope"] == "interview_ready"
    assert progress_body["scope_source"] == "preferences"
    arr_progress = next(
        concept
        for module in progress_body["modules"]
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
        if concept["key"] == "ARR"
    )
    assert arr_progress["mastery_label"] == "looks_solid"
    assert arr_progress["mastery_status"] == "mastered"
    assert arr_progress["evidence_count"] == 2

    snapshot_before = _application_snapshot(db_session, user["id"])
    assert len(snapshot_before["responses"]) == 2
    assert len(snapshot_before["bkt_state"]) >= 1
    assert len(snapshot_before["bkt_trace"]) == 2
    assert len(snapshot_before["preferences"]) == 1

    report = seed_curriculum(db_session)
    assert report.created["concepts"] == 0
    assert report.created["prerequisites"] == 0
    assert report.adopted_legacy_concepts == []
    assert _application_snapshot(db_session, user["id"]) == snapshot_before

    # Progress/adaptive output is unchanged by a re-seed.
    progress_after = client.get("/api/curriculum/progress", headers=headers)
    assert progress_after.status_code == 200
    assert progress_after.json() == progress_body

    # And a full re-init (startup path) also leaves the learner untouched.
    from app.database import init_db

    init_db()
    assert _application_snapshot(db_session, user["id"]) == snapshot_before


def test_seeding_adopts_legacy_learner_concept_without_losing_id_or_mastery(db_session):
    # Simulate a pre-Day-9 database: no canonical rows, but legacy learner
    # concepts already exist (including one whose key collides with "ARR").
    _wipe_curriculum(db_session)
    legacy_student = None
    legacy_concept_ids: list[uuid.UUID] = []
    try:
        legacy_student = Student(
            id=uuid.uuid4(),
            name="Legacy Learner",
            subject="dsa",
            goal="interview",
        )
        db_session.add(legacy_student)
        db_session.flush()

        legacy_arr = Concept(
            concept_key="ARR",
            student_id=legacy_student.id,
            name="Arrays (legacy)",
            description="Legacy learner copy of arrays.",
            mastery=73.5,
            status="learning",
            difficulty=1.0,
            x=3,
            y=4,
            is_canonical=False,
            objectives=["Old objective"],
        )
        unrelated = Concept(
            concept_key="legacy-upload-topic",
            student_id=legacy_student.id,
            name="Legacy Upload Topic",
            description="Unrelated legacy learner concept.",
            mastery=11.0,
            status="weak",
            difficulty=0.4,
            x=10,
            y=20,
            is_canonical=False,
        )
        db_session.add_all([legacy_arr, unrelated])
        db_session.commit()
        legacy_arr_id = legacy_arr.id
        legacy_concept_ids = [legacy_arr.id, unrelated.id]
        assert db_session.query(Concept).filter(Concept.is_canonical.is_(True)).count() == 0

        report = seed_curriculum(db_session)
        assert report.created["modules"] == 13
        assert report.created["topics"] == 31
        assert report.created["subtopics"] == 56
        assert report.created["concepts"] == 60  # ARR adopted, not duplicated
        assert report.created["prerequisites"] == 99
        assert report.adopted_legacy_concepts == ["ARR"]

        db_session.expire_all()
        adopted = db_session.query(Concept).filter_by(concept_key="ARR").one()
        assert adopted.id == legacy_arr_id
        assert adopted.student_id == legacy_student.id
        assert adopted.mastery == 73.5
        assert adopted.status == "learning"
        # Curriculum metadata is now present on the adopted row.
        assert adopted.is_canonical is True
        assert adopted.name == "Arrays"
        assert adopted.module_key == "arrays-and-strings"
        assert adopted.fundamentals_depth == 3
        assert adopted.interview_ready_depth == 4
        assert adopted.scopes == ["fundamentals", "interview_ready"]
        assert adopted.estimated_minutes == 25
        assert adopted.objectives and adopted.objectives[0] != "Old objective"

        unrelated_after = db_session.query(Concept).filter_by(
            concept_key="legacy-upload-topic"
        ).one()
        assert unrelated_after.is_canonical is False
        assert unrelated_after.mastery == 11.0
        assert unrelated_after.status == "weak"
        assert unrelated_after.student_id == legacy_student.id

        counts = _table_counts(db_session)
        assert counts["canonical_concepts"] == 61
        assert counts["edges"] == 99
        assert db_session.query(Concept).count() == 62  # 61 canonical + 1 unrelated
        assert curriculum_is_current(db_session) is True
    finally:
        if db_session is not None:
            db_session.rollback()
            if legacy_concept_ids:
                db_session.query(Concept).filter(
                    Concept.id.in_(legacy_concept_ids)
                ).delete(synchronize_session=False)
            _wipe_curriculum(db_session)
            if legacy_student is not None:
                db_session.query(Student).filter(
                    Student.id == legacy_student.id
                ).delete(synchronize_session=False)
            db_session.commit()
            seed_curriculum(db_session)
    assert _table_counts(db_session) == {
        "modules": 13,
        "topics": 31,
        "subtopics": 56,
        "canonical_concepts": 61,
        "edges": 99,
    }


def test_service_auto_seeds_and_reads_the_validated_database_catalog(client, db_session):
    canonical = load_curriculum()
    db_catalog = curriculum_service.load_catalog_from_db(db_session)
    assert catalog_to_metadata(db_catalog) == catalog_to_metadata(canonical)
    assert [module.key for module in db_catalog.modules] == [
        module.key for module in canonical.modules
    ]
    assert {concept.key for concept in db_catalog.concepts} == {
        concept.key for concept in canonical.concepts
    }
    db_edges = {
        (edge.from_key, edge.to_key, edge.edge_type) for edge in db_catalog.edges
    }
    canonical_edges = {
        (edge.from_key, edge.to_key, edge.edge_type) for edge in canonical.edges
    }
    assert db_edges == canonical_edges

    # If canonical rows disappear (fresh/partially migrated database), reads
    # lazily and idempotently re-seed before serving.
    _wipe_curriculum(db_session)
    try:
        overview = curriculum_service.get_overview(db_session)
        assert overview["module_count"] == 13
        assert overview["concept_count"] == 61
        assert overview["edge_count"] == 99
        assert _table_counts(db_session) == {
            "modules": 13,
            "topics": 31,
            "subtopics": 56,
            "canonical_concepts": 61,
            "edges": 99,
        }
    finally:
        ensure_curriculum_seeded(db_session)


def test_startup_migration_helper_is_idempotent_and_alembic_head_includes_day9(engine):
    tables = set(inspect(engine).get_table_names())
    assert {
        "curriculum_modules",
        "curriculum_topics",
        "curriculum_subtopics",
        "curriculum_prerequisites",
    } <= tables
    concept_columns = {column["name"] for column in inspect(engine).get_columns("concepts")}
    assert {
        "is_canonical",
        "module_key",
        "topic_key",
        "subtopic_key",
        "domain",
        "objectives",
        "estimated_minutes",
        "fundamentals_depth",
        "interview_ready_depth",
        "scopes",
        "order_index",
    } <= concept_columns

    apply_startup_migrations(engine)
    apply_startup_migrations(engine)

    with engine.connect() as connection:
        indexes = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT indexname FROM pg_indexes "
                    "WHERE schemaname = 'public' AND tablename = 'concepts'"
                )
            )
        }
    assert {
        "ix_concepts_module_key",
        "ix_concepts_topic_key",
        "ix_concepts_subtopic_key",
        "ix_concepts_canonical_order",
    } <= indexes

    from pathlib import Path

    alembic_ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    script = ScriptDirectory.from_config(Config(str(alembic_ini)))
    assert script.get_heads() == ["20261218_day09_curriculum"]
    revision = script.get_revision("20261218_day09_curriculum")
    assert revision is not None
    assert revision.down_revision == "20261003_scope_concepts_to_learners"
    chain = []
    current = revision
    while current is not None:
        chain.append(current.revision)
        current = current.down_revision and script.get_revision(current.down_revision)
    assert chain == [
        "20261218_day09_curriculum",
        "20261003_scope_concepts_to_learners",
        "20261003_adaptive_student_fields",
        "e97f00a94331",
    ]
