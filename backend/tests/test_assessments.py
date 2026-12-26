from __future__ import annotations

from typing import Any

from app.content.questions import QuestionRecord


def _assert_no_answer_key(payload: Any) -> None:
    forbidden = {
        "answer",
        "expected",
        "accepted_variants",
        "explanation",
        "misconception",
        "reviewed_by",
        "feedback",
        "misconception",
        "review_status",
        "author",
    }
    if isinstance(payload, dict):
        for key, value in payload.items():
            assert key not in forbidden, f"Leaked answer-key field: {key}"
            _assert_no_answer_key(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_no_answer_key(item)


def _expected_answer(question: QuestionRecord) -> str:
    return question.answer.expected


def test_authenticated_user_gets_unseen_question_without_answer_key(
    client, user_factory, questions
):
    _, headers = user_factory()
    response = client.get("/api/assessments", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["done"] is False
    question = body["question"]
    assert question["id"] == sorted(q.id for q in questions)[0]
    assert question["primary_kc"]
    assert question["kind"] in {"diagnostic", "guided", "reassess"}
    assert question["format"] in {"mcq", "typed"}
    _assert_no_answer_key(body)


def test_unauthenticated_assessment_request_is_rejected(client):
    assert client.get("/api/assessments").status_code == 401
    assert (
        client.post(
            "/api/assessments/submit",
            json={
                "question_id": "ARR-DIAG-01",
                "answer": "3",
                "request_id": "22222222-2222-4222-8222-222222222222",
            },
        ).status_code
        == 401
    )


def test_correct_mcq_answer_is_graded_on_the_server(client, user_factory, questions):
    mcq = next(question for question in questions if question.format == "mcq")
    _, headers = user_factory()

    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": mcq.id,
            "answer": _expected_answer(mcq),
            "request_id": "33333333-3333-4333-8333-333333333333",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["question_id"] == mcq.id
    assert body["correct"] is True
    assert body["explanation"] == mcq.explanation
    assert body["label"] == "no_evidence"
    assert body["next"] == "question"
    assert "p_known" not in body
    assert "probability" not in body


def test_wrong_mcq_answer_is_graded_on_the_server(client, user_factory, questions):
    mcq = next(question for question in questions if question.format == "mcq")
    wrong_option = next(
        option.id for option in mcq.options if option.id != mcq.answer.expected
    )
    _, headers = user_factory()

    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": mcq.id,
            "answer": wrong_option,
            "request_id": "44444444-4444-4444-8444-444444444444",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["correct"] is False
    assert body["explanation"] == mcq.explanation
    assert body["label"] == "no_evidence"


def test_typed_answer_grading_normalizes_whitespace_and_case(
    client, user_factory, questions
):
    typed = next(
        question
        for question in questions
        if question.format == "typed" and question.answer.expected == "B"
    )
    _, headers = user_factory()

    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": typed.id,
            "answer": "   b   ",
            "request_id": "55555555-5555-4555-8555-555555555555",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["correct"] is True


def test_invalid_question_and_answer_format_are_rejected(
    client, user_factory, questions
):
    mcq = next(question for question in questions if question.format == "mcq")
    _, headers = user_factory()

    unknown = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": "DOES-NOT-EXIST",
            "answer": "a",
            "request_id": "66666666-6666-4666-8666-666666666666",
        },
    )
    assert unknown.status_code == 404

    invalid = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": mcq.id,
            "answer": "not-an-option",
            "request_id": "77777777-7777-4777-8777-777777777777",
        },
    )
    assert invalid.status_code == 400


def test_explanation_is_only_available_after_submission(
    client, user_factory, questions
):
    question = sorted(questions, key=lambda item: item.id)[0]
    _, headers = user_factory()

    get_response = client.get("/api/assessments", headers=headers)
    assert "explanation" not in str(get_response.json())

    submit = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": question.id,
            "answer": _expected_answer(question),
            "request_id": "88888888-8888-4888-8888-888888888888",
        },
    )
    assert submit.status_code == 200
    assert submit.json()["explanation"] == question.explanation


def test_answered_questions_are_not_returned_again_and_bank_completes(
    client, user_factory, questions
):
    key_by_id = {question.id: question for question in questions}
    _, headers = user_factory()
    seen: set[str] = set()

    for index in range(len(questions)):
        response = client.get("/api/assessments", headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["done"] is False
        question = body["question"]
        assert question["id"] not in seen
        seen.add(question["id"])

        submit = client.post(
            "/api/assessments/submit",
            headers=headers,
            json={
                "question_id": question["id"],
                "answer": key_by_id[question["id"]].answer.expected,
                "request_id": f"99999999-9999-4999-8999-{index:012d}",
            },
        )
        assert submit.status_code == 200, submit.text

    assert seen == set(key_by_id)

    completed = client.get("/api/assessments", headers=headers)
    assert completed.status_code == 200
    assert completed.json() == {"done": True, "question": None}
