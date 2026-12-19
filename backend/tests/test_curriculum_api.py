"""API contract tests for the six Day 9 curriculum endpoints."""

from __future__ import annotations

import uuid

import pytest

from app.content.questions import load_questions
from app.curriculum.curriculum_validator import load_curriculum
from app.models import BKTState, Response

CURRICULUM_PATHS = [
    "/api/curriculum",
    "/api/curriculum/modules",
    "/api/curriculum/modules/arrays-and-strings",
    "/api/curriculum/concepts/ARR",
    "/api/curriculum/graph",
    "/api/curriculum/progress",
]

EXPECTED_MODULE_KEYS = [
    "programming-dsa-foundations",
    "arrays-and-strings",
    "searching-and-sorting",
    "hashing",
    "linked-lists",
    "stacks-and-queues",
    "trees-and-bsts",
    "heaps-and-priority-queues",
    "graphs",
    "greedy",
    "backtracking",
    "dynamic-programming",
    "advanced-problem-solving-patterns",
]

PROBABILITY_KEYS = {
    "p_known",
    "p_before",
    "p_after",
    "p_l0",
    "p_t",
    "p_s",
    "p_g",
    "p_g_mcq",
    "p_g_typed",
    "p_guess",
    "p_slip",
    "probability",
    "mastery_probability",
}


def _assert_no_raw_mastery_fields(value) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            assert key not in PROBABILITY_KEYS, f"raw mastery field leaked: {key}"
            assert key != "mastery", "legacy numeric mastery must not be exposed"
            _assert_no_raw_mastery_fields(child)
    elif isinstance(value, list):
        for child in value:
            _assert_no_raw_mastery_fields(child)


def _progress_concepts(body: dict) -> dict[str, dict]:
    return {
        concept["key"]: concept
        for module in body["modules"]
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    }


def _progress_modules(body: dict) -> dict[str, dict]:
    return {module["key"]: module for module in body["modules"]}


def _set_track(client, headers, depth: str) -> None:
    response = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": depth,
            "daily_study_minutes": 60,
            "available_days": ["monday", "tuesday"],
        },
    )
    assert response.status_code == 200, response.text


def _submit_correct_answers(client, headers, kc_id: str, count: int) -> int:
    bank = {question.id: question for question in load_questions()}
    submitted = 0
    while submitted < count:
        response = client.get("/api/assessments", headers=headers)
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["done"] is False, payload
        question = bank[payload["question"]["id"]]
        assert question.kc == kc_id, (question.kc, kc_id)
        result = client.post(
            "/api/assessments/submit",
            headers=headers,
            json={
                "question_id": question.id,
                "answer": question.answer.expected,
                "request_id": str(uuid.uuid4()),
            },
        )
        assert result.status_code == 200, result.text
        assert result.json()["correct"] is True
        submitted += 1
    return submitted


def _insert_bkt(
    db,
    user_id: int,
    kc_id: str,
    p_known: float,
    *,
    total: int = 2,
    correct: int,
) -> None:
    db.add(
        BKTState(
            user_id=user_id,
            kc_id=kc_id,
            p_known=p_known,
            total_answers=total,
            correct_answers=correct,
            wrong_answers=total - correct,
            parameter_version="day1-assumed-v1",
        )
    )
    db.commit()


# ---------------------------------------------------------------------------
# Authentication and errors
# ---------------------------------------------------------------------------


def test_all_curriculum_endpoints_require_jwt_bearer_auth(client):
    for path in CURRICULUM_PATHS:
        missing = client.get(path)
        assert missing.status_code == 401, (path, missing.text)
        assert missing.headers.get("www-authenticate") == "Bearer"

        malformed = client.get(path, headers={"Authorization": "Bearer not-a-token"})
        assert malformed.status_code == 401, (path, malformed.text)

        # The legacy client-supplied learner header is not authentication.
        legacy_header = client.get(path, headers={"X-Student-ID": str(uuid.uuid4())})
        assert legacy_header.status_code == 401, (path, legacy_header.text)


def test_unknown_module_and_concept_return_404(client, user_factory):
    _, headers = user_factory()

    module = client.get("/api/curriculum/modules/not-a-module", headers=headers)
    assert module.status_code == 404
    assert "Unknown curriculum module" in module.json()["detail"]

    concept = client.get("/api/curriculum/concepts/NOPE", headers=headers)
    assert concept.status_code == 404
    assert "Unknown concept" in concept.json()["detail"]

    out_of_scope = client.get(
        "/api/curriculum/concepts/DIJK?scope=fundamentals", headers=headers
    )
    assert out_of_scope.status_code == 404
    assert "fundamentals" in out_of_scope.json()["detail"]


def test_invalid_scope_query_returns_422(client, user_factory):
    _, headers = user_factory()
    for path in CURRICULUM_PATHS:
        response = client.get(f"{path}?scope=advanced", headers=headers)
        assert response.status_code == 422, (path, response.text)


# ---------------------------------------------------------------------------
# Catalog endpoints (no learner progress)
# ---------------------------------------------------------------------------


def test_overview_exposes_curriculum_metadata_scopes_and_proficiency_framework(
    client, user_factory
):
    _, headers = user_factory()
    response = client.get("/api/curriculum", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["curriculum_key"] == "dsa"
    assert body["version"] == "day9-v1"
    assert body["title"] == "Akademos DSA Curriculum"
    assert body["description"]
    assert body["scope"] is None
    assert body["module_count"] == 13
    assert body["topic_count"] == 31
    assert body["subtopic_count"] == 56
    assert body["concept_count"] == 61
    assert body["edge_count"] == 99

    assert [scope["key"] for scope in body["scopes"]] == [
        "fundamentals",
        "interview_ready",
    ]
    scopes = {scope["key"]: scope for scope in body["scopes"]}
    assert scopes["fundamentals"]["concept_count"] == 57
    assert scopes["fundamentals"]["audience"] == "beginner-intermediate"
    assert scopes["interview_ready"]["concept_count"] == 61
    assert scopes["interview_ready"]["audience"] == "intermediate-advanced"

    assert [level["level"] for level in body["proficiency_levels"]] == [1, 2, 3, 4, 5]
    assert [level["name"] for level in body["proficiency_levels"]] == [
        "Recognise",
        "Understand",
        "Implement",
        "Apply",
        "Optimise",
    ]

    modules = body["modules"]
    assert [module["key"] for module in modules] == EXPECTED_MODULE_KEYS
    assert all(module["scopes"] == ["fundamentals", "interview_ready"] for module in modules)
    assert sum(module["concept_count"] for module in modules) == 61
    assert sum(module["topic_count"] for module in modules) == 31
    assert sum(module["subtopic_count"] for module in modules) == 56
    assert sum(module["estimated_minutes"] for module in modules) == 1935
    for module in modules:
        assert module["fundamentals_concept_count"] <= module["interview_ready_concept_count"]
        assert module["interview_ready_concept_count"] == module["concept_count"]
        assert module["estimated_minutes"] > 0
        assert module["description"]

    fundamentals = client.get("/api/curriculum?scope=fundamentals", headers=headers)
    assert fundamentals.status_code == 200
    fundamentals_body = fundamentals.json()
    assert fundamentals_body["scope"] == "fundamentals"
    assert fundamentals_body["module_count"] == 13
    assert fundamentals_body["topic_count"] == 30
    assert fundamentals_body["subtopic_count"] == 53
    assert fundamentals_body["concept_count"] == 57
    assert fundamentals_body["edge_count"] == 90
    assert sum(
        module["concept_count"] for module in fundamentals_body["modules"]
    ) == 57
    assert sum(
        module["estimated_minutes"] for module in fundamentals_body["modules"]
    ) == 1765

    interview = client.get("/api/curriculum?scope=interview_ready", headers=headers)
    assert interview.status_code == 200
    interview_body = interview.json()
    assert interview_body["concept_count"] == 61
    assert interview_body["edge_count"] == 99
    assert interview_body["topic_count"] == 31


def test_catalog_endpoints_are_identical_for_different_learners(
    client, user_factory, db_session
):
    user_a, headers_a = user_factory(name="Learner A")
    user_b, headers_b = user_factory(name="Learner B")
    _set_track(client, headers_a, "fundamentals")
    _insert_bkt(db_session, user_a["id"], "ARR", 0.95, correct=2)

    for path in (
        "/api/curriculum",
        "/api/curriculum/modules",
        "/api/curriculum/modules/dynamic-programming",
        "/api/curriculum/concepts/ARR",
        "/api/curriculum/graph",
    ):
        a = client.get(path, headers=headers_a)
        b = client.get(path, headers=headers_b)
        assert a.status_code == 200, (path, a.text)
        assert b.status_code == 200, (path, b.text)
        assert a.json() == b.json(), path

    # Catalog requests never create learner progress rows.
    assert db_session.query(Response).filter(Response.user_id == user_b["id"]).count() == 0
    assert (
        db_session.query(BKTState).filter(BKTState.user_id == user_b["id"]).count()
        == 0
    )


def test_modules_endpoint_lists_thirteen_modules_with_scope_filters(
    client, user_factory
):
    _, headers = user_factory()
    response = client.get("/api/curriculum/modules", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["curriculum_key"] == "dsa"
    assert body["scope"] is None
    assert body["module_count"] == 13
    assert body["concept_count"] == 61
    assert [module["key"] for module in body["modules"]] == EXPECTED_MODULE_KEYS

    fundamentals = client.get(
        "/api/curriculum/modules?scope=fundamentals", headers=headers
    ).json()
    assert fundamentals["scope"] == "fundamentals"
    assert fundamentals["module_count"] == 13
    assert fundamentals["concept_count"] == 57
    for module in fundamentals["modules"]:
        assert module["concept_count"] == module["fundamentals_concept_count"]
    graphs = next(m for m in fundamentals["modules"] if m["key"] == "graphs")
    assert graphs["concept_count"] == 3
    assert graphs["topic_count"] == 2
    assert graphs["subtopic_count"] == 3
    assert graphs["interview_ready_concept_count"] == 5

    interview = client.get(
        "/api/curriculum/modules?scope=interview_ready", headers=headers
    ).json()
    assert interview["concept_count"] == 61


def test_module_detail_returns_full_hierarchy_and_prerequisite_edges(
    client, user_factory
):
    _, headers = user_factory()
    response = client.get(
        "/api/curriculum/modules/dynamic-programming", headers=headers
    )
    assert response.status_code == 200, response.text
    module = response.json()

    assert module["key"] == "dynamic-programming"
    assert module["name"] == "Dynamic Programming"
    assert module["domain"] == "dsa"
    assert module["topic_count"] == 2
    assert module["subtopic_count"] == 5
    assert module["concept_count"] == 6
    assert module["estimated_minutes"] == 235
    assert module["scopes"] == ["fundamentals", "interview_ready"]
    assert [topic["key"] for topic in module["topics"]] == [
        "dp-foundations",
        "dp-patterns",
    ]
    assert [subtopic["key"] for subtopic in module["topics"][0]["subtopics"]] == [
        "overlapping-subproblems",
        "dp-formulation",
    ]
    concept_keys = [
        concept["key"]
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    ]
    assert concept_keys == [
        "MEMO",
        "DP_1D",
        "DP",
        "DP_2D",
        "DP_SEQUENCE",
        "DP_KNAPSACK",
    ]

    dp = next(
        concept
        for topic in module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
        if concept["key"] == "DP"
    )
    assert dp["name"] == "Dynamic Programming (coin change target)"
    assert dp["objectives"]
    assert dp["fundamentals_depth"] is None
    assert dp["fundamentals_target_label"] is None
    assert dp["interview_ready_depth"] == 5
    assert dp["interview_ready_target_label"] == "L5 Optimise"
    assert dp["scopes"] == ["interview_ready"]
    prereqs = {row["prerequisite_key"]: row["edge_type"] for row in dp["prerequisites"]}
    assert prereqs == {"ARR": "hard", "MEMO": "hard", "DP_1D": "soft"}
    for row in dp["prerequisites"]:
        assert row["name"]
        assert row["module_key"]
        assert row["module_name"]
        assert row["rationale"]

    fundamentals = client.get(
        "/api/curriculum/modules/dynamic-programming?scope=fundamentals",
        headers=headers,
    )
    assert fundamentals.status_code == 200
    fundamentals_module = fundamentals.json()
    assert fundamentals_module["concept_count"] == 5
    assert fundamentals_module["subtopic_count"] == 5
    fundamentals_keys = [
        concept["key"]
        for topic in fundamentals_module["topics"]
        for subtopic in topic["subtopics"]
        for concept in subtopic["concepts"]
    ]
    assert "DP" not in fundamentals_keys
    assert fundamentals_keys == [
        "MEMO",
        "DP_1D",
        "DP_2D",
        "DP_SEQUENCE",
        "DP_KNAPSACK",
    ]

    # Every module is retrievable and covers all catalog concepts exactly once.
    catalog = load_curriculum()
    seen = []
    for module_key in EXPECTED_MODULE_KEYS:
        detail = client.get(
            f"/api/curriculum/modules/{module_key}", headers=headers
        )
        assert detail.status_code == 200, (module_key, detail.text)
        detail_body = detail.json()
        assert detail_body["concept_count"] == len(
            [
                concept
                for topic in detail_body["topics"]
                for subtopic in topic["subtopics"]
                for concept in subtopic["concepts"]
            ]
        )
        seen.extend(
            concept["key"]
            for topic in detail_body["topics"]
            for subtopic in topic["subtopics"]
            for concept in subtopic["concepts"]
        )
    assert sorted(seen) == sorted(concept.key for concept in catalog.concepts)
    assert len(seen) == len(set(seen)) == 61


def test_concept_detail_includes_objectives_depths_and_real_relations(
    client, user_factory
):
    _, headers = user_factory()
    dijk = client.get("/api/curriculum/concepts/DIJK", headers=headers)
    assert dijk.status_code == 200, dijk.text
    body = dijk.json()

    assert body["key"] == "DIJK"
    assert body["name"] == "Dijkstra's Algorithm"
    assert body["description"]
    assert body["objectives"]
    assert body["domain"] == "dsa"
    assert body["difficulty"] == 3
    assert body["estimated_minutes"] == 45
    assert body["fundamentals_depth"] is None
    assert body["fundamentals_target_label"] is None
    assert body["interview_ready_depth"] == 5
    assert body["interview_ready_target_label"] == "L5 Optimise"
    assert body["scopes"] == ["interview_ready"]
    assert body["module_key"] == "graphs"
    assert body["module_name"] == "Graphs"
    assert body["topic_key"] == "weighted-shortest-paths"
    assert body["topic_name"] == "Weighted Shortest Paths"
    assert body["subtopic_key"] == "dijkstra"
    assert body["subtopic_name"] == "Dijkstra's Algorithm"
    assert {
        row["prerequisite_key"]: row["edge_type"] for row in body["prerequisites"]
    } == {"GRAPH": "hard", "HEAP": "hard"}
    assert body["dependents"] == []

    arr = client.get("/api/curriculum/concepts/ARR", headers=headers)
    assert arr.status_code == 200
    arr_body = arr.json()
    assert arr_body["prerequisites"] == []
    dependent_edges = {
        row["concept_key"]: row["edge_type"] for row in arr_body["dependents"]
    }
    assert dependent_edges["HEAP"] == "hard"
    assert dependent_edges["DP"] == "hard"
    assert dependent_edges["ARR_TWOPTR"] == "hard"
    for row in arr_body["dependents"]:
        assert row["name"]
        assert row["module_key"]
        assert row["module_name"]
        assert row["rationale"]

    catalog = load_curriculum()
    for concept in catalog.concepts:
        detail = client.get(
            f"/api/curriculum/concepts/{concept.key}", headers=headers
        )
        assert detail.status_code == 200, (concept.key, detail.text)
        detail_body = detail.json()
        assert detail_body["objectives"] == list(concept.objectives)
        assert detail_body["fundamentals_depth"] == concept.fundamentals_depth
        assert detail_body["interview_ready_depth"] == concept.interview_ready_depth
        assert {
            row["prerequisite_key"] for row in detail_body["prerequisites"]
        } == set(catalog.hard_prerequisites_of(concept.key)) | set(
            catalog.soft_prerequisites_of(concept.key)
        )


def test_graph_endpoint_returns_real_typed_prerequisite_edges(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/curriculum/graph", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    catalog = load_curriculum()

    assert body["scope"] is None
    assert body["node_count"] == 61
    assert body["edge_count"] == 99
    assert [node["key"] for node in body["nodes"]] == [
        concept.key for concept in catalog.concepts
    ]
    for node in body["nodes"]:
        assert node["name"]
        assert node["module_key"]
        assert node["module_name"]
        assert node["topic_key"]
        assert node["subtopic_key"]
        assert node["estimated_minutes"] > 0
        assert node["scopes"]

    expected_edges = {
        (edge.from_key, edge.to_key): (edge.edge_type, edge.rationale)
        for edge in catalog.edges
    }
    actual_edges = {
        (edge["from_key"], edge["to_key"]): (edge["edge_type"], edge["rationale"])
        for edge in body["edges"]
    }
    assert actual_edges == expected_edges
    assert actual_edges[("REC", "TREE")][0] == "hard"
    assert actual_edges[("TREE", "HEAP")][0] == "soft"
    node_keys = {node["key"] for node in body["nodes"]}
    for from_key, to_key in actual_edges:
        assert from_key in node_keys
        assert to_key in node_keys

    fundamentals = client.get(
        "/api/curriculum/graph?scope=fundamentals", headers=headers
    )
    assert fundamentals.status_code == 200
    fundamentals_body = fundamentals.json()
    assert fundamentals_body["scope"] == "fundamentals"
    assert fundamentals_body["node_count"] == 57
    assert fundamentals_body["edge_count"] == 90
    fundamentals_nodes = {node["key"] for node in fundamentals_body["nodes"]}
    assert "DIJK" not in fundamentals_nodes
    assert "DP" not in fundamentals_nodes
    assert "GRAPH_MST" not in fundamentals_nodes
    assert "TREE_LCA" not in fundamentals_nodes
    for edge in fundamentals_body["edges"]:
        assert edge["from_key"] in fundamentals_nodes
        assert edge["to_key"] in fundamentals_nodes

    interview = client.get(
        "/api/curriculum/graph?scope=interview_ready", headers=headers
    ).json()
    assert interview["node_count"] == 61
    assert interview["edge_count"] == 99


# ---------------------------------------------------------------------------
# Progress endpoint
# ---------------------------------------------------------------------------


def test_progress_defaults_to_interview_ready_and_is_read_only(
    client, user_factory, db_session
):
    user, headers = user_factory()
    response = client.get("/api/curriculum/progress", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    _assert_no_raw_mastery_fields(body)

    assert body["curriculum_key"] == "dsa"
    assert body["curriculum_version"] == "day9-v1"
    assert body["scope"] == "interview_ready"
    assert body["scope_source"] == "default"
    assert body["summary"] == {
        "total_concepts": 61,
        "mastered_count": 0,
        "learning_count": 0,
        "weak_count": 0,
        "not_started_count": 61,
        "locked_count": 57,
        "started_count": 0,
        "eligible_count": 4,
    }
    assert len(body["modules"]) == 13
    assert [module["key"] for module in body["modules"]] == EXPECTED_MODULE_KEYS
    concepts = _progress_concepts(body)
    assert len(concepts) == 61
    assert {"DIJK", "DP", "GRAPH_MST", "TREE_LCA"} <= set(concepts)
    assert concepts["ARR"]["mastery_label"] == "no_evidence"
    assert concepts["ARR"]["mastery_status"] == "not_started"
    assert concepts["ARR"]["target_depth"] == 4
    assert concepts["ARR"]["target_depth_label"] == "L4 Apply"
    assert concepts["DIJK"]["target_depth_label"] == "L5 Optimise"
    assert body["next_concept"]["key"] == "ARR"
    assert body["next_concept"]["reason"] == "prerequisite_unlocked"
    assert body["next_concept"]["module_name"] == "Arrays & Strings"
    assert body["next_concept"]["unlocks_count"] == 20
    assert sum(1 for concept in concepts.values() if concept["is_next"]) == 1
    assert body["weak_concepts"] == []

    # Read-only: no BKT state, responses, or preferences were created.
    assert db_session.query(BKTState).filter(BKTState.user_id == user["id"]).count() == 0
    assert db_session.query(Response).filter(Response.user_id == user["id"]).count() == 0


def test_progress_uses_saved_track_and_supports_query_override(client, user_factory):
    _, headers = user_factory()
    _set_track(client, headers, "fundamentals")

    body = client.get("/api/curriculum/progress", headers=headers).json()
    assert body["scope"] == "fundamentals"
    assert body["scope_source"] == "preferences"
    assert body["summary"]["total_concepts"] == 57
    assert body["summary"]["locked_count"] == 53
    concepts = _progress_concepts(body)
    assert "DIJK" not in concepts
    assert "DP" not in concepts
    assert concepts["ARR"]["target_depth"] == 3
    assert concepts["ARR"]["target_depth_label"] == "L3 Implement"
    assert body["next_concept"]["key"] == "ARR"
    assert body["next_concept"]["unlocks_count"] == 19

    override = client.get(
        "/api/curriculum/progress?scope=interview_ready", headers=headers
    ).json()
    assert override["scope"] == "interview_ready"
    assert override["scope_source"] == "query"
    assert override["summary"]["total_concepts"] == 61
    assert override["next_concept"]["target_depth"] == 4

    _set_track(client, headers, "interview_ready")
    body = client.get("/api/curriculum/progress", headers=headers).json()
    assert body["scope"] == "interview_ready"
    assert body["scope_source"] == "preferences"

    fundamentals_override = client.get(
        "/api/curriculum/progress?scope=fundamentals", headers=headers
    ).json()
    assert fundamentals_override["scope"] == "fundamentals"
    assert fundamentals_override["scope_source"] == "query"
    assert fundamentals_override["summary"]["total_concepts"] == 57


def test_progress_uses_existing_bkt_state_and_regenerates_after_assessment(
    client, user_factory, db_session
):
    user_a, headers_a = user_factory(name="Assessed Learner")
    user_b, headers_b = user_factory(name="Fresh Learner")
    _set_track(client, headers_a, "fundamentals")
    _set_track(client, headers_b, "fundamentals")

    assert _submit_correct_answers(client, headers_a, "ARR", 2) == 2

    progress_a = client.get("/api/curriculum/progress", headers=headers_a)
    assert progress_a.status_code == 200, progress_a.text
    body_a = progress_a.json()
    _assert_no_raw_mastery_fields(body_a)

    assert body_a["scope"] == "fundamentals"
    assert body_a["summary"]["mastered_count"] == 1
    assert body_a["summary"]["started_count"] == 1
    assert body_a["summary"]["weak_count"] == 0
    concepts_a = _progress_concepts(body_a)
    arr = concepts_a["ARR"]
    assert arr["mastery_label"] == "looks_solid"
    assert arr["mastery_status"] == "mastered"
    assert arr["evidence_count"] == 2
    assert arr["correct_answers"] == 2
    assert arr["wrong_answers"] == 0
    assert arr["eligible"] is False
    assert arr["locked"] is False
    assert arr["is_next"] is False
    # The adaptive recommendation regenerates from the new evidence.
    assert body_a["next_concept"]["key"] == "REC"
    assert body_a["next_concept"]["reason"] == "prerequisite_unlocked"
    assert body_a["weak_concepts"] == []

    progress_b = client.get("/api/curriculum/progress", headers=headers_b).json()
    assert progress_b["summary"]["mastered_count"] == 0
    assert progress_b["summary"]["started_count"] == 0
    assert _progress_concepts(progress_b)["ARR"]["mastery_status"] == "not_started"
    assert progress_b["next_concept"]["key"] == "ARR"

    # Reading progress does not mutate BKT state.
    state_before = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user_a["id"], BKTState.kc_id == "ARR")
        .one()
    )
    snapshot_before = (
        state_before.p_known,
        state_before.total_answers,
        state_before.correct_answers,
        state_before.wrong_answers,
    )
    db_session.expire_all()
    client.get("/api/curriculum/progress", headers=headers_a)
    client.get("/api/curriculum/progress", headers=headers_a)
    state_after = (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user_a["id"], BKTState.kc_id == "ARR")
        .one()
    )
    assert (
        state_after.p_known,
        state_after.total_answers,
        state_after.correct_answers,
        state_after.wrong_answers,
    ) == snapshot_before


def test_progress_prioritises_weak_eligible_concepts_and_locks_weak_dependents(
    client, user_factory, db_session
):
    user_a, headers_a = user_factory(name="Weak Ready")
    _insert_bkt(db_session, user_a["id"], "ARR", 0.90, correct=2)
    _insert_bkt(db_session, user_a["id"], "STKQ", 0.10, correct=0)

    body = client.get(
        "/api/curriculum/progress?scope=fundamentals", headers=headers_a
    ).json()
    concepts = _progress_concepts(body)
    assert concepts["STKQ"]["mastery_label"] == "needs_practice"
    assert concepts["STKQ"]["mastery_status"] == "weak"
    assert concepts["STKQ"]["eligible"] is True
    assert body["next_concept"]["key"] == "STKQ"
    assert body["next_concept"]["reason"] == "weak_mastery_ready"
    assert [item["key"] for item in body["weak_concepts"]] == ["STKQ"]
    assert body["weak_concepts"][0]["mastery_label"] == "needs_practice"
    assert body["weak_concepts"][0]["evidence_count"] == 2

    user_b, headers_b = user_factory(name="Weak Locked")
    _insert_bkt(db_session, user_b["id"], "GRAPH", 0.10, correct=0)
    body_b = client.get(
        "/api/curriculum/progress?scope=fundamentals", headers=headers_b
    ).json()
    concepts_b = _progress_concepts(body_b)
    assert concepts_b["GRAPH"]["mastery_status"] == "weak"
    assert concepts_b["GRAPH"]["hard_prerequisites_met"] is False
    assert concepts_b["GRAPH"]["locked"] is True
    assert concepts_b["GRAPH"]["eligible"] is False
    assert body_b["next_concept"]["key"] == "ARR"
    assert [item["key"] for item in body_b["weak_concepts"]] == ["GRAPH"]


def test_progress_scope_filtering_hides_interview_only_extensions(client, user_factory):
    _, headers = user_factory()
    fundamentals = client.get(
        "/api/curriculum/progress?scope=fundamentals", headers=headers
    ).json()
    interview = client.get(
        "/api/curriculum/progress?scope=interview_ready", headers=headers
    ).json()

    fundamentals_keys = set(_progress_concepts(fundamentals))
    interview_keys = set(_progress_concepts(interview))
    assert len(fundamentals_keys) == 57
    assert len(interview_keys) == 61
    assert fundamentals_keys < interview_keys
    assert interview_keys - fundamentals_keys == {
        "DIJK",
        "DP",
        "GRAPH_MST",
        "TREE_LCA",
    }
    assert fundamentals["next_concept"]["unlocks_count"] == 19
    assert interview["next_concept"]["unlocks_count"] == 20
    modules = _progress_modules(fundamentals)
    assert modules["graphs"]["summary"]["total_concepts"] == 3
    assert _progress_modules(interview)["graphs"]["summary"]["total_concepts"] == 5
