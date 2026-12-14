from __future__ import annotations

import uuid

import pytest
from sqlalchemy.orm import Session

from app.models.bkt import BKTState, BKTTrace
from app.models.response import Response
from app.models.user import User
from app.schemas.assessment import SubmitAssessmentRequest
from app.services import assessment_service


def test_trace_failure_rolls_back_response_and_bkt_state(
    client, user_factory, questions, db_session: Session, monkeypatch
):
    question = sorted(questions, key=lambda item: item.id)[0]
    user_data, _ = user_factory()
    user = db_session.get(User, user_data["id"])
    assert user is not None

    def exploding_trace(**_kwargs):
        raise RuntimeError("simulated trace insertion failure")

    monkeypatch.setattr(assessment_service, "BKTTrace", exploding_trace)

    payload = SubmitAssessmentRequest(
        question_id=question.id,
        answer=question.answer.expected,
        request_id=uuid.uuid4(),
    )
    with pytest.raises(RuntimeError, match="simulated trace insertion failure"):
        assessment_service.submit_answer(db_session, user, payload)

    db_session.expire_all()
    assert db_session.query(Response).filter(Response.user_id == user.id).count() == 0
    assert db_session.query(BKTState).filter(BKTState.user_id == user.id).count() == 0
    assert db_session.query(BKTTrace).filter(BKTTrace.user_id == user.id).count() == 0
