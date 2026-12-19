"""Pure integrity tests for the canonical Day 9 DSA curriculum catalog."""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from app.curriculum.curriculum_validator import (
    CurriculumValidationError,
    catalog_to_metadata,
    classify_curriculum_changes,
    load_curriculum,
    validate_curriculum,
    validate_existing_kc_mapping,
)
from app.curriculum.dsa_curriculum import (
    EXISTING_KC_MAPPING,
    MODULES,
    PROFICIENCY_LEVELS,
    SCOPES,
)
from app.curriculum.dsa_prerequisites import (
    DSA_PREREQUISITES,
    LEGACY_PREREQUISITES,
    NEW_PREREQUISITES,
)

LEGACY_GRAPH_PATH = Path(__file__).resolve().parents[1] / "content" / "graph.json"

EXPECTED_MODULES = [
    ("programming-dsa-foundations", "Programming / DSA Foundations"),
    ("arrays-and-strings", "Arrays & Strings"),
    ("searching-and-sorting", "Searching & Sorting"),
    ("hashing", "Hashing"),
    ("linked-lists", "Linked Lists"),
    ("stacks-and-queues", "Stacks & Queues"),
    ("trees-and-bsts", "Trees & BSTs"),
    ("heaps-and-priority-queues", "Heaps & Priority Queues"),
    ("graphs", "Graphs"),
    ("greedy", "Greedy"),
    ("backtracking", "Backtracking"),
    ("dynamic-programming", "Dynamic Programming"),
    ("advanced-problem-solving-patterns", "Advanced Problem-Solving Patterns"),
]

KC_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _raw_catalog() -> tuple[list[dict], list[dict]]:
    """JSON-compatible deep copy of the raw catalog for mutation tests."""
    modules = json.loads(json.dumps(MODULES))
    edges = json.loads(json.dumps(DSA_PREREQUISITES))
    return modules, edges


def _iter_concepts(modules: list[dict]):
    for module in modules:
        for topic in module["topics"]:
            for subtopic in topic["subtopics"]:
                for concept in subtopic["concepts"]:
                    yield module, topic, subtopic, concept


def _legacy_graph() -> dict:
    return json.loads(LEGACY_GRAPH_PATH.read_text())


# ---------------------------------------------------------------------------
# Hierarchy, counts, keys
# ---------------------------------------------------------------------------


def test_curriculum_has_exactly_thirteen_modules_in_required_order():
    assert len(MODULES) == 13
    assert [(module["key"], module["name"]) for module in MODULES] == EXPECTED_MODULES

    catalog = load_curriculum()
    assert len(catalog.modules) == 13
    assert [module.key for module in catalog.modules] == [key for key, _ in EXPECTED_MODULES]
    for module in catalog.modules:
        assert module.description.strip()
        assert module.topics, f"{module.key} must contain topics"
        for topic in module.topics:
            assert topic.description.strip()
            assert topic.subtopics, f"{topic.key} must contain subtopics"
            for subtopic in topic.subtopics:
                assert subtopic.description.strip()
                assert subtopic.concepts, f"{subtopic.key} must contain concepts"
                for concept in subtopic.concepts:
                    assert concept.key and concept.name and concept.description


def test_catalog_counts_and_stable_keys_are_unique_and_well_formed():
    catalog = load_curriculum()
    assert len(catalog.concepts) == 61
    assert sum(len(module.topics) for module in catalog.modules) == 31
    assert (
        sum(
            len(topic.subtopics)
            for module in catalog.modules
            for topic in module.topics
        )
        == 56
    )
    assert len(catalog.edges) == 99

    module_keys = [module.key for module in catalog.modules]
    topic_keys = [topic.key for module in catalog.modules for topic in module.topics]
    subtopic_keys = [
        subtopic.key
        for module in catalog.modules
        for topic in module.topics
        for subtopic in topic.subtopics
    ]
    concept_keys = [concept.key for concept in catalog.concepts]

    for keys, label in (
        (module_keys, "module"),
        (topic_keys, "topic"),
        (subtopic_keys, "subtopic"),
        (concept_keys, "concept"),
    ):
        assert len(keys) == len(set(keys)), f"duplicate {label} key"

    for key in module_keys + topic_keys + subtopic_keys:
        assert SLUG_RE.match(key), f"unstable {key!r}"
    for key in concept_keys:
        assert KC_KEY_RE.match(key), f"unstable concept key {key!r}"

    # Every hierarchy element has a unique stable key with its parent reference
    # preserved in the flattened ConceptSpec.
    for concept in catalog.concepts:
        assert concept.module_key in module_keys
        assert concept.topic_key in topic_keys
        assert concept.subtopic_key in subtopic_keys

    metadata = catalog_to_metadata(catalog)
    assert metadata["module_count"] == 13
    assert metadata["concept_count"] == 61
    assert metadata["topic_count"] == 31
    assert metadata["subtopic_count"] == 56
    assert metadata["edge_count"] == 99


def test_every_concept_has_metadata_objectives_and_valid_depths():
    catalog = load_curriculum()
    for concept in catalog.concepts:
        assert len(concept.name.strip()) >= 3
        assert len(concept.description.strip()) >= 20
        assert concept.domain == "dsa"
        assert concept.difficulty > 0
        assert concept.estimated_minutes > 0
        assert len(concept.objectives) >= 1
        assert len(set(concept.objectives)) == len(concept.objectives)
        assert all(len(objective.strip()) >= 15 for objective in concept.objectives)
        assert concept.fundamentals_depth is not None or concept.interview_ready_depth is not None
        if concept.fundamentals_depth is not None:
            assert 1 <= concept.fundamentals_depth <= 3
            # Fundamentals content is also part of Interview Ready at >= depth.
            assert concept.interview_ready_depth is not None
            assert concept.interview_ready_depth >= concept.fundamentals_depth
        if concept.interview_ready_depth is not None:
            assert 3 <= concept.interview_ready_depth <= 5
        assert concept.order_index >= 0

    order_indices = [concept.order_index for concept in catalog.concepts]
    assert order_indices == list(range(len(catalog.concepts)))


def test_proficiency_framework_has_five_levels_with_expected_names():
    assert [level["level"] for level in PROFICIENCY_LEVELS] == [1, 2, 3, 4, 5]
    assert [level["name"] for level in PROFICIENCY_LEVELS] == [
        "Recognise",
        "Understand",
        "Implement",
        "Apply",
        "Optimise",
    ]
    assert all(level["description"].strip() for level in PROFICIENCY_LEVELS)
    catalog = load_curriculum()
    assert catalog.get_concept("ARR").target_depth_label("fundamentals") == "L3 Implement"
    assert catalog.get_concept("ARR").target_depth_label("interview_ready") == "L4 Apply"
    assert catalog.get_concept("DIJK").target_depth_label("fundamentals") is None
    assert catalog.get_concept("DIJK").target_depth_label("interview_ready") == "L5 Optimise"


# ---------------------------------------------------------------------------
# Scopes
# ---------------------------------------------------------------------------


def test_scopes_share_one_curriculum_with_different_depths():
    catalog = load_curriculum()
    counts = catalog.scope_counts()
    assert counts == {"fundamentals": 57, "interview_ready": 61}

    fundamentals = catalog.concepts_in_scope("fundamentals")
    interview = catalog.concepts_in_scope("interview_ready")
    assert {concept.key for concept in fundamentals} <= {concept.key for concept in interview}

    # Interview Ready extensions are the four declared interview-only KCs.
    interview_only = [
        concept.key
        for concept in interview
        if concept.key not in {entry.key for entry in fundamentals}
    ]
    assert sorted(interview_only) == ["DIJK", "DP", "GRAPH_MST", "TREE_LCA"]
    for key in ("DIJK", "DP"):
        assert catalog.concepts_by_key[key].fundamentals_depth is None
        assert catalog.concepts_by_key[key].interview_ready_depth is not None

    # All 13 modules contain Fundamentals content.
    for module in catalog.modules:
        module_fundamentals = [
            concept
            for topic in module.topics
            for subtopic in topic.subtopics
            for concept in subtopic.concepts
            if concept.fundamentals_depth is not None
        ]
        assert module_fundamentals, f"{module.key} lacks Fundamentals concepts"

    # Fundamentals target depths never exceed the Interview Ready target for
    # the same KC, and some KCs intentionally share both scopes.
    shared = [
        concept
        for concept in catalog.concepts
        if "fundamentals" in concept.scopes and "interview_ready" in concept.scopes
    ]
    assert len(shared) == 57
    assert any(
        concept.fundamentals_depth != concept.interview_ready_depth
        for concept in shared
    )

    with pytest.raises(CurriculumValidationError):
        catalog.concepts_in_scope("advanced")


def test_curriculum_scope_labels_and_availability_helpers():
    catalog = load_curriculum()
    assert SCOPES == ("fundamentals", "interview_ready")
    assert "DIJK" not in catalog.scope_concept_keys("fundamentals")
    assert "DP" not in catalog.scope_concept_keys("fundamentals")
    assert "DIJK" in catalog.scope_concept_keys("interview_ready")
    assert "DP" in catalog.scope_concept_keys("interview_ready")
    assert catalog.get_concept("DIJK").scopes == ("interview_ready",)
    assert catalog.get_concept("ARR").scopes == ("fundamentals", "interview_ready")


# ---------------------------------------------------------------------------
# Existing 10-KC mapping
# ---------------------------------------------------------------------------


def test_existing_ten_kcs_are_preserved_and_classified():
    legacy = _legacy_graph()
    catalog = load_curriculum()

    assert len(legacy["kcs"]) == 10
    assert set(EXISTING_KC_MAPPING) == {kc["id"] for kc in legacy["kcs"]}

    for legacy_kc in legacy["kcs"]:
        key = legacy_kc["id"]
        concept = catalog.concepts_by_key[key]
        assert concept.name == legacy_kc["name"], f"{key} name changed"
        assert concept.difficulty == float(legacy_kc["difficulty"])
        assert concept.estimated_minutes == legacy_kc["minutes"]
        # The legacy objective is preserved verbatim as the first objective.
        assert concept.objectives[0] == legacy_kc["objective"]

    actions = Counter(entry["action"] for entry in EXISTING_KC_MAPPING.values())
    assert actions == {"REUSE": 8, "EXPAND": 2}
    assert {
        key
        for key, entry in EXISTING_KC_MAPPING.items()
        if entry["action"] == "EXPAND"
    } == {"REC", "MEMO"}

    rows = classify_curriculum_changes(catalog)
    row_actions = Counter(row["action"] for row in rows)
    assert row_actions == {"REUSE": 8, "EXPAND": 2, "ADD": 51}
    assert len(rows) == len(catalog.concepts)
    for row in rows:
        assert row["notes"].strip()
        if row["concept_key"] not in EXISTING_KC_MAPPING:
            assert row["action"] == "ADD"
            assert row["concept_key"] not in {kc["id"] for kc in legacy["kcs"]}


def test_existing_kc_mapping_validation_rejects_missing_or_altered_entries():
    catalog = load_curriculum()

    missing = dict(EXISTING_KC_MAPPING)
    missing.pop("ARR")
    with pytest.raises(CurriculumValidationError):
        validate_existing_kc_mapping(catalog, missing)

    renamed = copy.deepcopy(EXISTING_KC_MAPPING)
    renamed["ARR"]["legacy_name"] = "Renamed Arrays"
    with pytest.raises(CurriculumValidationError):
        validate_existing_kc_mapping(catalog, renamed)

    bad_action = copy.deepcopy(EXISTING_KC_MAPPING)
    bad_action["ARR"]["action"] = "ADD"
    with pytest.raises(CurriculumValidationError):
        validate_existing_kc_mapping(catalog, bad_action)

    missing_notes = copy.deepcopy(EXISTING_KC_MAPPING)
    missing_notes["ARR"]["notes"] = ""
    with pytest.raises(CurriculumValidationError):
        validate_existing_kc_mapping(catalog, missing_notes)


def test_legacy_nine_prerequisite_edges_are_preserved_verbatim():
    legacy = _legacy_graph()
    catalog = load_curriculum()
    catalog_edges = {
        (edge.from_key, edge.to_key): edge for edge in catalog.edges
    }

    assert len(legacy["edges"]) == 9
    assert len(LEGACY_PREREQUISITES) == 9
    for edge in legacy["edges"]:
        pair = (edge["from"], edge["to"])
        assert pair in catalog_edges, f"legacy edge {pair} missing"
        catalog_edge = catalog_edges[pair]
        assert catalog_edge.edge_type == edge["type"]
        assert catalog_edge.rationale == edge["rationale"]

    # New edges never redefine a legacy pair.
    legacy_pairs = {(edge["from"], edge["to"]) for edge in legacy["edges"]}
    new_pairs = {(edge["from_key"], edge["to_key"]) for edge in NEW_PREREQUISITES}
    assert not (legacy_pairs & new_pairs)


# ---------------------------------------------------------------------------
# Prerequisite DAG
# ---------------------------------------------------------------------------


def test_prerequisite_graph_is_valid_acyclic_and_meaningful():
    catalog = load_curriculum()
    concept_keys = {concept.key for concept in catalog.concepts}

    pairs = [(edge.from_key, edge.to_key) for edge in catalog.edges]
    assert len(pairs) == len(set(pairs)), "duplicate prerequisite edge"
    assert len(pairs) == 99
    assert Counter(edge.edge_type for edge in catalog.edges) == {
        "hard": 77,
        "soft": 22,
    }
    for edge in catalog.edges:
        assert edge.from_key in concept_keys
        assert edge.to_key in concept_keys
        assert edge.from_key != edge.to_key
        assert edge.edge_type in {"hard", "soft"}
        assert len(edge.rationale.strip()) >= 20

    # Multiple real roots (not a single artificial chain).
    roots = sorted(concept.key for concept in catalog.root_concepts())
    assert roots == ["ARR", "BIGO", "FOUND_MEMORY", "REC"]

    # Multi-prerequisite KCs are common; prerequisites are not just the
    # previous concept in catalog order.
    multi_hard = [
        concept.key
        for concept in catalog.concepts
        if len(catalog.hard_prerequisites_of(concept.key)) >= 2
    ]
    assert len(multi_hard) >= 15
    ordered_keys = [concept.key for concept in catalog.concepts]
    chained_adjacent = sum(
        1
        for edge in catalog.edges
        if abs(ordered_keys.index(edge.from_key) - ordered_keys.index(edge.to_key)) == 1
    )
    assert chained_adjacent < 30

    # Every non-root has at least one real incoming edge.
    for concept in catalog.concepts:
        if concept.key not in roots:
            assert catalog.prerequisites_of(concept.key)

    # Spot-check important dependencies (including legacy ones).
    for prerequisite, dependent in [
        ("ARR", "HEAP"),
        ("REC", "TREE"),
        ("REC", "MEMO"),
        ("MEMO", "DP"),
        ("ARR", "DP"),
        ("STKQ", "GRAPH"),
        ("GRAPH", "DIJK"),
        ("HEAP", "DIJK"),
        ("ARR", "SEARCH_BINARY"),
        ("REC", "SORT_MERGE"),
        ("HASH_MAP", "HASH_FREQ"),
        ("LL_BASIC", "LL_REVERSE"),
        ("DP_1D", "DP_2D"),
        ("GRAPH_DSU", "GRAPH_MST"),
        ("BACKTRACK_BASIC", "BACKTRACK_SUBSETS"),
        ("REC", "ADV_DIVCONQ"),
    ]:
        assert prerequisite in catalog.hard_prerequisites_of(dependent), (
            prerequisite,
            dependent,
        )

    # Soft edges are informational and do not replace hard edges.
    assert "TREE" in catalog.soft_prerequisites_of("HEAP")
    assert "TREE" not in catalog.hard_prerequisites_of("HEAP")
    assert "HASH_MAP" in catalog.soft_prerequisites_of("GRAPH")
    assert "HASH_MAP" not in catalog.hard_prerequisites_of("GRAPH")

    topological = catalog.topological_order()
    assert len(topological) == len(catalog.concepts)
    position = {key: index for index, key in enumerate(topological)}
    for edge in catalog.edges:
        assert position[edge.from_key] < position[edge.to_key]
    # Catalog declaration order is already a valid topological order.
    assert list(topological) == ordered_keys


def test_each_module_has_real_prerequisite_edges_and_no_orphan_branches():
    catalog = load_curriculum()
    for module in catalog.modules:
        keys = {
            concept.key
            for topic in module.topics
            for subtopic in topic.subtopics
            for concept in subtopic.concepts
        }
        connected = sum(
            1
            for edge in catalog.edges
            if edge.to_key in keys
            and (
                edge.from_key in keys
                or catalog.concepts_by_key[edge.from_key].module_key != module.key
            )
        )
        assert connected >= 1, f"module {module.key} has no prerequisite context"

    # The graph branches into multiple terminal leaves instead of forcing a
    # dependency on the next concept in catalog order.
    leaves = [
        concept.key for concept in catalog.concepts if not catalog.dependents_of(concept.key)
    ]
    assert len(leaves) >= 15
    branching = [
        concept.key for concept in catalog.concepts if len(catalog.dependents_of(concept.key)) >= 2
    ]
    assert len(branching) >= 10


# ---------------------------------------------------------------------------
# Validator failure modes
# ---------------------------------------------------------------------------


def test_validator_rejects_wrong_module_count():
    modules, edges = _raw_catalog()
    modules.pop()
    with pytest.raises(CurriculumValidationError, match="exactly 13 modules"):
        validate_curriculum(modules, edges)


def test_validator_rejects_duplicate_keys():
    modules, edges = _raw_catalog()

    dup_module = copy.deepcopy(modules)
    dup_module[1]["key"] = dup_module[0]["key"]
    with pytest.raises(CurriculumValidationError, match="Duplicate module key"):
        validate_curriculum(dup_module, edges)

    dup_topic = copy.deepcopy(modules)
    dup_topic[1]["topics"][0]["key"] = dup_topic[0]["topics"][0]["key"]
    with pytest.raises(CurriculumValidationError, match="Duplicate topic key"):
        validate_curriculum(dup_topic, edges)

    dup_subtopic = copy.deepcopy(modules)
    dup_subtopic[1]["topics"][0]["subtopics"][0]["key"] = dup_subtopic[0]["topics"][0]["subtopics"][0]["key"]
    with pytest.raises(CurriculumValidationError, match="Duplicate subtopic key"):
        validate_curriculum(dup_subtopic, edges)

    dup_concept = copy.deepcopy(modules)
    first_concepts = dup_concept[0]["topics"][0]["subtopics"][0]["concepts"]
    first_concepts.append(copy.deepcopy(first_concepts[0]))
    with pytest.raises(CurriculumValidationError, match="Duplicate concept key"):
        validate_curriculum(dup_concept, edges)


@pytest.mark.parametrize(
    "mutator, message",
    [
        (lambda c: c.update(objectives=[]), "at least one learning objective"),
        (lambda c: c.update(objectives=["same", "same"]), "duplicate objective"),
        (lambda c: c.pop("objectives"), "missing required fields"),
        (lambda c: c.update(unexpected="x"), "unknown fields"),
        (lambda c: c.update(key="bad key"), "invalid stable key"),
        (lambda c: c.update(fundamentals_depth=4), "between L1 and L3"),
        (lambda c: c.update(interview_ready_depth=2), "between L3 and L5"),
        (lambda c: c.update(interview_ready_depth=None), "missing an Interview Ready"),
        (lambda c: c.update(fundamentals_depth=None, interview_ready_depth=None), "at least one curriculum scope"),
        (lambda c: c.update(estimated_minutes=0), "positive integer"),
        (lambda c: c.update(difficulty=0), "difficulty must be positive"),
        (lambda c: c.update(name=""), "non-empty string"),
        (lambda c: c.update(description=""), "non-empty string"),
    ],
)
def test_validator_rejects_invalid_concept_fields(mutator, message):
    modules, edges = _raw_catalog()
    concept = modules[0]["topics"][0]["subtopics"][0]["concepts"][0]
    mutator(concept)
    with pytest.raises(CurriculumValidationError, match=message):
        validate_curriculum(modules, edges)


def test_validator_rejects_module_without_fundamentals_concepts():
    modules, edges = _raw_catalog()
    for concept in (
        concept
        for topic in modules[0]["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    ):
        concept["fundamentals_depth"] = None
        concept["interview_ready_depth"] = 5
    with pytest.raises(CurriculumValidationError, match="no Fundamentals"):
        validate_curriculum(modules, edges)


@pytest.mark.parametrize(
    "edge_mutation, message",
    [
        (lambda e: e.update(from_key="NOPE"), "unknown source concept"),
        (lambda e: e.update(to_key="NOPE"), "unknown target concept"),
        (lambda e: e.update(to_key=e["from_key"]), "Self prerequisite edge"),
        (lambda e: e.update(edge_type="required"), "Unsupported prerequisite edge type"),
        (lambda e: e.pop("rationale"), "missing fields"),
    ],
)
def test_validator_rejects_invalid_prerequisite_edges(edge_mutation, message):
    modules, edges = _raw_catalog()
    edge_mutation(edges[0])
    with pytest.raises(CurriculumValidationError, match=message):
        validate_curriculum(modules, edges)


def test_validator_rejects_duplicate_edges_and_cycles():
    modules, edges = _raw_catalog()
    edges.append(copy.deepcopy(edges[0]))
    with pytest.raises(CurriculumValidationError, match="Duplicate prerequisite edge"):
        validate_curriculum(modules, edges)

    modules, edges = _raw_catalog()
    edges.append(
        {
            "from_key": "ARR_TWOPTR",
            "to_key": "ARR",
            "edge_type": "hard",
            "rationale": "Artificial back edge to force a cycle in the test graph.",
        }
    )
    with pytest.raises(CurriculumValidationError, match="cycle"):
        validate_curriculum(modules, edges)


def test_in_memory_validator_accepts_the_canonical_catalog_unchanged():
    modules, edges = _raw_catalog()
    catalog = validate_curriculum(modules, edges)
    assert len(catalog.modules) == 13
    assert len(catalog.concepts) == 61
    assert len(catalog.edges) == 99
