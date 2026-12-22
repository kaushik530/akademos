from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.labels import (  # noqa: E402
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
)
from app.algorithms.bkt import ASSUMED_BKT_PARAMS, update_bkt  # noqa: E402
from app.algorithms.diagnosis import (  # noqa: E402
    OUTCOME_INSUFFICIENT_EVIDENCE,
    OUTCOME_NO_STRUGGLE,
    OUTCOME_ROOT_GAP_CONFIRMED,
    OUTCOME_SUSPECTED_ROOT,
    OUTCOME_TARGET_ITSELF,
    STATE_CONFIRMED,
    STATE_INCONCLUSIVE,
    STATE_REJECTED,
    STATE_SUSPECTED,
    DiagnosisError,
    EvidenceSummary,
    ResponseEvidence,
    classify_gap_state,
    diagnose,
)
from app.content.graph import PrerequisiteGraph, load_graph  # noqa: E402

GRAPH = load_graph()

POOL = {
    "ARR": ("ARR-DIAG-01", "ARR-DIAG-02"),
    "REC": ("REC-DIAG-01", "REC-DIAG-02"),
    "STKQ": ("STKQ-DIAG-01", "STKQ-DIAG-02"),
    "MEMO": ("MEMO-DIAG-01", "MEMO-DIAG-02"),
    "GRAPH": (),
    "HEAP": (),
    "TREE": (),
}


def ev(kc: str, pattern: str, fmt: str = "mcq") -> EvidenceSummary:
    """Explicit fixture: run a literal C/W pattern through the real BKT update."""
    p = ASSUMED_BKT_PARAMS.p_l0
    responses = []
    for i, ch in enumerate(pattern):
        correct = ch == "C"
        p = update_bkt(p, correct=correct, question_format=fmt)
        responses.append(ResponseEvidence(question_id=f"{kc}-Q{i}", correct=correct))
    return EvidenceSummary(
        kc_id=kc,
        p_known=p,
        total_answers=len(pattern),
        correct_answers=pattern.count("C"),
        wrong_answers=pattern.count("W"),
        responses=tuple(responses),
    )


def ev_mixed(kc: str, steps: list[tuple[bool, str]]) -> EvidenceSummary:
    """Explicit fixture for mixed-format sequences in submission order."""
    p = ASSUMED_BKT_PARAMS.p_l0
    responses = []
    for i, (correct, fmt) in enumerate(steps):
        p = update_bkt(p, correct=correct, question_format=fmt)
        responses.append(ResponseEvidence(question_id=f"{kc}-Q{i}", correct=correct))
    return EvidenceSummary(
        kc_id=kc,
        p_known=p,
        total_answers=len(steps),
        correct_answers=sum(1 for correct, _ in steps if correct),
        wrong_answers=sum(1 for correct, _ in steps if not correct),
        responses=tuple(responses),
    )


def target_wrong(kc: str = "DP") -> EvidenceSummary:
    return ev(kc, "W")


# 1/2. No prior evidence; missing BKT state is not a gap.
def test_no_evidence_anywhere_is_insufficient_not_a_gap():
    result = diagnose(GRAPH, "DP", evidence={"DP": target_wrong()}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.finding_for("MEMO").state == STATE_INCONCLUSIVE
    assert result.finding_for("ARR").state == STATE_INCONCLUSIVE
    assert "bank_missing" not in result.finding_for("MEMO").reasons  # pool exists
    assert result.recommended_probes == (
        "ARR-DIAG-01", "ARR-DIAG-02", "MEMO-DIAG-01", "MEMO-DIAG-02",
    )


def test_missing_target_evidence_is_insufficient_not_no_struggle():
    result = diagnose(GRAPH, "DP")
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert "missing_evidence" in result.reasons
    # Explicit signal still works when no evidence exists.
    assert diagnose(GRAPH, "DP", target_struggle=False).outcome == OUTCOME_NO_STRUGGLE


def test_missing_bkt_state_classifies_inconclusive():
    state, reasons = classify_gap_state(None)
    assert state == STATE_INCONCLUSIVE
    assert "missing_evidence" in reasons
    orphan = EvidenceSummary(kc_id="ARR", p_known=None, total_answers=0, correct_answers=0, wrong_answers=0)
    assert classify_gap_state(orphan)[0] == STATE_INCONCLUSIVE


# 3/4. Incorrect vs correct target answer.
def test_correct_target_is_no_struggle():
    result = diagnose(GRAPH, "DP", evidence={"DP": ev("DP", "CC"), "MEMO": ev("MEMO", "WW")})
    assert result.outcome == OUTCOME_NO_STRUGGLE
    assert result.findings == ()


def test_incorrect_target_triggers_investigation():
    result = diagnose(GRAPH, "DP", evidence={"DP": target_wrong(), "MEMO": ev("MEMO", "CC"), "ARR": ev("ARR", "CC")})
    assert result.outcome == OUTCOME_TARGET_ITSELF


def test_explicit_target_struggle_with_only_helpful_evidence_stays_inconclusive():
    result = diagnose(GRAPH, "DP", evidence={"MEMO": ev("MEMO", "WW")}, target_struggle=True)
    # Memoization is helpful for DP, but not a mandatory prerequisite.
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.finding_for("MEMO").state == STATE_CONFIRMED
    assert result.finding_for("MEMO").is_soft_path
    assert result.primary_root is None


# 5/6/7/8. Suspected / multiple / confirmed / rejected prerequisites.
def test_single_wrong_prerequisite_is_suspected_not_confirmed():
    assert classify_gap_state(ev("MEMO", "W"))[0] == STATE_SUSPECTED
    result = diagnose(GRAPH, "DP", evidence={"DP": target_wrong(), "MEMO": ev("MEMO", "W"), "ARR": ev("ARR", "CC")})
    assert result.outcome == OUTCOME_SUSPECTED_ROOT
    assert result.primary_root == "MEMO"


def test_multiple_suspected_prerequisites_ordered_deterministically():
    result = diagnose(
        GRAPH, "DP",
        evidence={"DP": target_wrong(), "MEMO": ev("MEMO", "W"), "ARR": ev("ARR", "W")},
        probe_pool=POOL,
    )
    assert result.primary_root == "ARR"
    suspected = [f.kc_id for f in result.findings if f.state == STATE_SUSPECTED]
    assert set(suspected) == {"ARR", "MEMO"}
    # MEMO is suspected, so its deeper prerequisite REC is reached and probed too.
    assert result.finding_for("REC").state == STATE_INCONCLUSIVE
    assert result.recommended_probes == (
        "ARR-DIAG-01", "MEMO-DIAG-01", "REC-DIAG-01", "REC-DIAG-02",
    )


def test_confirmed_gap_dp_walkthrough():
    result = diagnose(
        GRAPH, "DP",
        evidence={"DP": target_wrong(), "MEMO": ev("MEMO", "WW"), "ARR": ev("ARR", "CC"), "REC": ev("REC", "CC")},
        probe_pool=POOL,
    )
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.primary_root is None
    assert result.finding_for("MEMO").state == STATE_CONFIRMED
    assert result.finding_for("MEMO").is_soft_path
    # REC is a required prerequisite of MEMO, but the full path to DP is helpful,
    # so it must not be promoted to a required root for DP.
    assert result.finding_for("REC").state == STATE_REJECTED
    assert result.finding_for("REC").distance == 2
    assert result.finding_for("REC").is_soft_path
    assert result.finding_for("REC").path == ("DP", "MEMO", "REC")


def test_deeper_confirmed_prerequisite_is_named_root():
    result = diagnose(
        GRAPH, "DP",
        evidence={
            "DP": target_wrong(),
            "MEMO": ev("MEMO", "WW"),
            "ARR": ev("ARR", "CC"),
            "REC": ev("REC", "WW"),
        },
        probe_pool=POOL,
    )
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    # A confirmed optional path is informative, but cannot become a required root.
    assert result.primary_root is None
    assert result.finding_for("MEMO").state == STATE_CONFIRMED
    assert result.finding_for("MEMO").is_soft_path
    assert result.finding_for("REC").state == STATE_CONFIRMED
    assert result.finding_for("REC").is_soft_path


def test_rejected_gap_looks_solid():
    assert classify_gap_state(ev("ARR", "CC"))[0] == STATE_REJECTED


# 9. Conflicting evidence.
def test_conflicting_evidence_downgrades_confirmation():
    # CCCWWW (MCQ): label needs_practice (p~0.296) but correct==wrong -> suspected, not confirmed.
    state, reasons = classify_gap_state(ev("ARR", "CCCWWW"))
    assert state == STATE_SUSPECTED
    assert "conflicting_evidence" in reasons
    # WC (typed): label looks_solid despite one wrong -> not rejected while
    # evidence conflicts; stays inconclusive with the conflict recorded.
    state2, reasons2 = classify_gap_state(ev("ARR", "WC", fmt="typed"))
    assert state2 == STATE_INCONCLUSIVE
    assert "conflicting_evidence" in reasons2
    # Single correct is inconclusive (label no_evidence), never proof/rejection.
    assert classify_gap_state(ev("ARR", "C"))[0] == STATE_INCONCLUSIVE


# 10. Soft prerequisite handling (Dijkstra walkthrough).
def test_dijkstra_soft_path_does_not_block_and_missing_bank_is_honest():
    result = diagnose(
        GRAPH, "DIJK",
        evidence={
            "DIJK": target_wrong("DIJK"),
            "HEAP": ev("HEAP", "W"),
            "ARR": ev("ARR", "CC"),
            # GRAPH: no evidence at all; TREE: no evidence (soft path via HEAP)
        },
        probe_pool=POOL,
    )
    assert result.finding_for("HEAP").state == STATE_SUSPECTED
    assert result.finding_for("ARR").state == STATE_REJECTED
    assert result.finding_for("GRAPH").state == STATE_INCONCLUSIVE
    assert "bank_missing" in result.finding_for("GRAPH").reasons
    tree = result.finding_for("TREE")
    assert tree is not None and tree.is_soft_path and tree.state == STATE_INCONCLUSIVE
    # HEAP is a useful implementation route, not a required Dijkstra prerequisite.
    # GRAPH is the required path and remains inconclusive, so optional suspicion
    # must not override the missing hard-path evidence.
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.primary_root is None


def test_soft_suspicion_only_named_when_hard_paths_resolve():
    result = diagnose(
        GRAPH, "DIJK",
        evidence={
            "DIJK": target_wrong("DIJK"),
            "GRAPH": ev("GRAPH", "CC"),
            "HEAP": ev("HEAP", "W"),
            "ARR": ev("ARR", "CC"),
            "STKQ": ev("STKQ", "CC"),
            "TREE": ev("TREE", "W"),
        },
        probe_pool=POOL,
    )
    assert result.finding_for("TREE").is_soft_path
    assert result.finding_for("TREE").state == STATE_SUSPECTED


# 11. Transitive prerequisites are not auto-tested.
def test_transitive_prereq_skipped_when_immediate_rejected():
    result = diagnose(
        GRAPH, "DP",
        evidence={"DP": target_wrong(), "MEMO": ev("MEMO", "CC"), "ARR": ev("ARR", "W")},
        probe_pool=POOL,
    )
    # MEMO rejected -> its prerequisite REC is never investigated.
    assert result.finding_for("REC") is None


# 12. Invalid / cyclic graph handling.
def test_unknown_target_and_evidence_kc_raise():
    with pytest.raises(DiagnosisError, match="Unknown target KC"):
        diagnose(GRAPH, "NOPE")
    with pytest.raises(DiagnosisError, match="unknown"):
        diagnose(GRAPH, "DP", evidence={"NOPE": ev("ARR", "CC")}, target_struggle=True)


def test_cyclic_hand_built_graph_raises():
    raw = {
        "kcs": [
            {"id": kc, "name": kc, "area": "x", "difficulty": 1, "minutes": 10, "objective": "o"}
            for kc in ("A", "B", "C")
        ],
        "stages": [{"id": 1, "title": "Stage", "description": "Description", "kcs": ["A", "B", "C"]}],
        "edges": [
            {"from": "A", "to": "B", "type": "hard", "rationale": "r", "source": "s", "review": "r"},
            {"from": "B", "to": "C", "type": "hard", "rationale": "r", "source": "s", "review": "r"},
            {"from": "C", "to": "A", "type": "hard", "rationale": "r", "source": "s", "review": "r"},
        ],
    }
    cyclic = PrerequisiteGraph.model_validate(raw)  # bypasses load-time DAG validation
    with pytest.raises(DiagnosisError, match="cycle"):
        diagnose(cyclic, "C", target_struggle=True)


# 13. Insufficient evidence: unclear without wrong majority, single correct.
def test_unclear_without_wrong_majority_is_inconclusive():
    assert classify_gap_state(ev("ARR", "CW"))[0] == STATE_INCONCLUSIVE  # MCQ unclear, 1-1


# 14. Already-answered diagnostic questions are never re-probed.
def test_probes_exclude_answered_questions():
    evidence = {"DP": target_wrong(), "MEMO": ev("MEMO", "W"), "ARR": ev("ARR", "CC")}
    result = diagnose(
        GRAPH, "DP", evidence=evidence, probe_pool=POOL,
        answered_question_ids={"MEMO-DIAG-01"},
    )
    assert "MEMO-DIAG-01" not in result.recommended_probes
    assert "MEMO-DIAG-02" in result.recommended_probes


def test_all_probes_answered_is_annotated():
    evidence = {"DP": target_wrong(), "MEMO": ev("MEMO", "W"), "ARR": ev("ARR", "CC")}
    result = diagnose(
        GRAPH, "DP", evidence=evidence, probe_pool=POOL,
        answered_question_ids={"MEMO-DIAG-01", "MEMO-DIAG-02"},
    )
    assert "all_probes_answered" in result.finding_for("MEMO").reasons
    assert not any(p.startswith("MEMO") for p in result.recommended_probes)


def test_probe_budget_caps_total_and_per_kc():
    from app.algorithms.diagnosis import DiagnosisConfig

    result = diagnose(
        GRAPH, "DP",
        evidence={"DP": target_wrong()},
        probe_pool=POOL,
        config=DiagnosisConfig(max_probes_per_kc=1, max_total_probes=1),
    )
    assert result.recommended_probes == ("ARR-DIAG-01",)


def test_evidence_summary_rejects_inconsistent_counts():
    with pytest.raises(ValueError, match="total_answers"):
        EvidenceSummary(kc_id="ARR", p_known=0.5, total_answers=3, correct_answers=1, wrong_answers=1)


def test_no_prerequisites_target_is_itself():
    result = diagnose(GRAPH, "BIGO", evidence={"BIGO": target_wrong("BIGO")})
    assert result.outcome == OUTCOME_TARGET_ITSELF


# 15. Target evidence classification uses overall evidence, not latest answer.
def test_target_looks_solid_with_two_correct_answers_is_no_struggle():
    evidence = ev("DP", "CC")
    assert evidence.label == LABEL_LOOKS_SOLID
    result = diagnose(GRAPH, "DP", evidence={"DP": evidence}, probe_pool=POOL)
    assert result.outcome == OUTCOME_NO_STRUGGLE
    assert result.findings == ()
    assert result.recommended_probes == ()


def test_target_unclear_with_conflicting_correct_and_wrong_is_not_no_struggle():
    # Typed wrong followed by MCQ correct: overall label is unclear (1-1).
    evidence = ev_mixed("DP", [(False, "typed"), (True, "mcq")])
    assert evidence.label == LABEL_UNCLEAR
    assert evidence.correct_answers == evidence.wrong_answers == 1

    result = diagnose(GRAPH, "DP", evidence={"DP": evidence}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert "unclear_not_wrong_majority" in result.reasons
    assert result.findings == ()
    assert result.recommended_probes == ()


def test_target_conflicting_looks_solid_is_inconclusive_not_no_struggle():
    # Typed correct followed by MCQ wrong: label looks_solid (p>0.70) but 1-1 conflict.
    evidence = ev_mixed("DP", [(True, "typed"), (False, "mcq")])
    assert evidence.label == LABEL_LOOKS_SOLID
    assert evidence.correct_answers == evidence.wrong_answers == 1

    result = diagnose(GRAPH, "DP", evidence={"DP": evidence}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert "conflicting_evidence" in result.reasons
    assert result.findings == ()


def test_target_needs_practice_with_two_wrong_answers_triggers_investigation():
    evidence = ev("DP", "WW")
    assert evidence.label == LABEL_NEEDS_PRACTICE

    result = diagnose(GRAPH, "DP", evidence={"DP": evidence}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.reasons == ("target_struggle",)
    assert result.finding_for("MEMO") is not None
    assert result.finding_for("ARR") is not None
    assert result.recommended_probes


def test_target_no_evidence_with_one_correct_answer_is_insufficient():
    evidence = ev("DP", "C")
    assert evidence.label == LABEL_NO_EVIDENCE

    result = diagnose(GRAPH, "DP", evidence={"DP": evidence}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert "single_correct" in result.reasons
    assert result.findings == ()
    assert result.recommended_probes == ()


def test_target_missing_evidence_is_insufficient_evidence():
    result = diagnose(GRAPH, "DP", evidence={}, probe_pool=POOL)
    assert result.outcome == OUTCOME_INSUFFICIENT_EVIDENCE
    assert result.reasons == ("missing_evidence",)
    assert result.findings == ()
    assert result.recommended_probes == ()


def test_explicit_target_struggle_false_overrides_target_evidence():
    evidence = ev("DP", "WW")
    assert evidence.label == LABEL_NEEDS_PRACTICE

    result = diagnose(
        GRAPH,
        "DP",
        evidence={"DP": evidence},
        target_struggle=False,
        probe_pool=POOL,
    )
    assert result.outcome == OUTCOME_NO_STRUGGLE
    assert result.findings == ()
    assert result.recommended_probes == ()


def test_explicit_target_struggle_true_overrides_inconclusive_target_evidence():
    evidence = ev("DP", "C")
    assert evidence.label == LABEL_NO_EVIDENCE

    result = diagnose(
        GRAPH,
        "DP",
        evidence={"DP": evidence},
        target_struggle=True,
        probe_pool=POOL,
    )
    assert "target_struggle" in result.reasons
    assert result.finding_for("MEMO") is not None
    assert result.finding_for("ARR") is not None
    assert result.recommended_probes
