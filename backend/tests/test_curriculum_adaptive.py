"""Pure unit tests for the Day 9 curriculum-aware adaptive engine."""

from __future__ import annotations

import copy
import json

import pytest

from app.algorithms.labels import (
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
)
from app.curriculum.adaptive import (
    REASON_IN_PROGRESS_READY,
    REASON_PREREQUISITE_UNLOCKED,
    REASON_WEAK_READY,
    STATUS_LEARNING,
    STATUS_MASTERED,
    STATUS_NOT_STARTED,
    STATUS_WEAK,
    build_progress_payload,
    mastery_label_for,
    mastery_status_for,
    normalize_scope,
)
from app.curriculum.curriculum_validator import (
    CurriculumValidationError,
    load_curriculum,
)
from app.curriculum.dsa_curriculum import SCOPES


def _evidence(p_known: float, *, total: int = 2, correct: int | None = None) -> dict:
    if correct is None:
        correct = total if p_known >= 0.7 else (0 if p_known < 0.3 else total // 2)
    return {
        "p_known": p_known,
        "total_answers": total,
        "correct_answers": correct,
        "wrong_answers": total - correct,
    }


def _concepts(payload: dict) -> dict[str, dict]:
    return {
        concept["key"]: concept
        for module in payload["modules"]
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    }


def _all_concepts_in_payload(payload: dict) -> list[dict]:
    return [
        concept
        for module in payload["modules"]
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    ]


def _solid_evidence(catalog, scope: str) -> dict[str, dict]:
    return {concept.key: _evidence(0.95) for concept in catalog.concepts_in_scope(scope)}


# ---------------------------------------------------------------------------
# Fresh learner and scope handling
# ---------------------------------------------------------------------------


def test_fresh_fundamentals_learner_starts_from_eligible_root_with_most_unlocks():
    catalog = load_curriculum()
    payload = build_progress_payload(catalog, "fundamentals", {})

    assert payload["scope"] == "fundamentals"
    assert payload["scope_source"] == "default"
    summary = payload["summary"]
    assert summary == {
        "total_concepts": 57,
        "mastered_count": 0,
        "learning_count": 0,
        "weak_count": 0,
        "not_started_count": 57,
        "locked_count": 53,
        "started_count": 0,
        "eligible_count": 4,
    }

    concepts = _concepts(payload)
    assert len(concepts) == 57
    for root in ("ARR", "BIGO", "REC", "FOUND_MEMORY"):
        assert concepts[root]["eligible"] is True
        assert concepts[root]["locked"] is False
        assert concepts[root]["mastery_label"] == LABEL_NO_EVIDENCE
        assert concepts[root]["mastery_status"] == STATUS_NOT_STARTED
    for key, concept in concepts.items():
        if key not in {"ARR", "BIGO", "REC", "FOUND_MEMORY"}:
            assert concept["eligible"] is False
            assert concept["locked"] is True
            assert concept["hard_prerequisites_met"] is False

    # Real prerequisite gating: HEAP waits for ARR, DIJK is not in fundamentals.
    assert concepts["HEAP"]["locked"] is True
    assert concepts["TREE"]["locked"] is True
    assert concepts["GRAPH"]["locked"] is True
    assert "DIJK" not in concepts
    assert "DP" not in concepts

    next_concept = payload["next_concept"]
    assert next_concept is not None
    assert next_concept["key"] == "ARR"
    assert next_concept["reason"] == REASON_PREREQUISITE_UNLOCKED
    assert next_concept["reason_label"]
    assert next_concept["module_key"] == "arrays-and-strings"
    assert next_concept["module_name"] == "Arrays & Strings"
    assert next_concept["unlocks_count"] == 19
    assert next_concept["target_depth"] == 3
    assert next_concept["target_depth_label"] == "L3 Implement"
    assert next_concept["is_next"] is True
    assert concepts["ARR"]["is_next"] is True
    assert sum(1 for concept in concepts.values() if concept["is_next"]) == 1

    assert len(payload["modules"]) == 13
    modules_by_key = {module["key"]: module for module in payload["modules"]}
    assert modules_by_key["arrays-and-strings"]["has_next"] is True
    assert modules_by_key["arrays-and-strings"]["status"] == "not_started"
    assert all(
        module["has_next"] is False
        for key, module in modules_by_key.items()
        if key != "arrays-and-strings"
    )
    assert modules_by_key["graphs"]["summary"]["total_concepts"] == 3
    for module in payload["modules"]:
        module_items = [
            concept
            for topic in module["topics"]
            for subtopic in topic["subtopics"]
            for concept in subtopic["concepts"]
        ]
        assert module["summary"]["total_concepts"] == len(module_items)
        assert module["summary"]["eligible_count"] == sum(
            1 for item in module_items if item["eligible"]
        )

    # Fundamentals target depths are used for scope-specific targets.
    for key, concept in concepts.items():
        spec = catalog.get_concept(key)
        assert concept["target_depth"] == spec.fundamentals_depth
        assert concept["target_depth_label"] == spec.target_depth_label("fundamentals")


def test_fresh_interview_ready_learner_gets_all_kcs_and_deeper_targets():
    catalog = load_curriculum()
    payload = build_progress_payload(
        catalog, "interview_ready", {}, scope_source="query"
    )
    assert payload["scope"] == "interview_ready"
    assert payload["scope_source"] == "query"
    summary = payload["summary"]
    assert summary["total_concepts"] == 61
    assert summary["locked_count"] == 57
    assert summary["eligible_count"] == 4

    concepts = _concepts(payload)
    for key in ("DIJK", "DP", "GRAPH_MST", "TREE_LCA"):
        assert key in concepts
        assert concepts[key]["locked"] is True
        assert concepts[key]["scopes"] == ["interview_ready"]

    assert concepts["ARR"]["target_depth"] == 4
    assert concepts["ARR"]["target_depth_label"] == "L4 Apply"
    assert concepts["DIJK"]["target_depth"] == 5
    assert concepts["DIJK"]["target_depth_label"] == "L5 Optimise"
    assert concepts["DP"]["target_depth"] == 5
    assert concepts["TREE_LCA"]["fundamentals_depth"] is None
    assert concepts["TREE_LCA"]["interview_ready_depth"] == 4

    next_concept = payload["next_concept"]
    assert next_concept["key"] == "ARR"
    # Interview Ready unlocks ARR's dependency on DP too (all 20 hard dependents).
    assert next_concept["unlocks_count"] == 20

    for concept in _all_concepts_in_payload(payload):
        spec = catalog.get_concept(concept["key"])
        assert concept["target_depth"] == spec.interview_ready_depth
        assert concept["target_depth_label"] == spec.target_depth_label("interview_ready")


def test_invalid_scope_is_rejected():
    with pytest.raises(CurriculumValidationError):
        normalize_scope("advanced")
    with pytest.raises(CurriculumValidationError):
        build_progress_payload(load_curriculum(), "advanced", {})
    assert normalize_scope("fundamentals") == "fundamentals"
    assert SCOPES == ("fundamentals", "interview_ready")


# ---------------------------------------------------------------------------
# Mastery labels / statuses from existing BKT evidence
# ---------------------------------------------------------------------------


def test_mastery_labels_and_statuses_follow_existing_bkt_thresholds():
    assert mastery_label_for(
        {"p_known": None, "total_answers": 0, "correct_answers": 0, "wrong_answers": 0}
    ) == LABEL_NO_EVIDENCE
    assert mastery_status_for(
        {"p_known": None, "total_answers": 0, "correct_answers": 0, "wrong_answers": 0}
    ) == STATUS_NOT_STARTED

    catalog = load_curriculum()
    evidence = {
        "ARR": _evidence(0.90, total=2, correct=2),       # looks_solid / mastered
        "STKQ": _evidence(0.10, total=2, correct=0),      # needs_practice / weak
        "REC": _evidence(0.50, total=2, correct=1),       # unclear / learning
        "HASH_MAP": _evidence(0.50, total=2, correct=1),  # unclear / learning (locked)
        "BIGO": _evidence(0.95, total=1, correct=1),      # 1 answer: no_evidence, attempted
        "FOUND_MEMORY": _evidence(0.50, total=0, correct=0),  # zero answers -> not started
    }
    payload = build_progress_payload(catalog, "fundamentals", evidence)
    concepts = _concepts(payload)

    assert concepts["ARR"]["mastery_label"] == LABEL_LOOKS_SOLID
    assert concepts["ARR"]["mastery_status"] == STATUS_MASTERED
    assert concepts["ARR"]["evidence_count"] == 2
    assert concepts["ARR"]["correct_answers"] == 2

    assert concepts["STKQ"]["mastery_label"] == LABEL_NEEDS_PRACTICE
    assert concepts["STKQ"]["mastery_status"] == STATUS_WEAK
    assert concepts["STKQ"]["prerequisites"][0]["prerequisite_key"] == "ARR"
    assert concepts["STKQ"]["prerequisites"][0]["mastered"] is True
    assert concepts["STKQ"]["hard_prerequisites_met"] is True
    assert concepts["STKQ"]["eligible"] is True

    assert concepts["REC"]["mastery_label"] == LABEL_UNCLEAR
    assert concepts["REC"]["mastery_status"] == STATUS_LEARNING

    assert concepts["HASH_MAP"]["mastery_label"] == LABEL_UNCLEAR
    assert concepts["HASH_MAP"]["mastery_status"] == STATUS_LEARNING
    assert concepts["HASH_MAP"]["locked"] is True
    assert concepts["HASH_MAP"]["eligible"] is False

    assert concepts["BIGO"]["mastery_label"] == LABEL_NO_EVIDENCE
    assert concepts["BIGO"]["mastery_status"] == STATUS_LEARNING
    assert concepts["BIGO"]["evidence_count"] == 1

    # Zero-answer evidence is treated as not started, no invented probability.
    assert concepts["FOUND_MEMORY"]["mastery_label"] == LABEL_NO_EVIDENCE
    assert concepts["FOUND_MEMORY"]["mastery_status"] == STATUS_NOT_STARTED
    assert concepts["FOUND_MEMORY"]["evidence_count"] == 0

    summary = payload["summary"]
    assert summary["mastered_count"] == 1
    assert summary["weak_count"] == 1
    assert summary["learning_count"] == 3  # REC, HASH_MAP, BIGO
    assert summary["started_count"] == 5


# ---------------------------------------------------------------------------
# Eligibility and prioritisation
# ---------------------------------------------------------------------------


def test_weak_eligible_concept_is_prioritised_for_practice():
    catalog = load_curriculum()
    evidence = {
        "ARR": _evidence(0.90, total=2, correct=2),
        "STKQ": _evidence(0.10, total=2, correct=0),
    }
    payload = build_progress_payload(catalog, "fundamentals", evidence)
    concepts = _concepts(payload)

    assert concepts["STKQ"]["eligible"] is True
    assert concepts["STKQ"]["mastery_status"] == STATUS_WEAK
    assert payload["next_concept"]["key"] == "STKQ"
    assert payload["next_concept"]["reason"] == REASON_WEAK_READY
    assert payload["next_concept"]["reason_label"]
    assert payload["next_concept"]["is_next"] is True
    assert concepts["STKQ"]["is_next"] is True

    weak = payload["weak_concepts"]
    assert [item["key"] for item in weak] == ["STKQ"]
    assert weak[0]["name"] == "Stack and Queue"
    assert weak[0]["module_key"] == "stacks-and-queues"
    assert weak[0]["mastery_label"] == LABEL_NEEDS_PRACTICE
    assert weak[0]["evidence_count"] == 2
    assert weak[0]["target_depth"] == 3
    assert weak[0]["target_depth_label"] == "L3 Implement"


def test_weak_locked_concept_is_not_recommended_before_its_prerequisite():
    catalog = load_curriculum()
    evidence = {"GRAPH": _evidence(0.10, total=2, correct=0)}
    payload = build_progress_payload(catalog, "fundamentals", evidence)
    concepts = _concepts(payload)

    graph = concepts["GRAPH"]
    assert graph["mastery_status"] == STATUS_WEAK
    assert graph["mastery_label"] == LABEL_NEEDS_PRACTICE
    assert graph["hard_prerequisites_met"] is False
    assert graph["locked"] is True
    assert graph["eligible"] is False
    # Soft hashing support does not unlock GRAPH; STKQ is a hard prerequisite.
    assert {row["prerequisite_key"] for row in graph["prerequisites"]} == {
        "STKQ",
        "HASH_MAP",
    }

    assert payload["next_concept"]["key"] == "ARR"
    assert payload["next_concept"]["reason"] == REASON_PREREQUISITE_UNLOCKED
    # The weak state is still reported truthfully in the weak list.
    assert [item["key"] for item in payload["weak_concepts"]] == ["GRAPH"]


def test_soft_prerequisites_do_not_gate_and_multi_hard_prerequisites_require_all():
    catalog = load_curriculum()
    # HEAP has hard ARR and soft TREE prerequisite.
    payload = build_progress_payload(
        catalog, "interview_ready", {"ARR": _evidence(0.9, total=2, correct=2)}
    )
    concepts = _concepts(payload)
    heap = concepts["HEAP"]
    assert heap["hard_prerequisites_met"] is True
    assert heap["soft_prerequisites_met"] is False
    assert heap["locked"] is False
    assert heap["eligible"] is True

    # DIJK has two hard prerequisites: GRAPH and HEAP.
    evidence = {
        "HEAP": _evidence(0.9, total=2, correct=2),
        "GRAPH": _evidence(0.1, total=2, correct=0),
    }
    payload = build_progress_payload(catalog, "interview_ready", evidence)
    dijk = _concepts(payload)["DIJK"]
    assert {
        row["prerequisite_key"]: row["mastered"] for row in dijk["prerequisites"]
    } == {"HEAP": True, "GRAPH": False}
    assert dijk["hard_prerequisites_met"] is False
    assert dijk["locked"] is True
    assert dijk["eligible"] is False
    # Weak GRAPH is locked by STKQ and cannot be chosen yet.
    assert payload["next_concept"]["key"] != "DIJK"
    assert payload["next_concept"]["key"] != "GRAPH"

    evidence["GRAPH"] = _evidence(0.9, total=2, correct=2)
    payload = build_progress_payload(catalog, "interview_ready", evidence)
    dijk = _concepts(payload)["DIJK"]
    assert dijk["hard_prerequisites_met"] is True
    assert dijk["locked"] is False
    assert dijk["eligible"] is True
    assert dijk["target_depth"] == 5
    assert dijk["target_depth_label"] == "L5 Optimise"


def test_priority_tiers_weak_then_in_progress_then_unlocked():
    catalog = load_curriculum()

    # In-progress eligible concept outranks fresh unlocked roots.
    payload = build_progress_payload(
        catalog,
        "fundamentals",
        {
            "ARR": _evidence(0.90, total=2, correct=2),
            "REC": _evidence(0.50, total=2, correct=1),
        },
    )
    concepts = _concepts(payload)
    assert concepts["REC"]["mastery_status"] == STATUS_LEARNING
    assert concepts["REC"]["eligible"] is True
    assert payload["next_concept"]["key"] == "REC"
    assert payload["next_concept"]["reason"] == REASON_IN_PROGRESS_READY

    # Among eligible weak concepts, lower BKT p_known is prioritised first.
    payload = build_progress_payload(
        catalog,
        "fundamentals",
        {
            "ARR": _evidence(0.90, total=2, correct=2),
            "STKQ": _evidence(0.20, total=2, correct=0),
            "ARR_TWOPTR": _evidence(0.05, total=2, correct=0),
        },
    )
    concepts = _concepts(payload)
    for key in ("STKQ", "ARR_TWOPTR"):
        assert concepts[key]["mastery_status"] == STATUS_WEAK
        assert concepts[key]["eligible"] is True
    assert payload["next_concept"]["key"] == "ARR_TWOPTR"
    assert payload["next_concept"]["reason"] == REASON_WEAK_READY
    # The weak list itself is ordered by curriculum order, not ranking.
    assert [item["key"] for item in payload["weak_concepts"]] == ["ARR_TWOPTR", "STKQ"]


# ---------------------------------------------------------------------------
# Unlocking, regeneration, completion
# ---------------------------------------------------------------------------


def test_mastering_a_concept_unlocks_dependents_and_regenerates_next():
    catalog = load_curriculum()
    payload = build_progress_payload(
        catalog,
        "fundamentals",
        {"ARR": _evidence(0.90, total=2, correct=2)},
    )
    concepts = _concepts(payload)

    arr = concepts["ARR"]
    assert arr["mastery_status"] == STATUS_MASTERED
    assert arr["eligible"] is False
    assert arr["locked"] is False
    assert arr["is_next"] is False

    # Concepts whose only hard prerequisite is ARR become eligible.
    for key in (
        "ARR_TWOPTR",
        "ARR_PREFIX",
        "ARR_SLIDING",
        "STR_BASIC",
        "HASH_COLLISION",
        "SEARCH_BINARY",
        "STKQ",
    ):
        assert concepts[key]["eligible"] is True, key
        assert concepts[key]["locked"] is False, key
    # SORT_MERGE also requires REC, which is not mastered yet.
    assert concepts["SORT_MERGE"]["eligible"] is False
    assert concepts["SORT_MERGE"]["locked"] is True
    # HEAP requires ARR only (hard) and is now eligible.
    assert concepts["HEAP"]["eligible"] is True
    # Multi-prerequisite dependents stay locked until all are mastered.
    assert "DIJK" not in concepts  # interview-only
    assert concepts["QUEUE_WINDOW"]["locked"] is True  # needs ARR_SLIDING (not mastered)

    assert payload["summary"]["mastered_count"] == 1
    assert payload["summary"]["eligible_count"] > 4
    assert payload["next_concept"]["key"] == "REC"
    assert payload["next_concept"]["reason"] == REASON_PREREQUISITE_UNLOCKED
    assert sum(1 for item in concepts.values() if item["is_next"]) == 1

    # A second mastered concept updates the recommendation again.
    payload_two = build_progress_payload(
        catalog,
        "fundamentals",
        {
            "ARR": _evidence(0.90, total=2, correct=2),
            "REC": _evidence(0.90, total=2, correct=2),
        },
    )
    assert payload_two["summary"]["mastered_count"] == 2
    assert payload_two["next_concept"] is not None
    assert payload_two["next_concept"]["key"] not in {"ARR", "REC"}

    # Weak evidence never auto-marks mastery; the concept stays selectable.
    weak_arr = build_progress_payload(
        catalog,
        "fundamentals",
        {"ARR": _evidence(0.05, total=2, correct=0)},
    )
    assert weak_arr["summary"]["mastered_count"] == 0
    assert _concepts(weak_arr)["ARR"]["mastery_status"] == STATUS_WEAK
    assert weak_arr["next_concept"]["key"] == "ARR"
    assert weak_arr["next_concept"]["reason"] == REASON_WEAK_READY


def test_all_mastered_learners_have_no_next_concept():
    catalog = load_curriculum()
    payload = build_progress_payload(
        catalog, "fundamentals", _solid_evidence(catalog, "fundamentals")
    )
    assert payload["next_concept"] is None
    assert payload["summary"]["mastered_count"] == 57
    assert payload["summary"]["eligible_count"] == 0
    assert payload["summary"]["locked_count"] == 0
    assert payload["summary"]["weak_count"] == 0
    assert all(item["is_next"] is False for item in _all_concepts_in_payload(payload))
    assert all(module["status"] == "completed" for module in payload["modules"])
    assert all(module["has_next"] is False for module in payload["modules"])

    interview_payload = build_progress_payload(
        catalog, "interview_ready", _solid_evidence(catalog, "interview_ready")
    )
    assert interview_payload["next_concept"] is None
    assert interview_payload["summary"]["mastered_count"] == 61


def test_evidence_for_out_of_scope_kcs_does_not_pollute_a_scope():
    catalog = load_curriculum()
    evidence = {
        "DIJK": _evidence(0.95, total=2, correct=2),
        "DP": _evidence(0.95, total=2, correct=2),
        "ARR": _evidence(0.90, total=2, correct=2),
    }
    payload = build_progress_payload(catalog, "fundamentals", evidence)
    assert payload["summary"]["mastered_count"] == 1
    assert "DIJK" not in _concepts(payload)
    assert "DP" not in _concepts(payload)

    interview_payload = build_progress_payload(catalog, "interview_ready", evidence)
    assert interview_payload["summary"]["mastered_count"] == 3


# ---------------------------------------------------------------------------
# Safety: no raw probabilities, no mutation
# ---------------------------------------------------------------------------


def test_payload_contains_no_raw_bkt_probabilities_and_never_mutates_input():
    catalog = load_curriculum()
    evidence = {
        "ARR": _evidence(0.91, total=2, correct=2),
        "STKQ": _evidence(0.08, total=2, correct=0),
        "GRAPH": _evidence(0.52, total=2, correct=1),
    }
    before = copy.deepcopy(evidence)
    payload = build_progress_payload(catalog, "fundamentals", evidence)
    assert evidence == before
    payload["next_concept"] = payload["next_concept"]  # JSON-ready dicts/lists only

    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                assert key not in {
                    "p_known",
                    "p_before",
                    "p_after",
                    "p_l0",
                    "p_t",
                    "p_s",
                    "p_g",
                    "p_guess",
                    "p_slip",
                }, f"raw BKT field leaked: {key}"
                assert "probability" not in key.lower()
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        else:
            assert not isinstance(value, float) or value != 0.91
            assert not isinstance(value, float) or value not in {0.08, 0.52}

    walk(payload)
    json.dumps(payload)  # serialisable

    # Every concept carries qualitative mastery labels/statuses instead.
    for concept in _all_concepts_in_payload(payload):
        assert concept["mastery_label"] in {
            LABEL_NO_EVIDENCE,
            LABEL_NEEDS_PRACTICE,
            LABEL_UNCLEAR,
            LABEL_LOOKS_SOLID,
        }
        assert concept["mastery_status"] in {
            STATUS_NOT_STARTED,
            STATUS_LEARNING,
            STATUS_WEAK,
            STATUS_MASTERED,
        }
