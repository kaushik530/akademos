from __future__ import annotations

from sqlalchemy.orm import Session

from app.algorithms.diagnosis import (
    DiagnosisConfig,
    DiagnosisResult,
    EvidenceSummary,
    ResponseEvidence,
    diagnose,
)
from app.content.graph import load_graph
from app.models.bkt import BKTState
from app.models.response import Response
from app.services.assessment_service import answered_question_ids, load_question_bank


def build_evidence_summaries(
    db: Session, user_id: int
) -> dict[str, EvidenceSummary]:
    """Build primary-KC evidence from persisted BKT state and responses.

    Tagged KCs stored on a response are deliberately ignored: only the
    primary KC ever received a BKT update for that response.
    """
    states = {
        state.kc_id: state
        for state in db.query(BKTState).filter(BKTState.user_id == user_id).all()
    }
    responses_by_kc: dict[str, list[ResponseEvidence]] = {}
    rows = (
        db.query(Response)
        .filter(Response.user_id == user_id)
        .order_by(Response.submitted_at, Response.id)
        .all()
    )
    for row in rows:
        responses_by_kc.setdefault(row.primary_kc, []).append(
            ResponseEvidence(question_id=row.question_id, correct=bool(row.correct))
        )

    summaries: dict[str, EvidenceSummary] = {}
    for kc_id in set(states) | set(responses_by_kc):
        state = states.get(kc_id)
        kc_responses = tuple(responses_by_kc.get(kc_id, ()))
        if state is not None:
            summaries[kc_id] = EvidenceSummary(
                kc_id=kc_id,
                p_known=state.p_known,
                total_answers=state.total_answers,
                correct_answers=state.correct_answers,
                wrong_answers=state.wrong_answers,
                responses=kc_responses,
            )
        else:
            # Responses without BKT state should not occur in normal flow;
            # surface counts without inventing a probability.
            summaries[kc_id] = EvidenceSummary(
                kc_id=kc_id,
                p_known=None,
                total_answers=len(kc_responses),
                correct_answers=sum(1 for r in kc_responses if r.correct),
                wrong_answers=sum(1 for r in kc_responses if not r.correct),
                responses=kc_responses,
            )
    return summaries


def build_probe_pool(
    db: Session, user_id: int
) -> tuple[dict[str, tuple[str, ...]], set[str]]:
    """Map each KC to its unanswered diagnostic question IDs, ID-ordered."""
    answered = answered_question_ids(db, user_id)
    pool: dict[str, list[str]] = {}
    for question in sorted(load_question_bank(), key=lambda q: q.id):
        if question.kind != "diagnostic" or question.id in answered:
            continue
        pool.setdefault(question.kc, []).append(question.id)
    return {kc_id: tuple(ids) for kc_id, ids in pool.items()}, answered


def diagnose_learner(
    db: Session,
    user_id: int,
    target_kc: str,
    config: DiagnosisConfig = DiagnosisConfig(),
) -> DiagnosisResult:
    """Compute a prerequisite diagnosis on demand from persisted evidence.

    No diagnosis state is persisted; the result is reproducible from the
    response/BKT rows, the canonical graph, and the question bank.
    """
    evidence = build_evidence_summaries(db, user_id)
    probe_pool, answered = build_probe_pool(db, user_id)
    return diagnose(
        load_graph(),
        target_kc,
        evidence=evidence,
        probe_pool=probe_pool,
        answered_question_ids=answered,
        config=config,
    )
