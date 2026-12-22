from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.content.graph import (  # noqa: E402
    DEFAULT_GRAPH_PATH,
    GraphValidationError,
    load_graph,
    validate_graph_data,
)


def _raw_canonical_graph() -> dict:
    return json.loads(DEFAULT_GRAPH_PATH.read_text(encoding="utf-8"))


def test_canonical_graph_loads_with_exact_10_kcs_and_9_edges():
    graph = load_graph()
    assert len(graph.kcs) == 10
    assert len(graph.edges) == 9

    expected_ids = {"ARR", "BIGO", "REC", "STKQ", "TREE", "HEAP", "GRAPH", "MEMO", "DP", "DIJK"}
    assert graph.kc_ids == expected_ids

    expected_edges = {
        ("REC", "TREE", "hard"),
        ("REC", "MEMO", "hard"),
        ("STKQ", "GRAPH", "hard"),
        ("ARR", "HEAP", "hard"),
        ("GRAPH", "DIJK", "hard"),
        ("TREE", "HEAP", "soft"),
        ("ARR", "DP", "soft"),
        ("MEMO", "DP", "soft"),
        ("HEAP", "DIJK", "soft"),
    }
    actual_edges = {(e.from_kc, e.to_kc, e.type) for e in graph.edges}
    assert actual_edges == expected_edges

    # BIGO must be intentionally unconnected
    assert all(e.from_kc != "BIGO" and e.to_kc != "BIGO" for e in graph.edges)


def test_graph_rejects_duplicate_and_missing_kc_ids():
    raw_dup = _raw_canonical_graph()
    raw_dup["kcs"].append(copy.deepcopy(raw_dup["kcs"][0]))
    with pytest.raises(GraphValidationError, match="Duplicate KC ID"):
        validate_graph_data(raw_dup)

    raw_missing = _raw_canonical_graph()
    del raw_missing["kcs"][0]["id"]
    with pytest.raises(GraphValidationError):
        validate_graph_data(raw_missing)


def test_graph_loader_rejects_malformed_json_and_non_object_payload(tmp_path):
    malformed = tmp_path / "malformed-graph.json"
    malformed.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(GraphValidationError, match="Malformed JSON"):
        load_graph(malformed)

    with pytest.raises(GraphValidationError, match="must be a JSON object"):
        validate_graph_data([])  # type: ignore[arg-type]


def test_graph_rejects_unknown_endpoint_unsupported_type_self_edge_and_duplicate_edge():
    raw_unknown = _raw_canonical_graph()
    raw_unknown["edges"][0]["from"] = "NOPE"
    with pytest.raises(GraphValidationError, match="Unknown edge source"):
        validate_graph_data(raw_unknown)

    raw_type = _raw_canonical_graph()
    raw_type["edges"][0]["type"] = "optional"
    with pytest.raises(GraphValidationError):
        validate_graph_data(raw_type)

    raw_self = _raw_canonical_graph()
    raw_self["edges"].append({
        "from": "REC",
        "to": "REC",
        "type": "hard",
        "rationale": "Self loop test.",
        "source": "authors",
        "review": "pending_external_review",
    })
    with pytest.raises(GraphValidationError, match="Self-edge"):
        validate_graph_data(raw_self)

    raw_dup_edge = _raw_canonical_graph()
    raw_dup_edge["edges"].append(copy.deepcopy(raw_dup_edge["edges"][0]))
    with pytest.raises(GraphValidationError, match="Duplicate prerequisite edge"):
        validate_graph_data(raw_dup_edge)


def test_graph_rejects_direct_and_indirect_cycles():
    raw_direct = _raw_canonical_graph()
    raw_direct["edges"].append({
        "from": "MEMO",
        "to": "REC",
        "type": "hard",
        "rationale": "Direct 2-node cycle test.",
        "source": "authors",
        "review": "pending_external_review",
    })
    with pytest.raises(GraphValidationError, match="Directed cycle detected"):
        validate_graph_data(raw_direct)

    raw_indirect = _raw_canonical_graph()
    raw_indirect["edges"].append({
        "from": "DP",
        "to": "REC",
        "type": "hard",
        "rationale": "Indirect 3-node cycle test (REC -> MEMO -> DP -> REC).",
        "source": "authors",
        "review": "pending_external_review",
    })
    with pytest.raises(GraphValidationError, match="Directed cycle detected.*REC"):
        validate_graph_data(raw_indirect)



def test_curriculum_stages_partition_all_kcs_and_big_o_is_cross_cutting():
    graph = load_graph()
    staged = [kc_id for stage in graph.stages for kc_id in stage.kcs]
    assert len(staged) == len(set(staged)) == len(graph.kcs)
    assert set(staged) == graph.kc_ids
    assert [stage.id for stage in graph.stages] == [1, 2, 3, 4]
    assert [kc.id for kc in graph.kcs if kc.cross_cutting] == ["BIGO"]
    assert not any(
        edge.from_kc == "BIGO" or edge.to_kc == "BIGO"
        for edge in graph.edges
    )


def test_graph_rejects_kc_missing_from_curriculum_stages():
    raw = _raw_canonical_graph()
    raw["stages"][1]["kcs"].remove("TREE")
    with pytest.raises(GraphValidationError, match="include every KC exactly once"):
        validate_graph_data(raw)


def test_graph_rejects_cross_cutting_kc_as_prerequisite_endpoint():
    raw = _raw_canonical_graph()
    raw["edges"].append({
        "from": "BIGO",
        "to": "HEAP",
        "type": "soft",
        "rationale": "Cross-cutting analytical skill must not be a direct edge.",
        "source": "test",
        "review": "test",
    })
    with pytest.raises(GraphValidationError, match="Cross-cutting KCs cannot"):
        validate_graph_data(raw)
