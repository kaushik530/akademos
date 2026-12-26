from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.content.lessons import LessonRecord
from app.services import generated_lesson_service as service


def learner_context(minutes=30, label="No evidence yet"):
    return {"learner_preferences": {"curriculum_scope": "interview_ready", "daily_study_minutes": minutes, "available_days": ["monday"]}, "learning_evidence": [{"kc_id": "ARR", "evidence_label": label, "answer_count": 0, "correct_count": 0, "incorrect_count": 0}], "tentative_misconception_signals": [], "adaptation_rules": []}


def generated_payload():
    return {
        "title": "Arrays through concrete operations",
        "summary": "Understand indexed access, traversal and updates in array-backed sequences.",
        "learning_objectives": ["Explain indexed access", "Trace a bounded traversal", "Compare common operation costs"],
        "estimated_minutes": 18,
        "sections": [
            {"type": "explanation", "id": "array-model", "heading": "The array model", "paragraphs": ["Arrays store values in order.", "An index identifies a position, not a value."], "key_points": ["Zero-based indexing is common."]},
            {"type": "worked_example", "id": "array-trace", "heading": "Trace an update", "scenario": "Given [4, 8, 12], update index 1 to 9.", "steps": [{"title": "Locate", "explanation": "Index 1 is the second position.", "code": None}, {"title": "Update", "explanation": "Replace 8 with 9.", "code": "values[1] = 9"}], "takeaway": "Only the selected position changes."},
            {"type": "misconception", "id": "index-value", "heading": "Index versus value", "misconception": "Index 8 means value 8.", "correction": "An index identifies a position.", "why_it_matters": "Confusing them changes algorithm behavior."},
            {"type": "callout", "id": "bounds", "heading": "Check bounds", "tone": "warning", "body": "For a zero-based array of length n, valid indices are 0 through n-1."},
            {"type": "visualization_brief", "id": "array-visual", "heading": "Visualize positions", "visualization": "array_trace", "purpose": "Show the difference between a position and its value.", "steps": [{"title": "Draw", "explanation": "Show three cells labelled 0, 1, 2.", "focus": ["0", "1", "2"]}, {"title": "Select", "explanation": "Highlight index 1 and its stored value.", "focus": ["1", "8"]}]},
        ],
    }


def test_generate_lesson_validates_and_persists_ai_origin(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "GENERATED_DIR", tmp_path)
    monkeypatch.setattr(service, "_request_provider", lambda context: generated_payload())

    lesson = service.generate_lesson("ARR", 101, learner_context())

    assert lesson.content_origin == "ai_generated"
    assert lesson.review_status == "ai_generated"
    assert lesson.reviewed_by is None
    assert lesson.publication_status == "draft"
    assert any(section.type == "guided_activity" for section in lesson.sections)
    assert service.load_generated_lesson("ARR", 101).id == lesson.id
    assert json.loads((service._cache_path("ARR", 101)).read_text())["lesson"]["content_origin"] == "ai_generated"


def test_generation_returns_cached_lesson_without_calling_provider(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "GENERATED_DIR", tmp_path)
    monkeypatch.setattr(service, "_request_provider", lambda context: generated_payload())
    first = service.generate_lesson("ARR", 101, learner_context())
    monkeypatch.setattr(service, "_request_provider", lambda context: pytest.fail("provider should not be called"))

    second = service.generate_lesson("ARR", 101, learner_context())

    assert second.id == first.id


def test_ai_generated_content_cannot_be_marked_published():
    payload = generated_payload()
    payload.update({
        "schema_version": "1.0", "id": "ai-lesson-arr", "kc_id": "ARR",
        "references": [], "author": "Akademos AI content service",
        "review_status": "ai_generated", "reviewed_by": None,
        "publication_status": "published", "content_origin": "ai_generated",
    })
    with pytest.raises(ValidationError, match="cannot be published"):
        LessonRecord.model_validate(payload)


def test_gemini_request_uses_google_ai_studio_key_and_structured_schema(monkeypatch):
    from unittest.mock import patch

    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(generated_payload())}]}}]}).encode()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = {key.lower(): value for key, value in request.header_items()}
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    with patch.object(service, "urlopen", side_effect=fake_urlopen):
        result = service._request_gemini({"kc": {"id": "ARR"}})

    assert result["title"] == generated_payload()["title"]
    assert captured["url"].endswith("/models/gemini-test-model:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "test-gemini-secret"
    assert "responseJsonSchema" in captured["body"]["generationConfig"]
    schema = captured["body"]["generationConfig"]["responseJsonSchema"]
    assert schema["properties"]["sections"]["items"]["anyOf"][0]["properties"]["type"]["enum"] == ["explanation"]
    assert captured["timeout"] == 75


def test_gemini_missing_key_returns_actionable_configuration_error(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    with pytest.raises(service.LessonGenerationUnavailable, match="GEMINI_API_KEY"):
        service._request_gemini({"kc": {"id": "ARR"}})


def test_provider_dispatch_selects_gemini(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setattr(service, "_request_gemini", lambda context: {"provider": "gemini"})
    assert service._request_provider({"kc": {"id": "ARR"}}) == {"provider": "gemini"}



def test_freeai_request_uses_chat_completions_and_json_mode(monkeypatch):
    from unittest.mock import patch

    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(generated_payload())}}]}).encode()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = {key.lower(): value for key, value in request.header_items()}
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setenv("LLM_PROVIDER", "freeai")
    monkeypatch.setenv("FREEAI_API_KEY", "test-freeai-secret")
    monkeypatch.setenv("FREEAI_MODEL", "auto/coding:free")
    with patch.object(service, "urlopen", side_effect=fake_urlopen):
        result = service._request_freeai({"kc": {"id": "ARR"}})

    assert result["title"] == generated_payload()["title"]
    assert captured["url"] == "https://www.freeai.com/api/v1/chat/completions"
    assert captured["headers"]["authorization"] == "Bearer test-freeai-secret"
    assert captured["body"]["model"] == "auto/coding:free"
    assert captured["body"]["response_format"]["type"] == "json_object"
    assert captured["body"]["reasoning"] == {"enabled": False}
    assert captured["timeout"] == 60
    assert captured["body"]["max_tokens"] == 2600
    assert captured["body"]["temperature"] == 0.15



def test_freeai_normalizes_single_key_wrapped_section_objects():
    wrapped = {
        "title": "Arrays",
        "sections": [
            {"explanation": {"heading": "Indexing", "paragraphs": ["A sequence."], "key_points": []}},
            {"worked_example": {"type": "worked_example", "heading": "Trace", "scenario": "Read index 0", "steps": [], "takeaway": "Indexing starts at zero."}},
            {"callout": {"heading": "Tip", "tone": "tip", "body": "Check bounds."}},
            {"visualization_brief": {"heading": "Trace", "visualization": "Show boxes with indexes", "purpose": "Visualize indexes", "steps": [{"title": "Label", "explanation": "Label each box", "focus": "the index labels"}]}},
        ],
    }
    normalized = service._normalize_freeai_lesson(wrapped, {"kc": {"id": "ARR"}})
    assert normalized["sections"][0]["type"] == "explanation"
    assert normalized["sections"][1]["type"] == "worked_example"
    assert normalized["sections"][2]["type"] == "callout"
    assert normalized["sections"][3]["visualization"] == "array_trace"
    assert service._normalize_freeai_lesson({"sections": [{"type": "visualization_brief", "visualization": "invalid", "steps": []}]}, {"kc": {"id": "DIJK"}})["sections"][0]["visualization"] == "graph_walkthrough"
    assert normalized["sections"][3]["steps"][0]["focus"] == ["the index labels"]
    assert wrapped["sections"][0].get("type") is None



def test_freeai_normalizes_worked_example_steps_detail_without_relaxing_schema():
    payload = {
        "title": "Heap operations",
        "sections": [{
            "type": "worked_example",
            "id": "heap-insert",
            "heading": "Insert an item",
            "scenario": "Insert 7 into a min heap.",
            "steps": [
                {
                    "title": "Append",
                    "explanation": "Place 7 at the next open position.",
                    "steps_detail": ["The new item is initially a leaf.", "Its parent is at index 2."],
                },
                {
                    "title": "Restore order",
                    "steps_detail": ["Compare the item with its parent.", "Swap while the heap property is violated."],
                },
            ],
            "takeaway": "Sift the inserted value upward until order is restored.",
        }],
    }

    normalized = service._normalize_freeai_lesson(payload, {"kc": {"id": "HEAP"}})
    lesson_payload = {
        **normalized,
        "summary": "Understand insertion and heap-order restoration.",
        "learning_objectives": ["Trace a heap insertion"],
        "estimated_minutes": 12,
        "schema_version": "1.0",
        "id": "ai-lesson-heap-test",
        "kc_id": "HEAP",
        "references": [],
        "author": "Akademos AI content service",
        "review_status": "ai_generated",
        "reviewed_by": None,
        "publication_status": "draft",
        "content_origin": "ai_generated",
    }

    lesson = LessonRecord.model_validate(lesson_payload)
    first, second = lesson.sections[0].steps
    assert "The new item is initially a leaf." in first.explanation
    assert "Its parent is at index 2." in first.explanation
    assert "Compare the item with its parent." in second.explanation
    assert "steps_detail" not in normalized["sections"][0]["steps"][0]
    assert "steps_detail" not in normalized["sections"][0]["steps"][1]


def test_freeai_normalization_preserves_string_steps_detail():
    payload = {
        "sections": [{
            "type": "worked_example",
            "steps": [{"title": "Compare", "steps_detail": "Compare the child with its parent."}],
        }],
    }
    normalized = service._normalize_freeai_lesson(payload, {"kc": {"id": "HEAP"}})
    assert normalized["sections"][0]["steps"][0]["explanation"] == "Compare the child with its parent."

def test_freeai_falls_back_to_chat_route_when_fast_model_is_unavailable(monkeypatch):
    from urllib.error import HTTPError
    from unittest.mock import patch

    calls = []

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(generated_payload())}}]}).encode()

    def fake_urlopen(request, timeout):
        model = json.loads(request.data)["model"]
        calls.append(model)
        if len(calls) == 1:
            raise HTTPError(request.full_url, 503, "unavailable", hdrs=None, fp=None)
        return FakeResponse()

    monkeypatch.setenv("LLM_PROVIDER", "freeai")
    monkeypatch.setenv("FREEAI_API_KEY", "test-freeai-secret")
    monkeypatch.setenv("FREEAI_MODEL", "cheaperinference/beam-contributor")
    with patch.object(service, "urlopen", side_effect=fake_urlopen):
        result = service._request_freeai({"kc": {"id": "ARR"}})

    assert result["title"] == generated_payload()["title"]
    assert calls == ["cheaperinference/beam-contributor", "auto/chat:free"]


def test_freeai_missing_key_returns_actionable_configuration_error(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "freeai")
    monkeypatch.delenv("FREEAI_API_KEY", raising=False)
    monkeypatch.setenv("FREEAI_MODEL", "auto/coding:free")
    with pytest.raises(service.LessonGenerationUnavailable, match="FREEAI_API_KEY"):
        service._request_freeai({"kc": {"id": "ARR"}})


def test_provider_dispatch_selects_freeai(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "freeai")
    monkeypatch.setattr(service, "_request_freeai", lambda context: {"provider": "freeai"})
    assert service._request_provider({"kc": {"id": "ARR"}}) == {"provider": "freeai"}

def test_generated_lessons_are_isolated_by_learner_and_context(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "GENERATED_DIR", tmp_path)
    calls = []
    def provider(context):
        calls.append(context)
        return generated_payload()
    monkeypatch.setattr(service, "_request_provider", provider)

    first = service.generate_lesson("ARR", 101, learner_context(minutes=20))
    assert service.load_generated_lesson("ARR", 202) is None
    other_learner = service.generate_lesson("ARR", 202, learner_context(minutes=20))
    changed_context = service.generate_lesson("ARR", 101, learner_context(minutes=45, label="Needs practice"))

    assert len(calls) == 3
    assert first.id != other_learner.id
    assert first.id != changed_context.id
    assert service.load_generated_lesson("ARR", 101).id == changed_context.id
    assert service.load_generated_lesson("ARR", 202).id == other_learner.id
    assert service._cache_path("ARR", 101) != service._cache_path("ARR", 202)


def test_force_regenerate_calls_provider_even_when_context_is_unchanged(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "GENERATED_DIR", tmp_path)
    calls = []
    monkeypatch.setattr(service, "_request_provider", lambda context: (calls.append(context) or generated_payload()))
    first = service.generate_lesson("ARR", 101, learner_context())
    second = service.generate_lesson("ARR", 101, learner_context(), force_regenerate=True)
    assert len(calls) == 2
    assert first.id == second.id


def test_generation_supports_every_canonical_knowledge_component(monkeypatch, tmp_path):
    from app.content.graph import load_graph

    monkeypatch.setattr(service, "GENERATED_DIR", tmp_path)
    monkeypatch.setattr(service, "_request_provider", lambda context: generated_payload())
    graph = load_graph()

    generated = [
        service.generate_lesson(kc_id, 404, learner_context())
        for kc_id in sorted(graph.kc_ids)
    ]

    assert {lesson.kc_id for lesson in generated} == graph.kc_ids
    assert all(lesson.content_origin == "ai_generated" for lesson in generated)
    assert all(lesson.reviewed_by is None and lesson.publication_status == "draft" for lesson in generated)


def test_generation_prompt_uses_direct_learner_first_writing_rules():
    system_prompt, user_prompt = service._provider_prompt({"kc": {"id": "ARR"}})

    assert "Write for an intelligent learner" in system_prompt
    assert "Do not explain obvious interface conventions" in system_prompt
    assert "Remove stock openers, motivational filler" in system_prompt
    assert "Do not add prose whose only purpose is to announce" in system_prompt
    assert "CONTEXT:" in user_prompt
