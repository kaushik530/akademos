from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.bkt import BKTState
from app.models.response import Response


def _submit(client, headers, question, answer, request_id):
    return client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": question.id,
            "answer": answer,
            "request_id": request_id,
        },
    )


def test_identical_retry_is_idempotent(client, user_factory, questions, db_session: Session):
    question = sorted(questions, key=lambda item: item.id)[0]
    user, headers = user_factory()
    request_id = str(uuid.uuid4())

    first = _submit(client, headers, question, question.answer.expected, request_id)
    assert first.status_code == 200, first.text

    db_session.expire_all()
    first_state = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    p_after_first = first_state.p_known

    retry = _submit(client, headers, question, question.answer.expected, request_id)
    assert retry.status_code == 200, retry.text
    assert retry.json() == first.json()

    db_session.expire_all()
    assert db_session.query(Response).filter(Response.user_id == user["id"]).count() == 1
    state = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert state.p_known == pytest.approx(p_after_first, abs=1e-12)
    assert (state.total_answers, state.correct_answers, state.wrong_answers) == (1, 1, 0)


def test_changed_payload_with_same_request_id_is_conflict(
    client, user_factory, questions
):
    question = sorted(questions, key=lambda item: item.id)[0]
    _, headers = user_factory()
    request_id = str(uuid.uuid4())

    assert (
        _submit(client, headers, question, question.answer.expected, request_id).status_code
        == 200
    )

    conflict = _submit(client, headers, question, "a-different-answer", request_id)
    assert conflict.status_code == 409


def test_different_request_ids_cannot_answer_one_question_twice(
    client, user_factory, questions
):
    question = sorted(questions, key=lambda item: item.id)[0]
    _, headers = user_factory()

    first = _submit(
        client,
        headers,
        question,
        question.answer.expected,
        str(uuid.uuid4()),
    )
    assert first.status_code == 200

    second = _submit(
        client,
        headers,
        question,
        question.answer.expected,
        str(uuid.uuid4()),
    )
    assert second.status_code == 409


def test_database_constraints_enforce_idempotency_keys(
    client, user_factory, questions, db_session: Session
):
    question = sorted(questions, key=lambda item: item.id)[0]
    user, _ = user_factory()
    request_id = uuid.uuid4()

    row = Response(
        user_id=user["id"],
        question_id=question.id,
        primary_kc=question.kc,
        tagged_kcs=list(question.also),
        answer=question.answer.expected,
        correct=True,
        request_id=request_id,
    )
    db_session.add(row)
    db_session.commit()

    duplicate_request = Response(
        user_id=user["id"],
        question_id="OTHER-QUESTION",
        primary_kc=question.kc,
        tagged_kcs=[],
        answer="x",
        correct=False,
        request_id=request_id,
    )
    db_session.add(duplicate_request)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    duplicate_question = Response(
        user_id=user["id"],
        question_id=question.id,
        primary_kc=question.kc,
        tagged_kcs=[],
        answer="x",
        correct=False,
        request_id=uuid.uuid4(),
    )
    db_session.add(duplicate_question)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
