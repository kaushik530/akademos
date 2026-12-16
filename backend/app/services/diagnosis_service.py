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
from app.schemas.diagnosis import (
    DiagnosisFindingResponse,
    DiagnosisResponse,
    TargetEvidenceResponse,
)
from app.services.assessment_service import (
    answered_question_ids,
    load_question_bank,
    to_public_question,
)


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


def _diagnose_with_evidence(
    db: Session,
    user_id: int,
    target_kc: str,
    config: DiagnosisConfig,
) -> tuple[DiagnosisResult, dict[str, EvidenceSummary]]:
    evidence = build_evidence_summaries(db, user_id)
    probe_pool, answered = build_probe_pool(db, user_id)
    result = diagnose(
        load_graph(),
        target_kc,
        evidence=evidence,
        probe_pool=probe_pool,
        answered_question_ids=answered,
        config=config,
    )
    return result, evidence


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
    result, _evidence = _diagnose_with_evidence(db, user_id, target_kc, config)
    return result


def get_diagnosis_response(
    db: Session,
    user_id: int,
    target_kc: str,
    config: DiagnosisConfig = DiagnosisConfig(),
) -> DiagnosisResponse:
    """Adapter that serializes the existing pure diagnosis result for the API.

    Read-only: performs no writes and reuses the existing public question
    serializer for probes so answer keys/explanations never leave the backend.
    """
    result, evidence = _diagnose_with_evidence(db, user_id, target_kc, config)

    questions_by_id = {question.id: question for question in load_question_bank()}
    probes = [
        to_public_question(questions_by_id[question_id])
        for question_id in result.recommended_probes
    ]

    target_summary = evidence.get(target_kc)
    target_evidence = None
    if target_summary is not None:
        target_evidence = TargetEvidenceResponse(
            label=target_summary.label,
            total_answers=target_summary.total_answers,
            correct_answers=target_summary.correct_answers,
            wrong_answers=target_summary.wrong_answers,
        )

    findings = [
        DiagnosisFindingResponse(
            kc_id=finding.kc_id,
            state=finding.state,
            distance=finding.distance,
            is_soft_path=finding.is_soft_path,
            path=list(finding.path),
            reasons=list(finding.reasons),
            total_answers=finding.total_answers,
            correct_answers=finding.correct_answers,
            wrong_answers=finding.wrong_answers,
        )
        for finding in result.findings
    ]

    return DiagnosisResponse(
        target_kc=result.target_kc,
        outcome=result.outcome,
        primary_root_kc=result.primary_root,
        target_evidence=target_evidence,
        findings=findings,
        recommended_probes=probes,
        further_investigation_possible=bool(probes),
        reasons=list(result.reasons),
    )
