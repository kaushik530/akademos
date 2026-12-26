from __future__ import annotations

from app.content.questions import load_questions
from app.models.bkt import BKTState
from app.models.learning_completion import LearningCompletion
from app.models.response import Response


def published_arr_lesson():
    from app.content.lessons import LessonRecord

    return LessonRecord.model_validate({
        "schema_version": "1.0",
        "id": "lesson-arrays-intro",
        "kc_id": "ARR",
        "title": "Understanding arrays",
        "summary": "Learn how indexed sequences store and expose values.",
        "learning_objectives": ["Explain indexed access"],
        "estimated_minutes": 18,
        "references": [],
        "author": "Akademos content team",
        "review_status": "peer_reviewed",
        "reviewed_by": "Independent reviewer",
        "publication_status": "published",
        "sections": [
            {
                "type": "explanation", "id": "array-model", "heading": "The array model",
                "paragraphs": ["An array stores values in an ordered sequence."],
            },
            {
                "type": "guided_activity", "id": "guided-practice", "heading": "Try it yourself",
                "purpose": "guided", "question_ids": ["ARR-GUID-01"],
                "instruction": "Try each step and read the explanation.",
            },
            {
                "type": "guided_activity", "id": "fresh-reassessment", "heading": "Check what stayed with you",
                "purpose": "reassess", "question_ids": ["ARR-REAS-01", "ARR-REAS-02"],
                "instruction": "Try this fresh question without the worked example.",
            },
        ]
    })


def install_published_lesson(monkeypatch):
    lesson = published_arr_lesson()
    monkeypatch.setattr("app.api.lessons.load_lessons", lambda graph=None: [lesson])
    return lesson


def submit(client, headers, question_id, answer, request_id):
    return client.post(
        "/api/assessments/submit",
        headers=headers,
        json={"question_id": question_id, "answer": answer, "request_id": request_id},
    )


def test_progress_and_activity_questions_require_authentication(client):
    assert client.get("/api/lessons/ARR/progress").status_code == 401
    assert client.get("/api/lessons/ARR/activities/guided-practice/questions/ARR-GUID-01").status_code == 401
    assert client.post("/api/lessons/ARR/completion", json={"activity_id": "lesson"}).status_code == 401


def test_activity_question_is_lesson_linked_and_does_not_expose_feedback_or_answer(client, user_factory, monkeypatch):
    install_published_lesson(monkeypatch)
    _, headers = user_factory()

    response = client.get("/api/lessons/ARR/activities/fresh-reassessment/questions/ARR-REAS-02", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["kind"] == "reassess"
    assert body["id"] == "ARR-REAS-02"
    assert all("feedback" not in option for option in body["options"])
    assert "answer" not in body

    unlinked = client.get("/api/lessons/ARR/activities/guided-practice/questions/ARR-REAS-02", headers=headers)
    assert unlinked.status_code == 404


def test_selected_distractor_feedback_is_returned_only_after_submission(client, user_factory, monkeypatch):
    install_published_lesson(monkeypatch)
    _, headers = user_factory()
    question = next(q for q in load_questions() if q.id == "ARR-REAS-02")
    wrong = next(option for option in question.options if option.id == "b")

    before = client.get("/api/lessons/ARR/activities/fresh-reassessment/questions/ARR-REAS-02", headers=headers)
    assert before.status_code == 200
    assert "feedback" not in str(before.json())

    result = submit(client, headers, question.id, wrong.id, "11111111-1111-4111-8111-111111111111")
    assert result.status_code == 200, result.text
    assert result.json()["correct"] is False
    assert result.json()["misconception_feedback"] == wrong.feedback
    assert result.json()["explanation"] == question.explanation
    assert "correct answer" not in result.json()["misconception_feedback"].lower()


def test_lesson_completion_is_separate_from_answers_and_bkt(client, user_factory, monkeypatch, db_session):
    install_published_lesson(monkeypatch)
    _, headers = user_factory()

    response = client.post("/api/lessons/ARR/completion", headers=headers, json={"activity_id": "lesson"})
    assert response.status_code == 200, response.text
    assert response.json()["activity_kind"] == "lesson"
    assert response.json()["already_completed"] is False
    assert db_session.query(Response).count() == 0
    assert db_session.query(BKTState).count() == 0

    repeated = client.post("/api/lessons/ARR/completion", headers=headers, json={"activity_id": "lesson"})
    assert repeated.status_code == 200
    assert repeated.json()["already_completed"] is True
    assert db_session.query(LearningCompletion).count() == 1


def test_activity_completion_requires_every_linked_answer_and_is_separate_from_bkt(client, user_factory, monkeypatch, db_session):
    install_published_lesson(monkeypatch)
    _, headers = user_factory()

    blocked = client.post("/api/lessons/ARR/completion", headers=headers, json={"activity_id": "guided-practice"})
    assert blocked.status_code == 409
    assert db_session.query(LearningCompletion).count() == 0

    questions = {q.id: q for q in load_questions()}
    for index, question_id in enumerate(("ARR-GUID-01",), start=1):
        answer = questions[question_id].answer.expected
        result = submit(client, headers, question_id, answer, f"22222222-2222-4222-8222-{index:012d}")
        assert result.status_code == 200, result.text

    completed = client.post("/api/lessons/ARR/completion", headers=headers, json={"activity_id": "guided-practice"})
    assert completed.status_code == 200, completed.text
    assert completed.json()["activity_kind"] == "guided"
    assert completed.json()["completed"] is True
    # Answer submissions create evidence; the completion event itself does not add to it.
    assert db_session.query(Response).count() == 1
    assert db_session.query(BKTState).filter(BKTState.kc_id == "ARR").one().total_answers == 1
    assert db_session.query(LearningCompletion).count() == 1
    repeated = client.post("/api/lessons/ARR/completion", headers=headers, json={"activity_id": "guided-practice"})
    assert repeated.status_code == 200
    assert repeated.json()["already_completed"] is True
    assert db_session.query(LearningCompletion).count() == 1


def test_progress_is_scoped_to_authenticated_learner(client, user_factory, monkeypatch):
    install_published_lesson(monkeypatch)
    _, learner_headers = user_factory()
    _, other_headers = user_factory()

    completed = client.post("/api/lessons/ARR/completion", headers=learner_headers, json={"activity_id": "lesson"})
    assert completed.status_code == 200

    own = client.get("/api/lessons/ARR/progress", headers=learner_headers)
    other = client.get("/api/lessons/ARR/progress", headers=other_headers)
    assert own.status_code == other.status_code == 200
    assert own.json()["lesson_completed"] is True
    assert other.json()["lesson_completed"] is False
    assert own.json()["completed_activity_ids"] == []
    assert other.json()["completed_activity_ids"] == []


def test_unpublished_drafts_remain_hidden_from_real_lesson_route(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/lessons/ARR", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "unpublished"
    assert response.json()["lesson"] is None
    assert client.get("/api/lessons/ARR/progress", headers=headers).status_code == 409
