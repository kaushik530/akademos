from __future__ import annotations

import copy
import json

import pytest

from app.content.graph import load_graph
from app.content.lessons import (
    LessonValidationError,
    load_lessons,
    validate_lessons_data,
)


def lesson_record(**overrides):
    record = {
        "schema_version": "1.0",
        "id": "lesson-arrays-intro",
        "kc_id": "ARR",
        "title": "Understanding arrays",
        "summary": "Learn how indexed sequences store and expose values.",
        "learning_objectives": ["Explain indexed access", "Trace a simple array update"],
        "estimated_minutes": 18,
        "sections": [
            {
                "type": "explanation",
                "id": "array-model",
                "heading": "The array model",
                "paragraphs": ["An array stores values in an ordered sequence."],
                "key_points": ["Positions are indexed."],
            },
            {
                "type": "worked_example",
                "id": "read-index",
                "heading": "Read an element",
                "scenario": "Read the value at index two.",
                "steps": [
                    {"title": "Inspect the index", "explanation": "Use the requested position."},
                    {"title": "Read the value", "explanation": "Return the value at that position."},
                ],
                "takeaway": "Indexing selects a position, not a value search.",
            },
            {
                "type": "misconception",
                "id": "index-vs-value",
                "heading": "Index is not value",
                "misconception": "An index is the stored value.",
                "correction": "An index identifies a position in the sequence.",
                "why_it_matters": "Confusing the two causes incorrect access reasoning.",
            },
            {
                "type": "callout",
                "id": "bounds-note",
                "heading": "Bounds matter",
                "tone": "warning",
                "body": "Only valid indices can be accessed.",
            },
            {
                "type": "guided_activity",
                "id": "guided-indexing",
                "heading": "Try array indexing",
                "purpose": "guided",
                "question_ids": ["ARR-GUID-01"],
                "instruction": "Work through the guided question and explain your choice.",
            },
            {
                "type": "visualization_brief",
                "id": "array-trace",
                "heading": "Follow an array read",
                "visualization": "array_trace",
                "purpose": "Show how an index selects one position.",
                "steps": [
                    {"title": "Start", "explanation": "Show the indexed values.", "focus": ["0", "1", "2"]},
                    {"title": "Select", "explanation": "Highlight the requested index.", "focus": ["2"]},
                ],
            },
        ],
        "references": [
            {
                "title": "Python sequence documentation",
                "publisher": "Python Software Foundation",
                "url": "https://docs.python.org/3/library/stdtypes.html#sequence-types-list-tuple-range",
                "relevance": "A primary reference for sequence indexing behavior.",
            }
        ],
        "author": "Akademos content team",
        "review_status": "draft",
        "reviewed_by": None,
        "publication_status": "draft",
    }
    record.update(overrides)
    return record


def test_valid_lesson_schema_supports_all_section_types():
    lessons = validate_lessons_data([lesson_record()], load_graph().kc_ids)

    assert len(lessons) == 1
    assert lessons[0].kc_id == "ARR"
    assert [section.type for section in lessons[0].sections] == [
        "explanation",
        "worked_example",
        "misconception",
        "callout",
        "guided_activity",
        "visualization_brief",
    ]
    assert str(lessons[0].references[0].url).startswith("https://")


def test_empty_lesson_directory_is_valid_before_authoring(tmp_path):
    assert load_lessons(paths=tmp_path) == []


def test_loader_reads_one_json_object_per_file(tmp_path):
    (tmp_path / "arrays.json").write_text(json.dumps(lesson_record()), encoding="utf-8")

    lessons = load_lessons(paths=tmp_path, graph=load_graph())

    assert [lesson.id for lesson in lessons] == ["lesson-arrays-intro"]


def test_loader_rejects_malformed_json_and_non_object_files(tmp_path):
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{not json", encoding="utf-8")
    with pytest.raises(LessonValidationError, match="Malformed JSON"):
        load_lessons(paths=malformed)

    not_object = tmp_path / "list.json"
    not_object.write_text("[]", encoding="utf-8")
    with pytest.raises(LessonValidationError, match="one JSON object"):
        load_lessons(paths=not_object)


def test_rejects_unknown_kc_and_duplicate_lesson_or_kc_ids():
    valid_kcs = load_graph().kc_ids
    unknown = lesson_record(kc_id="NOT_A_KC")
    with pytest.raises(LessonValidationError, match="unknown KC"):
        validate_lessons_data([unknown], valid_kcs)

    duplicate_id = lesson_record()
    second = copy.deepcopy(lesson_record(kc_id="REC"))
    with pytest.raises(LessonValidationError, match="Duplicate lesson ID"):
        validate_lessons_data([duplicate_id, second], valid_kcs)

    duplicate_kc = copy.deepcopy(lesson_record(id="another-id"))
    with pytest.raises(LessonValidationError, match="More than one lesson"):
        validate_lessons_data([lesson_record(), duplicate_kc], valid_kcs)


def test_rejects_duplicate_section_ids_and_invalid_section_shapes():
    duplicate_sections = lesson_record()
    duplicate_sections["sections"][1]["id"] = duplicate_sections["sections"][0]["id"]
    with pytest.raises(LessonValidationError, match="section IDs must be unique"):
        validate_lessons_data([duplicate_sections], load_graph().kc_ids)

    invalid_variant = lesson_record()
    invalid_variant["sections"][0]["type"] = "raw_html"
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([invalid_variant], load_graph().kc_ids)


def test_published_lesson_requires_real_peer_review_metadata():
    no_review = lesson_record(publication_status="published")
    with pytest.raises(LessonValidationError, match="must have peer_reviewed status"):
        validate_lessons_data([no_review], load_graph().kc_ids)

    no_reviewer = lesson_record(
        publication_status="published", review_status="peer_reviewed", reviewed_by=None
    )
    with pytest.raises(LessonValidationError, match="identify the reviewer"):
        validate_lessons_data([no_reviewer], load_graph().kc_ids)

    peer_reviewed = lesson_record(
        publication_status="published",
        review_status="peer_reviewed",
        reviewed_by="Independent reviewer",
    )
    assert validate_lessons_data([peer_reviewed], load_graph().kc_ids)[0].publication_status == "published"


def test_rejects_invalid_source_urls_and_private_answer_fields():
    invalid_url = lesson_record()
    invalid_url["references"][0]["url"] = "javascript:alert(1)"
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([invalid_url], load_graph().kc_ids)

    private_field = lesson_record(answer={"expected": "A"})
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([private_field], load_graph().kc_ids)


def test_rejects_empty_required_text_and_out_of_range_duration():
    empty_text = lesson_record(summary="   ")
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([empty_text], load_graph().kc_ids)

    excessive_duration = lesson_record(estimated_minutes=500)
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([excessive_duration], load_graph().kc_ids)


def test_rejects_raw_html_in_lesson_content():
    raw_html = lesson_record()
    raw_html["sections"][0]["paragraphs"] = ["<script>alert('x')</script>"]
    with pytest.raises(LessonValidationError, match="Raw HTML is not permitted"):
        validate_lessons_data([raw_html], load_graph().kc_ids)


def test_loader_rejects_broken_guided_activity_question_references(tmp_path):
    raw = lesson_record()
    raw["sections"].append(
        {
            "type": "guided_activity",
            "id": "broken-guided-ref",
            "heading": "Practice",
            "purpose": "guided",
            "question_ids": ["QUESTION-DOES-NOT-EXIST"],
            "instruction": "Try the linked question.",
        }
    )
    (tmp_path / "arrays.json").write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(LessonValidationError, match="references unknown question"):
        load_lessons(paths=tmp_path, graph=load_graph())


def test_loader_rejects_wrong_kc_or_question_kind_in_activity_reference(tmp_path):
    wrong_kc = lesson_record()
    wrong_kc["sections"].append(
        {
            "type": "guided_activity",
            "id": "wrong-kc-ref",
            "heading": "Practice",
            "purpose": "guided",
            "question_ids": ["REC-GUID-01"],
            "instruction": "Try the linked question.",
        }
    )
    wrong_kc_path = tmp_path / "wrong-kc.json"
    wrong_kc_path.write_text(json.dumps(wrong_kc), encoding="utf-8")
    with pytest.raises(LessonValidationError, match="different primary KC"):
        load_lessons(paths=tmp_path, graph=load_graph())
    wrong_kc_path.unlink()

    wrong_kind = lesson_record(id="lesson-arrays-kind-check")
    wrong_kind["sections"].append(
        {
            "type": "guided_activity",
            "id": "wrong-kind-ref",
            "heading": "Reassess",
            "purpose": "guided",
            "question_ids": ["ARR-REAS-01"],
            "instruction": "Try the linked question.",
        }
    )
    (tmp_path / "wrong-kind.json").write_text(json.dumps(wrong_kind), encoding="utf-8")
    with pytest.raises(LessonValidationError, match="expected 'guided'"):
        load_lessons(paths=tmp_path, graph=load_graph())


def test_lesson_and_section_ids_must_be_stable_url_safe_slugs():
    invalid_lesson_id = lesson_record(id="lesson arrays intro")
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([invalid_lesson_id], load_graph().kc_ids)

    invalid_section_id = lesson_record()
    invalid_section_id["sections"][0]["id"] = "array model"
    with pytest.raises(LessonValidationError, match="Invalid lesson schema"):
        validate_lessons_data([invalid_section_id], load_graph().kc_ids)


def test_authored_lesson_set_covers_every_canonical_kc_and_required_sections():
    from app.content.lessons import (
        CalloutSection,
        ExplanationSection,
        MisconceptionSection,
        VisualizationBriefSection,
        WorkedExampleSection,
    )

    lessons = load_lessons()
    assert {lesson.kc_id for lesson in lessons} == load_graph().kc_ids
    assert len(lessons) == 10
    for lesson in lessons:
        section_types = {type(section) for section in lesson.sections}
        assert ExplanationSection in section_types, lesson.kc_id
        assert WorkedExampleSection in section_types, lesson.kc_id
        assert MisconceptionSection in section_types, lesson.kc_id
        assert CalloutSection in section_types, lesson.kc_id
        assert VisualizationBriefSection in section_types, lesson.kc_id
        assert len(lesson.learning_objectives) >= 2, lesson.kc_id
        assert len(lesson.references) >= 2, lesson.kc_id
        assert lesson.publication_status == "draft", lesson.kc_id
        assert lesson.review_status == "peer_review_pending", lesson.kc_id
        assert lesson.reviewed_by is None, lesson.kc_id


def test_advanced_lesson_content_covers_dijkstra_and_dp_invariants():
    from app.content.lessons import ExplanationSection

    lessons = {lesson.kc_id: lesson for lesson in load_lessons()}
    dijkstra_text = " ".join(
        [*lessons["DIJK"].learning_objectives]
        + [p for section in lessons["DIJK"].sections if isinstance(section, ExplanationSection) for p in section.paragraphs]
    ).lower()
    dp_text = " ".join(
        [*lessons["DP"].learning_objectives]
        + [p for section in lessons["DP"].sections if isinstance(section, ExplanationSection) for p in section.paragraphs]
    ).lower()
    assert "non-negative" in dijkstra_text
    assert "stale" in dijkstra_text
    assert "predecessor" in dijkstra_text
    assert "base case" in dp_text
    assert "recurrence" in dp_text
    assert "dp[a]" in dp_text


def test_all_ten_lesson_drafts_link_guided_and_fresh_reassessment_questions():
    from app.content.lessons import GuidedActivitySection
    from app.content.questions import load_questions

    lessons = load_lessons()
    questions = {question.id: question for question in load_questions()}
    assert len(lessons) == 10
    for lesson in lessons:
        activities = [section for section in lesson.sections if isinstance(section, GuidedActivitySection)]
        assert {activity.purpose for activity in activities} == {"guided", "reassess"}
        guided = next(activity for activity in activities if activity.purpose == "guided")
        reassess = next(activity for activity in activities if activity.purpose == "reassess")
        assert not set(guided.question_ids) & set(reassess.question_ids)
        for activity in activities:
            for question_id in activity.question_ids:
                question = questions[question_id]
                assert question.kc == lesson.kc_id
                assert question.kind == activity.purpose
                if question.format == "mcq":
                    assert all(option.feedback for option in question.options if option.id != question.answer.expected), question_id


def test_activity_id_lesson_is_reserved_for_lesson_completion():
    raw = lesson_record()
    activity = next(section for section in raw["sections"] if section["type"] == "guided_activity")
    activity["id"] = "lesson"
    with pytest.raises(LessonValidationError, match="reserved for lesson completion"):
        validate_lessons_data([raw], load_graph().kc_ids)


def test_loader_rejects_same_question_linked_to_two_activities(tmp_path):
    raw = lesson_record()
    reassess = {
        "type": "guided_activity", "id": "fresh-reassessment", "heading": "Fresh check",
        "purpose": "reassess", "question_ids": ["ARR-GUID-01"],
        "instruction": "Try this again later.",
    }
    raw["sections"].append(reassess)
    path = tmp_path / "duplicate-activity-question.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(LessonValidationError, match="multiple activities"):
        load_lessons(paths=path)
