from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import settings
from app.database import create_db_engine
from app.models.bkt import BKTState, BKTTrace
from app.models.response import Response


def test_submission_survives_a_fresh_session_and_engine(client, user_factory, questions):
    question = sorted(questions, key=lambda item: item.id)[0]
    user, headers = user_factory()

    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": question.id,
            "answer": question.answer.expected,
            "request_id": "12121212-1212-4212-8212-121212121212",
        },
    )
    assert response.status_code == 200, response.text

    assert settings.test_database_url
    fresh_engine = create_db_engine(settings.test_database_url)
    try:
        with Session(fresh_engine) as fresh_session:
            stored = (
                fresh_session.query(Response)
                .filter(Response.user_id == user["id"], Response.question_id == question.id)
                .one()
            )
            state = (
                fresh_session.query(BKTState)
                .filter(BKTState.user_id == user["id"], BKTState.kc_id == question.kc)
                .one()
            )
            trace = (
                fresh_session.query(BKTTrace)
                .filter(BKTTrace.response_id == stored.id)
                .one()
            )
            assert stored.correct is True
            assert state.total_answers == 1
            assert trace.p_after == state.p_known
    finally:
        fresh_engine.dispose()
