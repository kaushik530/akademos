from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.algorithms.bkt import (
    ASSUMED_BKT_PARAMS,
    BKT_PARAMETER_VERSION,
    update_bkt,
)
from app.algorithms.labels import classify_kc_label
from app.models.bkt import BKTState, BKTTrace
from app.models.response import Response


def _submit(client, headers, question, answer, request_id):
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": question.id,
            "answer": answer,
            "request_id": request_id,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_correct_answer_updates_primary_kc_with_real_day1_function(
    client, user_factory, questions, db_session: Session
):
    question = sorted(questions, key=lambda item: item.id)[0]
    user, headers = user_factory()

    body = _submit(
        client,
        headers,
        question,
        question.answer.expected,
        "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    )

    expected_probability = update_bkt(
        ASSUMED_BKT_PARAMS.p_l0,
        correct=True,
        question_format=question.format,
    )
    expected_label = classify_kc_label(expected_probability, 1)
    assert body["correct"] is True
    assert body["label"] == expected_label

    db_session.expire_all()
    state = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert state.p_known == pytest.approx(expected_probability, abs=1e-12)
    assert (state.total_answers, state.correct_answers, state.wrong_answers) == (1, 1, 0)
    assert state.parameter_version == BKT_PARAMETER_VERSION

    stored_response = (
        db_session.query(Response)
        .filter(Response.user_id == user["id"], Response.question_id == question.id)
        .one()
    )
    trace = (
        db_session.query(BKTTrace)
        .filter(BKTTrace.response_id == stored_response.id)
        .one()
    )
    assert trace.kc_id == question.kc
    assert trace.p_before == pytest.approx(ASSUMED_BKT_PARAMS.p_l0, abs=1e-12)
    assert trace.p_after == pytest.approx(expected_probability, abs=1e-12)
    assert trace.label_after == expected_label
    assert trace.parameter_version == BKT_PARAMETER_VERSION


def test_incorrect_answer_uses_real_day1_function(
    client, user_factory, questions, db_session: Session
):
    question = next(item for item in questions if item.format == "mcq")
    wrong_option = next(
        option.id for option in question.options if option.id != question.answer.expected
    )
    user, headers = user_factory()

    _submit(
        client,
        headers,
        question,
        wrong_option,
        "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    )

    expected_probability = update_bkt(
        ASSUMED_BKT_PARAMS.p_l0,
        correct=False,
        question_format="mcq",
    )
    db_session.expire_all()
    state = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert state.p_known == pytest.approx(expected_probability, abs=1e-12)
    assert (state.total_answers, state.correct_answers, state.wrong_answers) == (1, 0, 1)


def test_typed_answers_use_the_typed_guess_parameter(
    client, user_factory, questions, db_session: Session
):
    question = next(item for item in questions if item.format == "typed")
    user, headers = user_factory()

    _submit(
        client,
        headers,
        question,
        question.answer.expected,
        "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
    )

    typed_expected = update_bkt(
        ASSUMED_BKT_PARAMS.p_l0, correct=True, question_format="typed"
    )
    mcq_expected = update_bkt(
        ASSUMED_BKT_PARAMS.p_l0, correct=True, question_format="mcq"
    )
    assert typed_expected != pytest.approx(mcq_expected, abs=1e-9)

    db_session.expire_all()
    state = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert state.p_known == pytest.approx(typed_expected, abs=1e-12)
    assert state.p_known != pytest.approx(mcq_expected, abs=1e-9)


def test_only_the_primary_kc_changes(
    client, user_factory, questions, db_session: Session
):
    question = next(item for item in questions if item.also)
    secondary_kc = question.also[0]
    user, headers = user_factory()

    secondary_state = BKTState(
        user_id=user["id"],
        kc_id=secondary_kc,
        p_known=0.55,
        total_answers=3,
        correct_answers=2,
        wrong_answers=1,
        parameter_version=BKT_PARAMETER_VERSION,
    )
    db_session.add(secondary_state)
    db_session.commit()
    db_session.refresh(secondary_state)
    original = (
        secondary_state.p_known,
        secondary_state.total_answers,
        secondary_state.correct_answers,
        secondary_state.wrong_answers,
    )

    _submit(
        client,
        headers,
        question,
        question.answer.expected,
        "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
    )

    db_session.expire_all()
    unchanged = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == secondary_kc)
        .one()
    )
    assert (
        unchanged.p_known,
        unchanged.total_answers,
        unchanged.correct_answers,
        unchanged.wrong_answers,
    ) == original

    primary = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert primary.total_answers == 1
    assert primary.p_known != pytest.approx(ASSUMED_BKT_PARAMS.p_l0, abs=1e-12)


def test_second_answer_label_matches_day1_label_function(
    client, user_factory, questions
):
    arr_questions = sorted(
        (item for item in questions if item.kc == "ARR"), key=lambda item: item.id
    )[:2]
    _, headers = user_factory()

    first = _submit(
        client,
        headers,
        arr_questions[0],
        arr_questions[0].answer.expected,
        "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
    )
    second = _submit(
        client,
        headers,
        arr_questions[1],
        arr_questions[1].answer.expected,
        "ffffffff-ffff-4fff-8fff-ffffffffffff",
    )

    p_first = update_bkt(
        ASSUMED_BKT_PARAMS.p_l0,
        correct=True,
        question_format=arr_questions[0].format,
    )
    p_second = update_bkt(
        p_first,
        correct=True,
        question_format=arr_questions[1].format,
    )
    assert first["label"] == classify_kc_label(p_first, 1)
    assert second["label"] == classify_kc_label(p_second, 2)
    assert second["label"] == "looks_solid"


def test_learner_facing_response_has_no_raw_probabilities(
    client, user_factory, questions
):
    question = sorted(questions, key=lambda item: item.id)[0]
    _, headers = user_factory()
    body = _submit(
        client,
        headers,
        question,
        question.answer.expected,
        "abababab-abab-4bab-8bab-abababababab",
    )
    assert set(body) == {"question_id", "correct", "explanation", "label", "next", "misconception_feedback"}
    assert body["misconception_feedback"] is None
    assert "p_known" not in body
    assert "probability" not in body


def test_learners_have_independent_bkt_states(
    client, user_factory, questions, db_session: Session
):
    question = sorted(questions, key=lambda item: item.id)[0]
    user_a, headers_a = user_factory(email="bkt-a@example.com")
    user_b, headers_b = user_factory(email="bkt-b@example.com")

    _submit(
        client,
        headers_a,
        question,
        question.answer.expected,
        "1a1a1a1a-1a1a-4a1a-8a1a-1a1a1a1a1a1a",
    )
    _submit(
        client,
        headers_b,
        question,
        question.answer.expected,
        "1b1b1b1b-1b1b-4b1b-8b1b-1b1b1b1b1b1b",
    )

    db_session.expire_all()
    state_a = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user_a["id"], BKTState.kc_id == question.kc)
        .one()
    )
    state_b = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user_b["id"], BKTState.kc_id == question.kc)
        .one()
    )
    assert state_a.id != state_b.id
    assert state_a.p_known == pytest.approx(state_b.p_known, abs=1e-12)
    p_a_before_second = state_a.p_known
    p_b_before_second = state_b.p_known

    second_arr = next(
        item
        for item in sorted(questions, key=lambda item: item.id)
        if item.kc == "ARR" and item.id != question.id
    )
    _submit(
        client,
        headers_a,
        second_arr,
        second_arr.answer.expected,
        "1c1c1c1c-1c1c-4c1c-8c1c-1c1c1c1c1c1c",
    )

    db_session.expire_all()
    updated_a = db_session.get(BKTState, state_a.id)
    unchanged_b = db_session.get(BKTState, state_b.id)
    assert updated_a is not None and unchanged_b is not None
    assert updated_a.p_known != pytest.approx(p_a_before_second, abs=1e-12)
    assert unchanged_b.p_known == pytest.approx(p_b_before_second, abs=1e-12)
    assert unchanged_b.total_answers == 1
