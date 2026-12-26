from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.algorithms.bkt import (
    ASSUMED_BKT_PARAMS,
    BKT_PARAMETER_VERSION,
    update_bkt,
)
from app.algorithms.labels import LABEL_NO_EVIDENCE, classify_kc_label
from app.content.graph import load_graph
from app.content.questions import QuestionRecord, load_questions
from app.models.bkt import BKTState, BKTTrace
from app.models.learner_preferences import LearnerPreferences
from app.models.response import Response
from app.models.user import User
from app.schemas.assessment import (
    AssessmentQuestionResponse,
    PublicQuestion,
    PublicQuestionOption,
    SubmitAssessmentRequest,
    SubmitAssessmentResponse,
)


class AssessmentError(Exception):
    status_code = 400


class QuestionNotFoundError(AssessmentError):
    status_code = 404


class InvalidAnswerError(AssessmentError):
    status_code = 400


class AlreadyAnsweredError(AssessmentError):
    status_code = 409


class RequestIdConflictError(AssessmentError):
    status_code = 409


class SubmissionConflictError(AssessmentError):
    status_code = 409


def load_question_bank() -> list[QuestionRecord]:
    """Load and validate the canonical bank on every request (content is small)."""
    return load_questions()


# Curriculum scope from Day 4: ``fundamentals`` covers the eight foundational
# KCs, while ``interview_ready`` covers all ten. The two target KCs (DP and
# DIJK) are excluded from fundamentals retrieval; no other track filtering is
# applied today (unset preferences preserve the full-bank behavior).
FUNDAMENTALS_EXCLUDED_KCS = frozenset({"DP", "DIJK"})


def _ordered_questions(questions: list[QuestionRecord]) -> list[QuestionRecord]:
    """Order questions by curriculum KC order, then ID (deterministic).

    The canonical KC declaration order in ``content/graph.json`` is already a
    topological order of the prerequisite edges, so prerequisites precede the
    targets that depend on them (e.g. GRAPH/HEAP before DIJK, MEMO/ARR before DP).
    """
    kc_order = {kc.id: index for index, kc in enumerate(load_graph().kcs)}
    return sorted(
        questions,
        key=lambda question: (kc_order.get(question.kc, len(kc_order)), question.id),
    )


def _desired_depth(db: Session, user_id: int) -> str | None:
    preferences = (
        db.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user_id)
        .one_or_none()
    )
    return preferences.desired_depth if preferences is not None else None


def _allowed_for_depth(question: QuestionRecord, desired_depth: str | None) -> bool:
    if desired_depth == "fundamentals":
        return question.kc not in FUNDAMENTALS_EXCLUDED_KCS
    return True


def answered_question_ids(db: Session, user_id: int) -> set[str]:
    rows = (
        db.query(Response.question_id)
        .filter(Response.user_id == user_id)
        .all()
    )
    return {row[0] for row in rows}


def select_next_question(
    db: Session,
    user_id: int,
    questions: list[QuestionRecord] | None = None,
) -> QuestionRecord | None:
    """Return the first unseen question allowed for the learner's track, or None."""
    bank = _ordered_questions(questions if questions is not None else load_question_bank())
    answered = answered_question_ids(db, user_id)
    desired_depth = _desired_depth(db, user_id)
    for question in bank:
        if not _allowed_for_depth(question, desired_depth):
            continue
        if question.id not in answered:
            return question
    return None


def to_public_question(question: QuestionRecord) -> PublicQuestion:
    """Serialize only learner-safe fields; never include answer/explanation."""
    options = None
    if question.format == "mcq" and question.options:
        options = [
            PublicQuestionOption(id=option.id, text=option.text)
            for option in question.options
        ]
    return PublicQuestion(
        id=question.id,
        primary_kc=question.kc,
        tagged_kcs=list(question.also),
        kind=question.kind,
        format=question.format,
        stem=question.stem,
        options=options,
    )


def get_next_question(db: Session, user: User) -> AssessmentQuestionResponse:
    question = select_next_question(db, user.id)
    return AssessmentQuestionResponse(
        done=question is None,
        question=to_public_question(question) if question is not None else None,
    )


def _normalize_text(value: str) -> str:
    """Deterministic whitespace + case normalization for typed answers."""
    return " ".join(value.strip().split()).casefold()


def grade_answer(question: QuestionRecord, submitted_answer: str) -> bool:
    """Grade one answer on the server against the backend-only key."""
    if question.format == "mcq":
        option_ids = {option.id for option in (question.options or [])}
        answer = submitted_answer.strip()
        if answer not in option_ids:
            raise InvalidAnswerError(
                f"Answer {answer!r} is not a valid option for question {question.id!r}."
            )
        return answer == question.answer.expected

    answer = _normalize_text(submitted_answer)
    if not answer:
        raise InvalidAnswerError("Typed answers must not be blank.")
    accepted = {_normalize_text(question.answer.expected)}
    accepted.update(_normalize_text(variant) for variant in question.answer.accepted_variants)
    return answer in accepted


def _result_for_response(
    db: Session,
    question: QuestionRecord,
    response: Response,
    questions: list[QuestionRecord],
) -> SubmitAssessmentResponse:
    trace = db.query(BKTTrace).filter(BKTTrace.response_id == response.id).first()
    if trace is not None:
        label = trace.label_after
    else:
        # Defensive fallback for older/corrupt rows; normal submissions always
        # write a trace in the same transaction.
        state = (
            db.query(BKTState)
            .filter(BKTState.user_id == response.user_id, BKTState.kc_id == response.primary_kc)
            .first()
        )
        label = (
            classify_kc_label(state.p_known, state.total_answers)
            if state is not None
            else LABEL_NO_EVIDENCE
        )

    next_question = select_next_question(db, response.user_id, questions=questions)
    misconception_feedback = None
    if not response.correct and question.format == "mcq":
        selected_option = next(
            (option for option in (question.options or []) if option.id == response.answer),
            None,
        )
        misconception_feedback = selected_option.feedback if selected_option else None
    return SubmitAssessmentResponse(
        question_id=response.question_id,
        correct=response.correct,
        explanation=question.explanation,
        label=label,
        next="question" if next_question is not None else "done",
        misconception_feedback=misconception_feedback,
    )


def submit_answer(
    db: Session,
    user: User,
    payload: SubmitAssessmentRequest,
) -> SubmitAssessmentResponse:
    """Grade, persist, and apply exactly one primary-KC BKT update atomically."""
    questions = load_question_bank()
    question = next((item for item in questions if item.id == payload.question_id), None)
    if question is None:
        raise QuestionNotFoundError(f"Unknown question ID: {payload.question_id!r}.")

    submitted = payload.answer.strip()

    try:
        existing = (
            db.query(Response)
            .filter(
                Response.user_id == user.id,
                Response.request_id == payload.request_id,
            )
            .first()
        )
        if existing is not None:
            if existing.question_id != question.id or existing.answer != submitted:
                raise RequestIdConflictError(
                    "This request_id was already used with a different payload."
                )
            return _result_for_response(db, question, existing, questions)

        already = (
            db.query(Response)
            .filter(
                Response.user_id == user.id,
                Response.question_id == question.id,
            )
            .first()
        )
        if already is not None:
            raise AlreadyAnsweredError("This question has already been answered.")

        correct = grade_answer(question, submitted)

        state = (
            db.query(BKTState)
            .filter(BKTState.user_id == user.id, BKTState.kc_id == question.kc)
            .with_for_update()
            .first()
        )
        prior = state.p_known if state is not None else ASSUMED_BKT_PARAMS.p_l0
        new_total = (state.total_answers if state is not None else 0) + 1
        updated = update_bkt(prior, correct=correct, question_format=question.format)
        label = classify_kc_label(updated, new_total)

        response = Response(
            user_id=user.id,
            question_id=question.id,
            primary_kc=question.kc,
            tagged_kcs=list(question.also),
            answer=submitted,
            correct=correct,
            request_id=payload.request_id,
        )
        db.add(response)
        db.flush()

        if state is None:
            state = BKTState(
                user_id=user.id,
                kc_id=question.kc,
                p_known=updated,
                total_answers=1,
                correct_answers=int(correct),
                wrong_answers=int(not correct),
                parameter_version=BKT_PARAMETER_VERSION,
            )
            db.add(state)
        else:
            state.p_known = updated
            state.total_answers = new_total
            state.correct_answers += int(correct)
            state.wrong_answers += int(not correct)
            state.parameter_version = BKT_PARAMETER_VERSION

        db.add(
            BKTTrace(
                response_id=response.id,
                user_id=user.id,
                kc_id=question.kc,
                p_before=prior,
                p_after=updated,
                label_after=label,
                parameter_version=BKT_PARAMETER_VERSION,
            )
        )

        db.commit()
        return _result_for_response(db, question, response, questions)

    except IntegrityError as exc:
        # Uniqueness constraints protect idempotency and one-answer-per-question
        # even when two requests race. Resolve what actually won.
        db.rollback()
        existing = (
            db.query(Response)
            .filter(
                Response.user_id == user.id,
                Response.request_id == payload.request_id,
            )
            .first()
        )
        if existing is not None:
            if existing.question_id != question.id or existing.answer != submitted:
                raise RequestIdConflictError(
                    "This request_id was already used with a different payload."
                ) from exc
            return _result_for_response(db, question, existing, questions)

        already = (
            db.query(Response)
            .filter(
                Response.user_id == user.id,
                Response.question_id == question.id,
            )
            .first()
        )
        if already is not None:
            raise AlreadyAnsweredError("This question has already been answered.") from exc
        raise SubmissionConflictError(
            "The submission conflicted with another request; please retry."
        ) from exc
    except Exception:
        db.rollback()
        raise
