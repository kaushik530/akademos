from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.content.graph import load_graph  # noqa: E402
from app.content.questions import (  # noqa: E402
    DEFAULT_QUESTIONS_DIR,
    QuestionValidationError,
    load_questions,
    validate_questions_data,
)


def _raw_canonical_questions() -> list[dict]:
    items = []
    for path in sorted(DEFAULT_QUESTIONS_DIR.glob("*.json")):
        items.extend(json.loads(path.read_text(encoding="utf-8")))
    return items


def test_canonical_questions_load_and_meet_day2_allocation():
    graph = load_graph()
    questions = load_questions(graph=graph)
    assert len(questions) == 28
    assert len({q.id for q in questions}) == 28

    groups = {
        kc: [q for q in questions if q.kc == kc]
        for kc in ("REC", "MEMO", "ARR", "STKQ")
    }
    for kc, group in groups.items():
        assert len(group) == 5, kc
        assert sum(1 for q in group if q.kind == "diagnostic") == 2, kc
        assert sum(1 for q in group if q.kind == "guided") == 1, kc
        assert sum(1 for q in group if q.kind == "reassess") == 2, kc

    # Day 6: two diagnostic items per newly covered KC (DP/DIJK targets and
    # GRAPH/HEAP prerequisites for Dijkstra). Guided/reassess items were not
    # authored for these KCs; this limitation is documented in Day 6 docs.
    for kc in ("DP", "DIJK", "GRAPH", "HEAP"):
        group = [q for q in questions if q.kc == kc]
        assert len(group) == 2, kc
        assert all(q.kind == "diagnostic" for q in group), kc
        assert {q.format for q in group} == {"typed", "mcq"}, kc

    typed_count = sum(1 for q in questions if q.format == "typed")
    assert typed_count >= 10

    new_questions = [q for q in questions if q.kc in {"ARR", "STKQ"}]
    assert len(new_questions) == 10
    assert sum(1 for q in new_questions if q.format == "typed") >= 5

    # Reassessment stems must be distinct from diagnostic/guided stems
    non_reassess_stems = {q.stem.strip().lower() for q in questions if q.kind != "reassess"}
    reassess_stems = {q.stem.strip().lower() for q in questions if q.kind == "reassess"}
    assert non_reassess_stems.isdisjoint(reassess_stems)

    # Review status must honestly reflect pending peer review
    assert all(q.reviewed_by is None for q in questions)
    assert all("pending" in q.review_status for q in questions)


def test_questions_reject_unknown_kcs_and_duplicates():
    graph = load_graph()
    valid_kcs = graph.kc_ids

    raw_bad_primary = _raw_canonical_questions()
    raw_bad_primary[0]["kc"] = "UNKNOWN"
    with pytest.raises(QuestionValidationError, match="unknown primary KC"):
        validate_questions_data(raw_bad_primary, valid_kcs)

    raw_bad_secondary = _raw_canonical_questions()
    raw_bad_secondary[0]["also"] = ["NOT_A_KC"]
    with pytest.raises(QuestionValidationError, match="unknown secondary KC"):
        validate_questions_data(raw_bad_secondary, valid_kcs)

    raw_dup_id = _raw_canonical_questions()
    raw_dup_id.append(copy.deepcopy(raw_dup_id[0]))
    with pytest.raises(QuestionValidationError, match="Duplicate question ID"):
        validate_questions_data(raw_dup_id, valid_kcs)


def test_questions_reject_invalid_mcq_and_typed_records():
    graph = load_graph()
    valid_kcs = graph.kc_ids

    raw_3_opts = _raw_canonical_questions()
    mcq_idx = next(i for i, q in enumerate(raw_3_opts) if q["format"] == "mcq")
    raw_3_opts[mcq_idx]["options"] = raw_3_opts[mcq_idx]["options"][:3]
    with pytest.raises(QuestionValidationError, match="exactly 4 options"):
        validate_questions_data(raw_3_opts, valid_kcs)

    raw_bad_key = _raw_canonical_questions()
    raw_bad_key[mcq_idx]["answer"]["expected"] = "z"
    with pytest.raises(QuestionValidationError, match="does not match any option ID"):
        validate_questions_data(raw_bad_key, valid_kcs)

    raw_bad_kind = _raw_canonical_questions()
    raw_bad_kind[0]["kind"] = "warmup"
    with pytest.raises(QuestionValidationError):
        validate_questions_data(raw_bad_kind, valid_kcs)

    raw_bad_format = _raw_canonical_questions()
    raw_bad_format[0]["format"] = "code_runner"
    with pytest.raises(QuestionValidationError):
        validate_questions_data(raw_bad_format, valid_kcs)

    raw_empty_typed = _raw_canonical_questions()
    typed_idx = next(i for i, q in enumerate(raw_empty_typed) if q["format"] == "typed")
    raw_empty_typed[typed_idx]["answer"]["expected"] = "   "
    with pytest.raises(QuestionValidationError):
        validate_questions_data(raw_empty_typed, valid_kcs)


def test_questions_reject_duplicate_option_ids_and_missing_answer():
    graph = load_graph()
    valid_kcs = graph.kc_ids

    raw_dup_options = _raw_canonical_questions()
    mcq_idx = next(i for i, q in enumerate(raw_dup_options) if q["format"] == "mcq")
    raw_dup_options[mcq_idx]["options"][1]["id"] = raw_dup_options[mcq_idx]["options"][0]["id"]
    with pytest.raises(QuestionValidationError, match="duplicate option IDs"):
        validate_questions_data(raw_dup_options, valid_kcs)

    raw_missing_answer = _raw_canonical_questions()
    del raw_missing_answer[0]["answer"]
    with pytest.raises(QuestionValidationError, match="Invalid question schema"):
        validate_questions_data(raw_missing_answer, valid_kcs)


def test_question_loader_rejects_malformed_files(tmp_path):
    graph = load_graph()

    not_a_list = tmp_path / "not-a-list.json"
    not_a_list.write_text('{"questions": []}', encoding="utf-8")
    with pytest.raises(QuestionValidationError, match="must contain a JSON list"):
        load_questions(paths=not_a_list, graph=graph)

    malformed = tmp_path / "malformed-questions.json"
    malformed.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(QuestionValidationError, match="Malformed JSON"):
        load_questions(paths=malformed, graph=graph)
