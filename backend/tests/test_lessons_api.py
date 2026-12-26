from __future__ import annotations

from app.content.lessons import LessonRecord


def lesson_record(**overrides):
    record = {
        "schema_version": "1.0",
        "id": "lesson-arrays-intro",
        "kc_id": "ARR",
        "title": "Understanding arrays",
        "summary": "Learn how indexed sequences store and expose values.",
        "learning_objectives": ["Explain indexed access"],
        "estimated_minutes": 18,
        "sections": [
            {
                "type": "explanation",
                "id": "array-model",
                "heading": "The array model",
                "paragraphs": ["An array stores values in an ordered sequence."],
            }
        ],
        "references": [],
        "author": "Akademos content team",
        "review_status": "peer_reviewed",
        "reviewed_by": "Independent reviewer",
        "publication_status": "published",
    }
    record.update(overrides)
    return LessonRecord.model_validate(record)


def test_lesson_endpoint_requires_authentication(client):
    missing = client.get("/api/lessons/ARR")
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"

    invalid = client.get(
        "/api/lessons/ARR", headers={"Authorization": "Bearer invalid-token"}
    )
    assert invalid.status_code == 401


def test_known_kc_without_published_lesson_returns_explicit_unpublished_state(
    client, user_factory
):
    _, headers = user_factory()

    response = client.get("/api/lessons/ARR", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json() == {
        "kc_id": "ARR",
        "status": "unpublished",
        "lesson": None,
        "message": "Lesson content for this concept has not been published yet.",
    }


def test_draft_content_is_not_exposed_to_learners(client, user_factory, monkeypatch):
    _, headers = user_factory()
    draft = lesson_record(
        publication_status="draft", review_status="author_reviewed", reviewed_by=None
    )
    monkeypatch.setattr("app.api.lessons.load_lessons", lambda graph=None: [draft])

    response = client.get("/api/lessons/ARR", headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "unpublished"
    assert response.json()["lesson"] is None


def test_published_lesson_returns_safe_structured_content(client, user_factory, monkeypatch):
    _, headers = user_factory()
    published = lesson_record()
    monkeypatch.setattr("app.api.lessons.load_lessons", lambda graph=None: [published])

    response = client.get("/api/lessons/ARR", headers=headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "published"
    assert body["kc_id"] == "ARR"
    assert body["lesson"]["title"] == "Understanding arrays"
    assert body["lesson"]["review_status"] == "peer_reviewed"
    assert body["lesson"]["reviewed_by"] == "Independent reviewer"
    assert "publication_status" not in body["lesson"]
    assert "answer" not in body["lesson"]
    assert "file_path" not in body["lesson"]


def test_unknown_kc_returns_404(client, user_factory):
    _, headers = user_factory()

    response = client.get("/api/lessons/UNKNOWN", headers=headers)

    assert response.status_code == 404
    assert "Unknown knowledge component" in response.json()["detail"]


def test_openapi_documents_lesson_endpoint(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    operation = response.json()["paths"]["/api/lessons/{kc_id}"]["get"]
    assert {"200", "401", "403", "404"}.issubset(operation["responses"])


def test_every_canonical_kc_has_an_explicit_availability_response(client, user_factory):
    from app.content.graph import load_graph

    _, headers = user_factory()
    for kc_id in sorted(load_graph().kc_ids):
        response = client.get(f"/api/lessons/{kc_id}", headers=headers)
        assert response.status_code == 200, (kc_id, response.text)
        body = response.json()
        assert body["kc_id"] == kc_id
        assert body["status"] == "unpublished"
        assert body["lesson"] is None
        assert body["message"]


def test_fundamentals_track_blocks_target_lessons_but_keeps_foundations(client, user_factory):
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

    for kc_id in ("DP", "DIJK"):
        response = client.get(f"/api/lessons/{kc_id}", headers=headers)
        assert response.status_code == 403, response.text

    foundational = client.get("/api/lessons/ARR", headers=headers)
    assert foundational.status_code == 200, foundational.text
    assert foundational.json()["status"] == "unpublished"


def test_interview_ready_track_can_access_all_canonical_lesson_routes(client, user_factory):
    from app.content.graph import load_graph

    _, headers = user_factory()
    saved = client.put(
        "/api/onboarding",
        headers=headers,
        json={
            "desired_depth": "interview_ready",
            "daily_study_minutes": 90,
            "available_days": ["monday", "wednesday"],
        },
    )
    assert saved.status_code == 200, saved.text

    for kc_id in load_graph().kc_ids:
        response = client.get(f"/api/lessons/{kc_id}", headers=headers)
        assert response.status_code == 200, (kc_id, response.text)


def test_generate_lesson_endpoint_returns_ai_generated_and_get_serves_cache(
    client, user_factory, monkeypatch, tmp_path
):
    from app.services import generated_lesson_service as generation

    _, headers = user_factory()
    monkeypatch.setattr(generation, "GENERATED_DIR", tmp_path)
    monkeypatch.setattr(generation, "_request_provider", lambda context: {
        "title": "Arrays through concrete operations",
        "summary": "Understand indexed access, traversal and updates in array-backed sequences.",
        "learning_objectives": ["Explain indexed access", "Trace traversal", "Compare operation costs"],
        "estimated_minutes": 18,
        "sections": [
            {"type": "explanation", "id": "array-model", "heading": "The array model", "paragraphs": ["Arrays store values in order.", "An index identifies a position."], "key_points": ["Indexing is position-based."]},
            {"type": "worked_example", "id": "array-trace", "heading": "Trace an update", "scenario": "Update index 1 in [4, 8, 12].", "steps": [{"title": "Locate", "explanation": "Index 1 is the second position.", "code": None}, {"title": "Update", "explanation": "Replace 8 with 9.", "code": "values[1] = 9"}], "takeaway": "Only one position changes."},
            {"type": "misconception", "id": "index-value", "heading": "Index versus value", "misconception": "Index 8 means value 8.", "correction": "An index identifies a position.", "why_it_matters": "Confusing them changes algorithm behavior."},
            {"type": "callout", "id": "bounds", "heading": "Check bounds", "tone": "warning", "body": "Valid indices are 0 through n-1."},
        ],
    })

    generated = client.post("/api/lessons/ARR/generate", headers=headers, json={})

    assert generated.status_code == 200, generated.text
    body = generated.json()
    assert body["status"] == "generated"
    assert body["lesson"]["content_origin"] == "ai_generated"
    assert body["lesson"]["review_status"] == "ai_generated"
    assert body["lesson"]["reviewed_by"] is None
    assert "publication_status" not in body["lesson"]
    assert "answer" not in body["lesson"]

    fetched = client.get("/api/lessons/ARR", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "generated"
    assert fetched.json()["lesson"]["id"] == body["lesson"]["id"]

    activity = next(section for section in body["lesson"]["sections"] if section["type"] == "guided_activity")
    question_id = activity["question_ids"][0]
    question = client.get(
        f"/api/lessons/ARR/activities/{activity['id']}/questions/{question_id}",
        headers=headers,
    )
    assert question.status_code == 200, question.text
    assert question.json()["id"] == question_id
    assert "answer" not in question.json()
    progress = client.get("/api/lessons/ARR/progress", headers=headers)
    assert progress.status_code == 200, progress.text
    assert progress.json()["kc_id"] == "ARR"


def test_generate_lesson_requires_authentication(client):
    response = client.post("/api/lessons/ARR/generate", json={})
    assert response.status_code == 401


def test_generate_lesson_returns_503_when_provider_is_not_configured(
    client, user_factory, monkeypatch
):
    from app.services.generated_lesson_service import LessonGenerationUnavailable

    _, headers = user_factory()
    def unavailable(kc_id, user_id, learner_context, *, force_regenerate=False):
        raise LessonGenerationUnavailable("Set LLM_PROVIDER=gemini and configure GEMINI_API_KEY.")
    monkeypatch.setattr("app.api.lessons.generate_lesson", unavailable)

    response = client.post("/api/lessons/ARR/generate", headers=headers, json={})

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_generated_lessons_are_learner_scoped_and_use_adaptive_context(client, user_factory, monkeypatch, tmp_path):
    from app.services import generated_lesson_service as generation

    user_a, headers_a = user_factory()
    user_b, headers_b = user_factory()
    monkeypatch.setattr(generation, "GENERATED_DIR", tmp_path)
    seen_contexts = []
    def provider(context):
        seen_contexts.append(context)
        return {
            "title": "Adaptive arrays lesson",
            "summary": "A learner-specific explanation of arrays and indexed access.",
            "learning_objectives": ["Explain indexed access", "Trace traversal", "Compare operation costs"],
            "estimated_minutes": 18,
            "sections": [
                {"type": "explanation", "id": "array-model", "heading": "The array model", "paragraphs": ["Arrays store values in order.", "An index identifies a position."], "key_points": ["Indexing is position-based."]},
                {"type": "worked_example", "id": "array-trace", "heading": "Trace an update", "scenario": "Update index 1 in [4, 8, 12].", "steps": [{"title": "Locate", "explanation": "Index 1 is the second position.", "code": None}, {"title": "Update", "explanation": "Replace 8 with 9.", "code": "values[1] = 9"}], "takeaway": "Only one position changes."},
                {"type": "misconception", "id": "index-value", "heading": "Index versus value", "misconception": "Index 8 means value 8.", "correction": "An index identifies a position.", "why_it_matters": "Confusing them changes algorithm behavior."},
                {"type": "callout", "id": "bounds", "heading": "Check bounds", "tone": "warning", "body": "Valid indices are 0 through n-1."},
            ],
        }
    monkeypatch.setattr(generation, "_request_provider", provider)

    saved = client.put("/api/onboarding", headers=headers_a, json={
        "desired_depth": "interview_ready", "daily_study_minutes": 25, "available_days": ["monday", "wednesday"]
    })
    assert saved.status_code == 200
    generated_a = client.post("/api/lessons/ARR/generate", headers=headers_a, json={})
    assert generated_a.status_code == 200, generated_a.text

    # GET is read-only and a different learner must not see learner A's cache.
    assert client.get("/api/lessons/ARR", headers=headers_b).json()["status"] == "unpublished"
    generated_b = client.post("/api/lessons/ARR/generate", headers=headers_b, json={})
    assert generated_b.status_code == 200, generated_b.text
    assert generated_a.json()["lesson"]["id"] != generated_b.json()["lesson"]["id"]
    assert len(seen_contexts) == 2
    context_a = seen_contexts[0]["learner_context"]
    assert context_a["learner_preferences"]["daily_study_minutes"] == 25
    assert "p_known" not in str(context_a)
    assert str(user_a["id"]) not in str(context_a)
    assert "answer_key" not in str(context_a).lower()
    assert "answer_text" not in str(context_a).lower()
    assert user_a["id"] != user_b["id"]


def test_adaptive_context_uses_display_labels_and_counts_not_raw_probabilities(client, user_factory, db_session):
    from app.api.lessons import _adaptive_context_for_learner
    from app.models.bkt import BKTState
    from app.models.user import User

    user_data, _ = user_factory()
    user = db_session.query(User).filter(User.id == user_data["id"]).one()
    db_session.add(BKTState(
        user_id=user.id, kc_id="ARR", p_known=0.15, total_answers=3,
        correct_answers=0, wrong_answers=3, parameter_version="test-v1",
    ))
    db_session.commit()

    context = _adaptive_context_for_learner("ARR", user, db_session)
    target = next(item for item in context["learning_evidence"] if item["kc_id"] == "ARR")
    assert target["evidence_label"] == "Needs practice"
    assert target["answer_count"] == 3
    assert "p_known" not in str(context)
    assert "0.15" not in str(context)


def test_adaptive_context_aggregates_only_wrong_mcq_misconception_tags(client, user_factory, db_session):
    import uuid
    from app.api.lessons import _adaptive_context_for_learner
    from app.models.response import Response
    from app.models.user import User

    user_data, _ = user_factory()
    user = db_session.query(User).filter(User.id == user_data["id"]).one()
    db_session.add(Response(
        user_id=user.id, question_id="ARR-DIAG-02", primary_kc="ARR",
        tagged_kcs=["BIGO"], answer="b", correct=False, request_id=uuid.uuid4(),
    ))
    db_session.commit()

    context = _adaptive_context_for_learner("ARR", user, db_session)
    assert context["tentative_misconception_signals"] == [{
        "kc_id": "ARR",
        "signal": "confuses_index_access_with_linear_search",
        "observed_count": 1,
    }]
    serialized = str(context)
    assert "ARR-DIAG-02" not in serialized
    assert "O(n)" not in serialized
    assert "answer_key" not in serialized
