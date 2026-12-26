from __future__ import annotations

import uuid
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.bkt import BKTState  # noqa: E402
from app.models.response import Response  # noqa: E402
from app.services.assessment_service import to_public_question  # noqa: E402
from app.services.diagnosis_service import build_probe_pool, diagnose_learner  # noqa: E402

FULL_SEQUENCE = [
    "ARR-DIAG-01", "ARR-DIAG-02", "ARR-GUID-01", "ARR-REAS-01", "ARR-REAS-02",
    "STKQ-DIAG-01", "STKQ-DIAG-02", "STKQ-GUID-01", "STKQ-REAS-01", "STKQ-REAS-02",
    "REC-DIAG-01", "REC-DIAG-02", "REC-GUID-01", "REC-REAS-01", "REC-REAS-02",
    "BIGO-DIAG-01", "BIGO-DIAG-02", "BIGO-GUID-01", "BIGO-REAS-01", "BIGO-REAS-02",
    "TREE-DIAG-01", "TREE-DIAG-02", "TREE-GUID-01", "TREE-REAS-01", "TREE-REAS-02",
    "GRAPH-DIAG-01", "GRAPH-DIAG-02", "GRAPH-GUID-01", "GRAPH-REAS-01", "GRAPH-REAS-02",
    "MEMO-DIAG-01", "MEMO-DIAG-02", "MEMO-GUID-01", "MEMO-REAS-01", "MEMO-REAS-02",
    "HEAP-DIAG-01", "HEAP-DIAG-02", "HEAP-GUID-01", "HEAP-REAS-01", "HEAP-REAS-02",
    "DP-DIAG-01", "DP-DIAG-02", "DP-GUID-01", "DP-GUID-02", "DP-REAS-01", "DP-REAS-02",
    "DIJK-DIAG-01", "DIJK-DIAG-02", "DIJK-GUID-01", "DIJK-GUID-02", "DIJK-REAS-01", "DIJK-REAS-02",
]
FUNDAMENTALS_SEQUENCE = [
    qid for qid in FULL_SEQUENCE if not qid.startswith(("DP-", "DIJK-"))
]
NEW_IDS = {
    "BIGO-DIAG-01", "BIGO-DIAG-02", "BIGO-GUID-01", "BIGO-REAS-01", "BIGO-REAS-02",
    "TREE-DIAG-01", "TREE-DIAG-02", "TREE-GUID-01", "TREE-REAS-01", "TREE-REAS-02",
    "GRAPH-GUID-01", "GRAPH-REAS-01", "GRAPH-REAS-02",
    "HEAP-GUID-01", "HEAP-REAS-01", "HEAP-REAS-02",
    "DP-GUID-01", "DP-GUID-02", "DP-REAS-01", "DP-REAS-02",
    "DIJK-GUID-01", "DIJK-GUID-02", "DIJK-REAS-01", "DIJK-REAS-02",
}
EXPECTED_PRIMARY_KC = {
    **{qid: "BIGO" for qid in ("BIGO-DIAG-01", "BIGO-DIAG-02", "BIGO-GUID-01", "BIGO-REAS-01", "BIGO-REAS-02")},
    **{qid: "TREE" for qid in ("TREE-DIAG-01", "TREE-DIAG-02", "TREE-GUID-01", "TREE-REAS-01", "TREE-REAS-02")},
    **{qid: "GRAPH" for qid in ("GRAPH-GUID-01", "GRAPH-REAS-01", "GRAPH-REAS-02")},
    **{qid: "HEAP" for qid in ("HEAP-GUID-01", "HEAP-REAS-01", "HEAP-REAS-02")},
    **{qid: "DP" for qid in ("DP-GUID-01", "DP-GUID-02", "DP-REAS-01", "DP-REAS-02")},
    **{qid: "DIJK" for qid in ("DIJK-GUID-01", "DIJK-GUID-02", "DIJK-REAS-01", "DIJK-REAS-02")},
}
FORBIDDEN_PUBLIC_KEYS = {
    "answer", "expected", "accepted_variants", "explanation",
    "misconception", "reviewed_by", "review_status", "author",
}


def _set_track(client, headers, depth: str) -> None:
    response = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": depth,
            "daily_study_minutes": 60,
            "available_days": ["monday"],
        },
    )
    assert response.status_code == 200, response.text


def _assert_no_public_key(payload) -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            assert key not in FORBIDDEN_PUBLIC_KEYS, f"Leaked field: {key}"
            _assert_no_public_key(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_no_public_key(item)


def _drain_sequence(client, headers, key_by_id, *, submit=True):
    seen: list[str] = []
    while True:
        response = client.get("/api/assessments", headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        if body["done"]:
            assert body["question"] is None
            break
        question = body["question"]
        seen.append(question["id"])
        if submit:
            answer = key_by_id[question["id"]].answer.expected
            submit_response = client.post(
                "/api/assessments/submit",
                headers=headers,
                json={
                    "question_id": question["id"],
                    "answer": answer,
                    "request_id": str(uuid.uuid4()),
                },
            )
            assert submit_response.status_code == 200, submit_response.text
    return seen


def test_new_questions_schema_keys_and_distinct_stems(questions):
    by_id = {q.id: q for q in questions}
    assert len(questions) == 52
    assert set(by_id) >= NEW_IDS
    assert len({q.stem.strip().lower() for q in questions}) == 52

    for qid, kc in EXPECTED_PRIMARY_KC.items():
        question = by_id[qid]
        assert question.kc == kc
        expected_kind = {"DIAG": "diagnostic", "GUID": "guided", "REAS": "reassess"}[qid.split("-")[1]]
        assert question.kind == expected_kind
        assert question.reviewed_by is None
        assert "pending_peer_review" in question.review_status
        assert question.answer.expected.strip()
        if question.format == "typed":
            assert not question.options
            assert all(tag for tag in question.also)
        else:
            assert question.options and len(question.options) == 4
            option_ids = {opt.id for opt in question.options}
            assert len(option_ids) == 4
            assert question.answer.expected in option_ids
            for opt in question.options:
                if opt.id != question.answer.expected:
                    assert (opt.misconception or "").strip()


def test_interview_ready_receives_full_curriculum_sequence(client, user_factory, questions):
    _, headers = user_factory()
    _set_track(client, headers, "interview_ready")
    by_id = {q.id: q for q in questions}

    assert _drain_sequence(client, headers, by_id) == FULL_SEQUENCE

    # Every prerequisite KC precedes the target that depends on it.
    position = {qid: i for i, qid in enumerate(FULL_SEQUENCE)}
    for prereq, dependent in (
        ("REC", "MEMO"), ("MEMO", "DP"), ("ARR", "DP"),
        ("ARR", "HEAP"), ("STKQ", "GRAPH"), ("GRAPH", "DIJK"), ("HEAP", "DIJK"),
    ):
        first_prereq = min(i for i, qid in enumerate(FULL_SEQUENCE) if qid.startswith(f"{prereq}-"))
        first_dependent = min(i for i, qid in enumerate(FULL_SEQUENCE) if qid.startswith(f"{dependent}-"))
        assert first_prereq < first_dependent, (prereq, dependent)
    assert position["ARR-DIAG-01"] == 0


def test_fundamentals_excludes_dp_and_dijk_and_completes(
    client, user_factory, db_session, questions
):
    user, headers = user_factory()
    _set_track(client, headers, "fundamentals")
    by_id = {q.id: q for q in questions}

    seen = _drain_sequence(client, headers, by_id)
    assert seen == FUNDAMENTALS_SEQUENCE
    assert not any(qid.startswith(("DP-", "DIJK-")) for qid in seen)
    assert len(seen) == 40

    db_session.expire_all()
    responses = (
        db_session.query(Response).filter(Response.user_id == user["id"]).all()
    )
    assert len(responses) == 40
    states = (
        db_session.query(BKTState).filter(BKTState.user_id == user["id"]).all()
    )
    assert {s.kc_id for s in states} == {"ARR", "REC", "STKQ", "BIGO", "TREE", "HEAP", "GRAPH", "MEMO"}


def test_no_preferences_keeps_full_bank_behavior(client, user_factory, questions):
    _, headers = user_factory()
    by_id = {q.id: q for q in questions}
    assert _drain_sequence(client, headers, by_id) == FULL_SEQUENCE


def test_new_question_grading_and_no_answer_key_leakage(
    client, user_factory, db_session, questions
):
    new_questions = [q for q in questions if q.id in NEW_IDS]
    assert len(new_questions) == 24
    by_id = {q.id: q for q in new_questions}

    for question in new_questions:
        _assert_no_public_key(to_public_question(question).model_dump())

    _, wrong_headers = user_factory()
    first = client.get("/api/assessments", headers=wrong_headers)
    assert first.status_code == 200
    _assert_no_public_key(first.json())

    for question in new_questions:
        if question.format == "mcq":
            wrong_answer = next(
                o.id for o in question.options if o.id != question.answer.expected
            )
        else:
            wrong_answer = "999999"
        response = client.post(
            "/api/assessments/submit",
            headers=wrong_headers,
            json={
                "question_id": question.id,
                "answer": wrong_answer,
                "request_id": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 200, response.text
        assert response.json()["correct"] is False
        assert response.json()["explanation"] == question.explanation

    _, correct_headers = user_factory()
    for question in new_questions:
        response = client.post(
            "/api/assessments/submit",
            headers=correct_headers,
            json={
                "question_id": question.id,
                "answer": question.answer.expected,
                "request_id": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 200, response.text
        assert response.json()["correct"] is True

    db_session.expire_all()
    assert db_session.query(Response).filter(Response.question_id.in_(NEW_IDS)).count() == 48


def test_only_primary_kc_gets_bkt_state_for_new_questions(
    client, user_factory, db_session, questions
):
    user, headers = user_factory()
    by_id = {q.id: q for q in questions}
    for qid in ("GRAPH-DIAG-01", "HEAP-DIAG-02", "DP-DIAG-01"):
        question = by_id[qid]
        response = client.post(
            "/api/assessments/submit",
            headers=headers,
            json={
                "question_id": qid,
                "answer": question.answer.expected,
                "request_id": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 200, response.text

    db_session.expire_all()
    states = (
        db_session.query(BKTState).filter(BKTState.user_id == user["id"]).all()
    )
    assert {s.kc_id for s in states} == {"GRAPH", "HEAP", "DP"}
    stored = {
        row.question_id: row
        for row in db_session.query(Response).filter(Response.user_id == user["id"]).all()
    }
    assert stored["GRAPH-DIAG-01"].primary_kc == "GRAPH"
    assert "STKQ" in stored["GRAPH-DIAG-01"].tagged_kcs
    assert "DIJK" in stored["HEAP-DIAG-02"].tagged_kcs
    assert "ARR" in stored["DP-DIAG-01"].tagged_kcs
    assert "DIJK" not in {s.kc_id for s in states}


def test_diagnosis_recommends_graph_and_heap_probes_within_budget(
    client, user_factory, db_session
):
    user, headers = user_factory()
    # Trigger target struggle on DIJK via the real submission flow.
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": "DIJK-DIAG-01",
            "answer": "999999",
            "request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 200 and response.json()["correct"] is False

    result = diagnose_learner(db_session, user["id"], "DIJK")
    assert result.finding_for("GRAPH").state == "inconclusive"
    assert result.finding_for("HEAP").state == "inconclusive"
    assert "missing_evidence" in result.finding_for("GRAPH").reasons
    assert "bank_missing" not in result.finding_for("GRAPH").reasons
    assert result.recommended_probes == (
        "GRAPH-DIAG-01", "GRAPH-DIAG-02", "HEAP-DIAG-01", "HEAP-DIAG-02",
    )
    assert len(result.recommended_probes) <= 4
    assert sum(p.startswith("GRAPH-") for p in result.recommended_probes) <= 2
    assert sum(p.startswith("HEAP-") for p in result.recommended_probes) <= 2

    # Answer one GRAPH probe wrong: it becomes suspected and is never re-probed.
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": "GRAPH-DIAG-01",
            "answer": "999999",
            "request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 200
    db_session.expire_all()
    result2 = diagnose_learner(db_session, user["id"], "DIJK")
    assert result2.finding_for("GRAPH").state == "suspected"
    assert "GRAPH-DIAG-01" not in result2.recommended_probes
    assert "GRAPH-DIAG-02" in result2.recommended_probes
    assert "HEAP-DIAG-01" in result2.recommended_probes
    assert len(result2.recommended_probes) <= 4


def test_tree_coverage_exists_but_unanswered_evidence_is_still_inconclusive(
    client, user_factory, db_session
):
    user, headers = user_factory()
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": "DIJK-DIAG-01",
            "answer": "999999",
            "request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 200

    result = diagnose_learner(db_session, user["id"], "DIJK")
    tree = result.finding_for("TREE")
    assert tree is not None
    assert tree.is_soft_path
    assert tree.state == "inconclusive"
    assert "missing_evidence" in tree.reasons
    assert "bank_missing" not in tree.reasons
    assert "soft_prerequisite" in tree.reasons
    assert result.outcome == "insufficient_evidence"
    assert result.primary_root is None

    pool, _ = build_probe_pool(db_session, user["id"])
    assert "TREE" in pool
    assert "BIGO" in pool
    assert all(question_id.startswith("TREE-") for question_id in pool["TREE"])
    assert all(question_id.startswith("BIGO-") for question_id in pool["BIGO"])


def test_dp_target_question_available_and_dp_probe_pool_uses_existing_items(
    client, user_factory, db_session
):
    user, headers = user_factory()
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": "DP-DIAG-01",
            "answer": "999999",
            "request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 200 and response.json()["correct"] is False

    pool, _ = build_probe_pool(db_session, user["id"])
    assert pool["ARR"] == ("ARR-DIAG-01", "ARR-DIAG-02")
    assert pool["MEMO"] == ("MEMO-DIAG-01", "MEMO-DIAG-02")
    assert pool["REC"] == ("REC-DIAG-01", "REC-DIAG-02")

    result = diagnose_learner(db_session, user["id"], "DP")
    assert result.finding_for("ARR").state == "inconclusive"
    assert result.finding_for("MEMO").state == "inconclusive"
    assert set(result.recommended_probes) <= {
        "ARR-DIAG-01", "ARR-DIAG-02", "MEMO-DIAG-01", "MEMO-DIAG-02",
        "REC-DIAG-01", "REC-DIAG-02",
    }
    assert len(result.recommended_probes) <= 4
