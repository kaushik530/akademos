from __future__ import annotations

from pathlib import Path
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.diagnosis import STATE_INCONCLUSIVE  # noqa: E402
from app.services.diagnosis_service import diagnose_learner  # noqa: E402


def _wrong_option(question) -> str:
    correct_id = question.answer.expected
    return next(o.id for o in question.options if o.id != correct_id)


def test_diagnosis_from_persisted_evidence(client, user_factory, db_session, questions):
    user, headers = user_factory()
    memo_diag = sorted(
        (q for q in questions if q.kc == "MEMO" and q.kind == "diagnostic"),
        key=lambda q: q.id,
    )
    # Answer both MEMO diagnostic questions incorrectly via the real API.
    # MEMO-DIAG-01 is typed, MEMO-DIAG-02 is MCQ.
    for question in memo_diag:
        answer = "definitely-wrong" if question.format == "typed" else _wrong_option(question)
        resp = client.post(
            "/api/assessments/submit",
            json={"question_id": question.id, "answer": answer, "request_id": str(uuid.uuid4())},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["correct"] is False

    result = diagnose_learner(db_session, user["id"], "MEMO")

    # Target struggled twice; REC (its hard prerequisite) has no evidence yet,
    # so the finding must be inconclusive with REC probes recommended --
    # missing evidence must never be reported as a confirmed gap.
    rec = result.finding_for("REC")
    assert rec is not None
    assert rec.state == STATE_INCONCLUSIVE
    assert "missing_evidence" in rec.reasons
    assert result.recommended_probes
    assert all(p.startswith("REC") for p in result.recommended_probes)
    # Already-answered MEMO probes are never re-recommended.
    assert not any(p in {q.id for q in memo_diag} for p in result.recommended_probes)
