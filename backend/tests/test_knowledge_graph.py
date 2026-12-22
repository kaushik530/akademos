from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.content.graph import load_graph  # noqa: E402

KC_KEYS = {
    "id",
    "name",
    "area",
    "difficulty",
    "difficulty_basis",
    "minutes",
    "objective",
    "cross_cutting",
}
EDGE_KEYS = {"from", "to", "type", "rationale", "source", "review"}


def test_missing_token_is_rejected_with_401(client):
    response = client.get("/api/knowledge-graph")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected_with_401(client):
    response = client.get(
        "/api/knowledge-graph",
        headers={"Authorization": "Bearer definitely-not-a-jwt"},
    )
    assert response.status_code == 401


def test_authenticated_learner_receives_canonical_graph(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/knowledge-graph", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    graph = load_graph()
    assert len(body["kcs"]) == 10
    assert len(body["edges"]) == 9
    assert [kc["id"] for kc in body["kcs"]] == [kc.id for kc in graph.kcs]
    assert body["stages"] == [stage.model_dump() for stage in graph.stages]
    assert body["kcs"][3]["cross_cutting"] is True
    assert [
        {"from": edge.from_kc, "to": edge.to_kc, "type": edge.type}
        for edge in graph.edges
    ] == [
        {"from": edge["from"], "to": edge["to"], "type": edge["type"]}
        for edge in body["edges"]
    ]

    for kc in body["kcs"]:
        assert set(kc) == KC_KEYS
    for edge in body["edges"]:
        assert set(edge) == EDGE_KEYS
        assert edge["type"] in {"hard", "soft"}


def test_graph_contains_all_expected_edges(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/knowledge-graph", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    edges = {(edge["from"], edge["to"]): edge["type"] for edge in body["edges"]}
    assert edges == {
        ("REC", "TREE"): "hard",
        ("REC", "MEMO"): "hard",
        ("STKQ", "GRAPH"): "hard",
        ("ARR", "HEAP"): "hard",
        ("GRAPH", "DIJK"): "hard",
        ("TREE", "HEAP"): "soft",
        ("ARR", "DP"): "soft",
        ("MEMO", "DP"): "soft",
        ("HEAP", "DIJK"): "soft",
    }

    # Every edge direction is prerequisite -> dependent.
    kc_ids = {kc["id"] for kc in body["kcs"]}
    for edge in body["edges"]:
        assert edge["from"] in kc_ids
        assert edge["to"] in kc_ids


def test_graph_endpoint_is_repeatable_and_not_learner_specific(
    client, user_factory
):
    _, headers_a = user_factory(email="graph-a@example.com")
    _, headers_b = user_factory(email="graph-b@example.com")

    first = client.get("/api/knowledge-graph", headers=headers_a)
    second = client.get("/api/knowledge-graph", headers=headers_a)
    other = client.get("/api/knowledge-graph", headers=headers_b)

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert other.status_code == 200, other.text
    assert first.json() == second.json() == other.json()


def test_fundamentals_track_still_sees_the_full_graph(client, user_factory):
    _, headers = user_factory()
    saved = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": "fundamentals",
            "daily_study_minutes": 60,
            "available_days": ["monday"],
        },
    )
    assert saved.status_code == 200, saved.text

    response = client.get("/api/knowledge-graph", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert {kc["id"] for kc in body["kcs"]} == {
        "ARR",
        "BIGO",
        "REC",
        "STKQ",
        "TREE",
        "HEAP",
        "GRAPH",
        "MEMO",
        "DP",
        "DIJK",
    }


def test_openapi_documents_the_knowledge_graph_endpoint(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200, response.text
    operation = response.json()["paths"]["/api/knowledge-graph"]["get"]
    assert "200" in operation["responses"]
    assert "401" in operation["responses"]
    assert operation.get("description")
