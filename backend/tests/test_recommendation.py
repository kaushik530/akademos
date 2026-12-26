from app.algorithms.labels import LABEL_LOOKS_SOLID, LABEL_NEEDS_PRACTICE, LABEL_NO_EVIDENCE, LABEL_UNCLEAR
from app.algorithms.recommendation import ConceptCandidate, rank_candidates


def candidate(kc_id, order, label=LABEL_NO_EVIDENCE, *, stage=1, completed=False, hard=()):
    return ConceptCandidate(kc_id, order, stage, label, 0, completed, hard)


def test_ranking_is_deterministic_and_stage_order_breaks_ties():
    values = [candidate("TREE", 4, stage=2), candidate("ARR", 0), candidate("REC", 2)]
    first = rank_candidates(values)
    second = rank_candidates(list(reversed(values)))
    assert [item.kc_id for item in first] == [item.kc_id for item in second]
    assert [item.kc_id for item in first] == ["ARR", "REC", "TREE"]


def test_confirmed_hard_prerequisite_gap_ranks_first():
    values = [
        candidate("ARR", 0),
        candidate("HEAP", 7, LABEL_LOOKS_SOLID, stage=3, hard=("ARR",)),
        candidate("REC", 2, LABEL_NEEDS_PRACTICE),
    ]
    ranked = rank_candidates(values)
    assert ranked[0].kc_id == "HEAP"
    assert ranked[0].action == "review"
    assert "ARR" in ranked[0].reason


def test_no_evidence_is_assessment_not_a_mastery_gap():
    result = rank_candidates([candidate("ARR", 0)])[0]
    assert result.action == "assessment"
    assert "evidence" in result.reason


def test_completed_lesson_does_not_imply_mastery():
    result = rank_candidates([candidate("ARR", 0, LABEL_NEEDS_PRACTICE, completed=True)])[0]
    assert result.action == "review"


def test_unclear_evidence_requires_more_assessment():
    result = rank_candidates([candidate("ARR", 0, LABEL_UNCLEAR)])[0]
    assert result.action == "assessment"
