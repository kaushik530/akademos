from __future__ import annotations

from datetime import date

from app.content.graph import load_graph
from app.content.questions import load_questions
from app.models.bkt import BKTState
from app.models.learner_preferences import LearnerPreferences
from app.models.response import Response
from app.services.assessment_service import FUNDAMENTALS_EXCLUDED_KCS


def test_overview_requires_authentication(client):
    assert client.get("/api/overview").status_code == 401


def test_new_learner_gets_empty_metrics_and_assessment_action(client, user_factory):
    user, headers = user_factory(name="Jordan Smith")
    response = client.get("/api/overview", headers=headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["learner"]["name"] == "Jordan Smith"
    assert body["summary"]["mastery"] is None
    assert body["summary"]["accuracy"] is None
    assert body["summary"]["questions_answered"] == 0
    assert body["summary"]["concepts_with_evidence"] == 0
    assert body["assessment"]["completed"] is False
    assert body["assessment"]["remaining_questions"] == len(load_questions())
    assert body["next_step"]["kind"] == "assessment"
    assert body["next_step"]["href"] == "/assessment"
    assert body["recent_activity"] == []


def test_overview_uses_authenticated_users_data_only(client, user_factory, db_session):
    user_a, headers_a = user_factory(name="Learner A")
    user_b, headers_b = user_factory(name="Learner B")
    graph = load_graph()
    kc = graph.kcs[0]
    db_session.add(BKTState(
        user_id=user_a["id"], kc_id=kc.id, p_known=0.82,
        total_answers=2, correct_answers=2, wrong_answers=0,
        parameter_version="test",
    ))
    db_session.add(BKTState(
        user_id=user_b["id"], kc_id=kc.id, p_known=0.1,
        total_answers=2, correct_answers=0, wrong_answers=2,
        parameter_version="test",
    ))
    db_session.commit()

    response_a = client.get("/api/overview", headers=headers_a)
    response_b = client.get("/api/overview", headers=headers_b)
    assert response_a.status_code == response_b.status_code == 200
    assert response_a.json()["summary"]["mastery"] == 82.0
    assert response_b.json()["summary"]["mastery"] == 10.0
    assert response_a.json()["summary"]["concepts_mastered"] == 1
    assert response_b.json()["summary"]["concepts_mastered"] == 0


def test_overview_respects_fundamentals_scope(client, user_factory, db_session):
    user, headers = user_factory()
    db_session.add(LearnerPreferences(
        user_id=user["id"],
        subject="dsa",
        desired_depth="fundamentals",
        daily_study_minutes=45,
        available_days=["monday", "wednesday", "friday"],
        target_date=date(2027, 3, 1),
    ))
    db_session.commit()

    response = client.get("/api/overview", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["learner"]["curriculum"] == "fundamentals"
    assert body["learner"]["daily_study_minutes"] == 45
    assert body["summary"]["concepts_in_scope"] == len(load_graph().kcs) - len(FUNDAMENTALS_EXCLUDED_KCS)
    assert body["assessment"]["remaining_questions"] == sum(
        question.kc not in FUNDAMENTALS_EXCLUDED_KCS for question in load_questions()
    )



def test_overview_distinguishes_lesson_and_practice_activity(client, user_factory, db_session):
    from app.models.learning_completion import LearningCompletion

    user, headers = user_factory()
    db_session.add_all([
        LearningCompletion(
            user_id=user["id"], kc_id="BIGO", activity_id="lesson",
            activity_kind="lesson",
        ),
        LearningCompletion(
            user_id=user["id"], kc_id="BIGO", activity_id="guided-practice",
            activity_kind="guided",
        ),
        LearningCompletion(
            user_id=user["id"], kc_id="BIGO", activity_id="fresh-reassessment",
            activity_kind="reassess",
        ),
    ])
    db_session.commit()

    response = client.get("/api/overview", headers=headers)
    assert response.status_code == 200, response.text
    activities = response.json()["recent_activity"]
    assert {item["detail"] for item in activities} == {
        "Lesson completed",
        "Guided practice completed",
        "Reassessment completed",
    }
