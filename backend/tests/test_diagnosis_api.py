from __future__ import annotations

from pathlib import Path
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.bkt import BKTState, BKTTrace  # noqa: E402
from app.models.learner_preferences import LearnerPreferences  # noqa: E402
from app.models.response import Response  # noqa: E402
from app.services.auth_service import create_access_token  # noqa: E402

FORBIDDEN_PUBLIC_KEYS = {
    "answer",
    "expected",
    "accepted_variants",
    "explanation",
    "misconception",
    "reviewed_by",
    "review_status",
    "author",
}
PUBLIC_PROBE_KEYS = {
    "id",
    "primary_kc",
    "tagged_kcs",
    "kind",
    "format",
    "stem",
    "options",
}


def _assert_no_public_key(payload) -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            assert key not in FORBIDDEN_PUBLIC_KEYS, f"Leaked field: {key}"
            _assert_no_public_key(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_no_public_key(item)


def _wrong_answer(question) -> str:
    if question.format == "typed":
        return "definitely-wrong"
    correct = question.answer.expected
    return next(option.id for option in question.options if option.id != correct)


def _submit(client, headers, question, *, correct: bool) -> None:
    answer = question.answer.expected if correct else _wrong_answer(question)
    response = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "question_id": question.id,
            "answer": answer,
            "request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["correct"] is correct


def _set_track(client, headers, depth: str) -> None:
    response = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": depth,
            "daily_study_minutes": 60,
            "available_days": ["monday"],
        },
    )
    assert response.status_code == 200, response.text


def _findings_by_kc(body: dict) -> dict[str, dict]:
    return {finding["kc_id"]: finding for finding in body["findings"]}


def _database_snapshot(db, user_id: int) -> dict:
    db.expire_all()
    preferences = (
        db.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user_id)
        .one_or_none()
    )
    return {
        "responses": [
            (
                row.id,
                row.question_id,
                row.primary_kc,
                list(row.tagged_kcs or []),
                row.answer,
                row.correct,
                row.request_id,
                row.submitted_at,
            )
            for row in db.query(Response)
            .filter(Response.user_id == user_id)
            .order_by(Response.id)
            .all()
        ],
        "bkt_states": [
            (
                row.id,
                row.kc_id,
                row.p_known,
                row.total_answers,
                row.correct_answers,
                row.wrong_answers,
                row.parameter_version,
                row.updated_at,
            )
            for row in db.query(BKTState)
            .filter(BKTState.user_id == user_id)
            .order_by(BKTState.id)
            .all()
        ],
        "bkt_traces": [
            (
                row.id,
                row.response_id,
                row.kc_id,
                row.p_before,
                row.p_after,
                row.label_after,
                row.parameter_version,
                row.created_at,
            )
            for row in db.query(BKTTrace)
            .filter(BKTTrace.user_id == user_id)
            .order_by(BKTTrace.id)
            .all()
        ],
        "preferences": None
        if preferences is None
        else (
            preferences.id,
            preferences.subject,
            preferences.desired_depth,
            preferences.daily_study_minutes,
            list(preferences.available_days),
            preferences.target_date,
            preferences.created_at,
            preferences.updated_at,
        ),
    }


# --- A. Authentication -----------------------------------------------------


def test_missing_token_is_rejected_with_401(client):
    response = client.get("/api/diagnosis/DP")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected_with_401(client):
    response = client.get(
        "/api/diagnosis/DP",
        headers={"Authorization": "Bearer definitely-not-a-jwt"},
    )
    assert response.status_code == 401


def test_expired_token_is_rejected_with_401(client, user_factory):
    user, _ = user_factory()
    expired = create_access_token(user["id"], expires_minutes=-1)
    response = client.get(
        "/api/diagnosis/DP",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401


def test_authenticated_learner_receives_diagnosis(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/diagnosis/DP", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["target_kc"] == "DP"
    assert body["outcome"] == "insufficient_evidence"


# --- B. Target validation --------------------------------------------------


def test_all_bank_and_graph_target_ids_are_accepted(client, user_factory):
    _, headers = user_factory()
    for target_kc in ("ARR", "BIGO", "REC", "STKQ", "TREE", "HEAP", "GRAPH", "MEMO", "DP", "DIJK"):
        response = client.get(f"/api/diagnosis/{target_kc}", headers=headers)
        assert response.status_code == 200, f"{target_kc}: {response.text}"
        assert response.json()["target_kc"] == target_kc


def test_unknown_or_case_mismatched_target_returns_404(client, user_factory):
    _, headers = user_factory()
    for target_kc in ("NOPE", "dp", "dijk"):
        response = client.get(f"/api/diagnosis/{target_kc}", headers=headers)
        assert response.status_code == 404, response.text
        assert "Unknown target KC" in response.json()["detail"]


def test_missing_target_evidence_is_a_normal_diagnostic_result(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["reasons"] == ["missing_evidence"]
    assert body["target_evidence"] is None
    assert body["primary_root_kc"] is None
    assert body["findings"] == []
    assert body["recommended_probes"] == []
    assert body["further_investigation_possible"] is False


def test_valid_kc_without_question_coverage_is_not_an_error(client, user_factory):
    _, headers = user_factory()
    for target_kc in ("BIGO", "TREE"):
        response = client.get(f"/api/diagnosis/{target_kc}", headers=headers)
        assert response.status_code == 200, response.text
        assert response.json()["outcome"] == "insufficient_evidence"


# --- C. Diagnosis outcomes -------------------------------------------------


def test_one_correct_target_answer_keeps_no_evidence_label(
    client, user_factory, questions
):
    """Single correct answer must not establish mastery or no_struggle."""
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=True)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["target_evidence"] == {
        "label": "no_evidence",
        "total_answers": 1,
        "correct_answers": 1,
        "wrong_answers": 0,
    }
    assert body["outcome"] == "insufficient_evidence"
    assert body["reasons"] == ["single_correct"]
    assert body["primary_root_kc"] is None
    assert body["findings"] == []
    assert body["recommended_probes"] == []
    assert body["further_investigation_possible"] is False


def test_unclear_target_with_one_correct_and_one_wrong_is_not_no_struggle(
    client, user_factory, questions
):
    """Reproduce the Swagger case: latest answer correct, overall label unclear."""
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    for prefix in ("DP", "DIJK"):
        _submit(client, headers, by_id[f"{prefix}-DIAG-01"], correct=False)
        _submit(client, headers, by_id[f"{prefix}-DIAG-02"], correct=True)

    for target_kc in ("DP", "DIJK"):
        response = client.get(f"/api/diagnosis/{target_kc}", headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["target_evidence"] == {
            "label": "unclear",
            "total_answers": 2,
            "correct_answers": 1,
            "wrong_answers": 1,
        }
        assert body["outcome"] == "insufficient_evidence"
        assert body["outcome"] != "no_struggle"
        assert "unclear_not_wrong_majority" in body["reasons"]
        assert body["findings"] == []
        assert body["recommended_probes"] == []


def test_two_wrong_target_answers_trigger_prerequisite_investigation(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["DIJK-DIAG-02"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["target_evidence"] == {
        "label": "needs_practice",
        "total_answers": 2,
        "correct_answers": 0,
        "wrong_answers": 2,
    }
    assert body["outcome"] == "insufficient_evidence"
    assert body["reasons"] == ["target_struggle"]
    findings = _findings_by_kc(body)
    assert "GRAPH" in findings
    assert "HEAP" in findings
    assert body["recommended_probes"]
    assert body["further_investigation_possible"] is True


def test_two_correct_target_answers_produce_no_struggle(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=True)
    _submit(client, headers, by_id["DIJK-DIAG-02"], correct=True)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["target_evidence"] == {
        "label": "looks_solid",
        "total_answers": 2,
        "correct_answers": 2,
        "wrong_answers": 0,
    }
    assert body["outcome"] == "no_struggle"
    assert body["primary_root_kc"] is None
    assert body["findings"] == []
    assert body["recommended_probes"] == []
    assert body["further_investigation_possible"] is False


def test_wrong_target_only_gives_insufficient_evidence_with_multiple_findings(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["reasons"] == ["target_struggle"]
    assert body["target_evidence"] == {
        "label": "no_evidence",
        "total_answers": 1,
        "correct_answers": 0,
        "wrong_answers": 1,
    }
    assert body["primary_root_kc"] is None

    findings = _findings_by_kc(body)
    assert set(findings) == {"GRAPH", "HEAP", "ARR", "STKQ", "TREE", "REC"}
    for kc_id in ("GRAPH", "HEAP"):
        finding = findings[kc_id]
        assert finding["state"] == "inconclusive"
        assert finding["distance"] == 1
        assert finding["is_soft_path"] is (kc_id == "HEAP")
        assert finding["path"] == ["DIJK", kc_id]
        assert "missing_evidence" in finding["reasons"]
    assert findings["ARR"]["distance"] == 2
    assert findings["STKQ"]["distance"] == 2
    assert findings["TREE"]["distance"] == 2
    assert findings["REC"]["distance"] == 3


def test_confirmed_heap_gap_is_helpful_for_dijkstra_but_not_a_required_root(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["HEAP-DIAG-01"], correct=False)
    _submit(client, headers, by_id["HEAP-DIAG-02"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["primary_root_kc"] is None

    heap = _findings_by_kc(body)["HEAP"]
    assert heap["state"] == "confirmed"
    assert heap["distance"] == 1
    assert heap["is_soft_path"] is True
    assert heap["total_answers"] == 2
    assert heap["correct_answers"] == 0
    assert heap["wrong_answers"] == 2
    # GRAPH remains honestly inconclusive and unresolved.
    assert _findings_by_kc(body)["GRAPH"]["state"] == "inconclusive"


def test_suspected_prerequisite_gap_from_single_wrong_answer(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["HEAP-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["primary_root_kc"] is None

    heap = _findings_by_kc(body)["HEAP"]
    assert heap["state"] == "suspected"
    assert heap["is_soft_path"] is True
    assert "single_incorrect" in heap["reasons"]
    assert heap["total_answers"] == 1
    assert heap["wrong_answers"] == 1


def test_inconclusive_prerequisite_evidence_never_confirms_gap(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["GRAPH-DIAG-01"], correct=True)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["primary_root_kc"] is None
    graph = _findings_by_kc(body)["GRAPH"]
    assert graph["state"] == "inconclusive"
    assert "single_correct" in graph["reasons"]
    assert graph["total_answers"] == 1
    assert graph["correct_answers"] == 1
    assert _findings_by_kc(body)["HEAP"]["state"] == "inconclusive"


def test_rejected_prerequisites_point_to_target_itself(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["GRAPH-DIAG-01"], correct=True)
    _submit(client, headers, by_id["GRAPH-DIAG-02"], correct=True)
    _submit(client, headers, by_id["HEAP-DIAG-01"], correct=True)
    _submit(client, headers, by_id["HEAP-DIAG-02"], correct=True)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "target_itself"
    assert body["primary_root_kc"] is None
    findings = _findings_by_kc(body)
    assert findings["GRAPH"]["state"] == "rejected"
    assert findings["HEAP"]["state"] == "rejected"


def test_soft_prerequisite_path_with_available_bank_is_honest(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "insufficient_evidence"
    assert body["primary_root_kc"] is None

    findings = _findings_by_kc(body)
    tree = findings["TREE"]
    assert tree["state"] == "inconclusive"
    assert tree["is_soft_path"] is True
    assert tree["path"] == ["DIJK", "HEAP", "TREE"]
    assert "soft_prerequisite" in tree["reasons"]
    assert "bank_missing" not in tree["reasons"]
    # TREE's soft status never promotes it to primary root.
    assert body["primary_root_kc"] != "TREE"


# --- D. Probe serialization ------------------------------------------------


def test_recommended_graph_and_heap_probes_are_public_questions(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    probe_ids = [probe["id"] for probe in body["recommended_probes"]]
    assert probe_ids == [
        "GRAPH-DIAG-01",
        "GRAPH-DIAG-02",
        "HEAP-DIAG-01",
        "HEAP-DIAG-02",
    ]
    assert body["further_investigation_possible"] is True

    for probe in body["recommended_probes"]:
        assert set(probe) == PUBLIC_PROBE_KEYS
        assert probe["kind"] == "diagnostic"
        assert probe["primary_kc"] in {"GRAPH", "HEAP"}
        assert probe["stem"].strip()
        if probe["format"] == "mcq":
            assert len(probe["options"]) == 4
        else:
            assert probe["options"] is None

    _assert_no_public_key(body)


def test_probe_serialization_never_leaks_answer_keys_for_any_scenario(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["HEAP-DIAG-01"], correct=False)

    for target in ("DIJK", "HEAP", "DP", "BIGO", "TREE"):
        response = client.get(f"/api/diagnosis/{target}", headers=headers)
        assert response.status_code == 200, response.text
        _assert_no_public_key(response.json())


def test_already_answered_probe_is_excluded(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["GRAPH-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    probe_ids = [probe["id"] for probe in body["recommended_probes"]]
    assert "GRAPH-DIAG-01" not in probe_ids
    assert "GRAPH-DIAG-02" in probe_ids
    assert "HEAP-DIAG-01" in probe_ids
    assert "HEAP-DIAG-02" in probe_ids
    # GRAPH has one wrong answer, so only one GRAPH probe remains.
    assert sum(probe_id.startswith("GRAPH-") for probe_id in probe_ids) == 1


def test_probe_limits_are_preserved(client, user_factory, questions):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    probe_ids = [probe["id"] for probe in response.json()["recommended_probes"]]
    assert len(probe_ids) == 4
    assert len(probe_ids) <= 4
    for kc in ("GRAPH", "HEAP"):
        assert sum(probe_id.startswith(f"{kc}-") for probe_id in probe_ids) <= 2


def test_tree_bank_is_available_but_soft_path_is_not_probed_first(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    _, headers = user_factory()
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)

    response = client.get("/api/diagnosis/DIJK", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "bank_missing" not in _findings_by_kc(body)["TREE"]["reasons"]
    assert not any(
        probe["id"].startswith("TREE-") for probe in body["recommended_probes"]
    )


# --- E. Learner isolation --------------------------------------------------


def test_diagnosis_is_isolated_between_two_learners(
    client, user_factory, questions
):
    by_id = {q.id: q for q in questions}
    user_a, headers_a = user_factory(email="isolation-a@example.com")
    user_b, headers_b = user_factory(email="isolation-b@example.com")

    _submit(client, headers_a, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers_a, by_id["HEAP-DIAG-01"], correct=False)
    _submit(client, headers_a, by_id["HEAP-DIAG-02"], correct=False)

    response_a = client.get("/api/diagnosis/DIJK", headers=headers_a)
    assert response_a.status_code == 200, response_a.text
    body_a = response_a.json()
    assert body_a["outcome"] == "insufficient_evidence"
    assert body_a["primary_root_kc"] is None
    assert _findings_by_kc(body_a)["HEAP"]["is_soft_path"] is True

    response_b = client.get("/api/diagnosis/DIJK", headers=headers_b)
    assert response_b.status_code == 200, response_b.text
    body_b = response_b.json()
    assert body_b["outcome"] == "insufficient_evidence"
    assert body_b["target_evidence"] is None
    assert body_b["findings"] == []
    assert body_b["recommended_probes"] == []

    # Supplying another learner's identity cannot override the JWT identity.
    spoofed = client.get(
        f"/api/diagnosis/DIJK?user_id={user_b['id']}",
        headers={**headers_a, "X-Student-ID": str(user_b["id"])},
    )
    assert spoofed.status_code == 200, spoofed.text
    assert spoofed.json() == body_a

    reverse_spoof = client.get(
        f"/api/diagnosis/DIJK?user_id={user_a['id']}",
        headers=headers_b,
    )
    assert reverse_spoof.status_code == 200, reverse_spoof.text
    assert reverse_spoof.json() == body_b


# --- F. Read-only guarantees ----------------------------------------------


def test_diagnosis_get_is_read_only_and_repeatable(
    client, user_factory, db_session, questions
):
    by_id = {q.id: q for q in questions}
    user, headers = user_factory()
    _set_track(client, headers, "interview_ready")
    _submit(client, headers, by_id["DIJK-DIAG-01"], correct=False)
    _submit(client, headers, by_id["HEAP-DIAG-01"], correct=False)

    before = _database_snapshot(db_session, user["id"])
    assert before["responses"]
    assert before["bkt_states"]
    assert before["bkt_traces"]
    assert before["preferences"] is not None

    first = client.get("/api/diagnosis/DIJK", headers=headers)
    assert first.status_code == 200, first.text
    after_first = _database_snapshot(db_session, user["id"])

    second = client.get("/api/diagnosis/DIJK", headers=headers)
    assert second.status_code == 200, second.text
    after_second = _database_snapshot(db_session, user["id"])

    assert after_first == before
    assert after_second == before
    assert first.json() == second.json()


# --- Learning track compatibility -----------------------------------------


def test_fundamentals_track_blocks_dp_and_dijk_targets(client, user_factory):
    _, headers = user_factory()
    _set_track(client, headers, "fundamentals")

    for target in ("DP", "DIJK"):
        response = client.get(f"/api/diagnosis/{target}", headers=headers)
        assert response.status_code == 403, response.text
        assert "outside the fundamentals curriculum" in response.json()["detail"]

    for target in ("ARR", "MEMO", "GRAPH", "HEAP"):
        response = client.get(f"/api/diagnosis/{target}", headers=headers)
        assert response.status_code == 200, response.text
        assert response.json()["outcome"] == "insufficient_evidence"


def test_interview_ready_and_unset_preferences_allow_dp_and_dijk(
    client, user_factory
):
    _, unset_headers = user_factory()
    for target in ("DP", "DIJK"):
        response = client.get(f"/api/diagnosis/{target}", headers=unset_headers)
        assert response.status_code == 200, response.text

    _, interview_headers = user_factory()
    _set_track(client, interview_headers, "interview_ready")
    for target in ("DP", "DIJK"):
        response = client.get(f"/api/diagnosis/{target}", headers=interview_headers)
        assert response.status_code == 200, response.text


def test_unknown_target_is_404_even_for_fundamentals_learner(
    client, user_factory
):
    _, headers = user_factory()
    _set_track(client, headers, "fundamentals")
    response = client.get("/api/diagnosis/NOPE", headers=headers)
    assert response.status_code == 404


def test_openapi_documents_the_diagnosis_endpoint(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200, response.text
    operation = response.json()["paths"]["/api/diagnosis/{target_kc}"]["get"]
    assert "200" in operation["responses"]
    assert "401" in operation["responses"]
    assert "403" in operation["responses"]
    assert "404" in operation["responses"]
    assert operation.get("description")
