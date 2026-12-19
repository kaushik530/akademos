"""Pure curriculum-aware adaptive engine (no FastAPI or database imports).

Mastery comes exclusively from the existing BKT evidence summaries passed in by
the service layer; this module never invents probabilities and never writes
mastery. Eligibility is gated by *hard* prerequisite edges only. Soft edges
are informational.

Next-concept priority:
1. attempted concepts whose Day-1 mastery label is ``needs_practice`` (weak),
2. other attempted concepts still in progress (``unclear`` or insufficient
   evidence after at least one answer),
3. not-yet-started concepts whose hard prerequisites are met, ranked by
   relevance (number of in-scope hard dependents they unlock) then curriculum
   order.

Within attempted tiers, lower BKT ``p_known`` comes first so weaker concepts
are prioritised, then curriculum order. Raw probabilities are used only for
ranking and are never returned in the payload.
"""

from __future__ import annotations

from typing import Any, Mapping

from app.algorithms.labels import (
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    classify_kc_label,
)
from app.curriculum.curriculum_validator import (
    CURRICULUM_KEY,
    CURRICULUM_VERSION,
    ConceptSpec,
    CurriculumCatalog,
    CurriculumValidationError,
    SCOPES,
)

STATUS_NOT_STARTED = "not_started"
STATUS_LEARNING = "learning"
STATUS_WEAK = "weak"
STATUS_MASTERED = "mastered"

REASON_WEAK_READY = "weak_mastery_ready"
REASON_IN_PROGRESS_READY = "in_progress_ready"
REASON_PREREQUISITE_UNLOCKED = "prerequisite_unlocked"

REASON_LABELS: dict[str, str] = {
    REASON_WEAK_READY: "Needs practice and its hard prerequisites are ready.",
    REASON_IN_PROGRESS_READY: "Already started and its hard prerequisites are ready.",
    REASON_PREREQUISITE_UNLOCKED: "Next hard-prerequisite-unlocked concept in your scope.",
}


def normalize_scope(scope: str) -> str:
    if scope not in SCOPES:
        raise CurriculumValidationError(f"Unknown curriculum scope: {scope!r}.")
    return scope


def _evidence_summary(evidence: Mapping[str, Any] | None) -> dict[str, Any]:
    """Normalize one BKT evidence record without inventing missing evidence."""
    if not evidence:
        return {
            "p_known": None,
            "total_answers": 0,
            "correct_answers": 0,
            "wrong_answers": 0,
        }
    total = int(evidence.get("total_answers", 0) or 0)
    correct = int(evidence.get("correct_answers", 0) or 0)
    wrong = int(evidence.get("wrong_answers", 0) or 0)
    if total <= 0:
        return {
            "p_known": None,
            "total_answers": 0,
            "correct_answers": 0,
            "wrong_answers": 0,
        }
    p_known = float(evidence["p_known"])
    return {
        "p_known": p_known,
        "total_answers": total,
        "correct_answers": correct,
        "wrong_answers": wrong,
    }


def mastery_label_for(summary: Mapping[str, Any]) -> str:
    if summary["p_known"] is None or summary["total_answers"] <= 0:
        return LABEL_NO_EVIDENCE
    return classify_kc_label(summary["p_known"], summary["total_answers"])


def mastery_status_for(summary: Mapping[str, Any]) -> str:
    if summary["total_answers"] <= 0:
        return STATUS_NOT_STARTED
    label = mastery_label_for(summary)
    if label == LABEL_LOOKS_SOLID:
        return STATUS_MASTERED
    if label == LABEL_NEEDS_PRACTICE:
        return STATUS_WEAK
    return STATUS_LEARNING


def _is_mastered(
    concept_key: str,
    normalized_evidence: Mapping[str, Mapping[str, Any]],
) -> bool:
    return mastery_status_for(normalized_evidence.get(concept_key, _EMPTY_EVIDENCE)) == STATUS_MASTERED


_EMPTY_EVIDENCE: dict[str, Any] = _evidence_summary(None)


def _serialize_prerequisites(
    catalog: CurriculumCatalog,
    concept_key: str,
    normalized_evidence: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for edge in catalog.prerequisites_of(concept_key):
        prereq_concept = catalog.concepts_by_key[edge.from_key]
        rows.append(
            {
                "prerequisite_key": edge.from_key,
                "name": prereq_concept.name,
                "module_key": prereq_concept.module_key,
                "edge_type": edge.edge_type,
                "rationale": edge.rationale,
                "mastered": _is_mastered(edge.from_key, normalized_evidence),
            }
        )
    return rows


def _in_scope_hard_dependents(
    catalog: CurriculumCatalog,
    scope: str,
    concept_key: str,
) -> int:
    in_scope = catalog.scope_concept_keys(scope)
    return sum(
        1
        for edge in catalog.dependents_of(concept_key)
        if edge.edge_type == "hard" and edge.to_key in in_scope
    )


def _concept_progress(
    catalog: CurriculumCatalog,
    concept: ConceptSpec,
    scope: str,
    normalized_evidence: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    summary = normalized_evidence.get(concept.key, _EMPTY_EVIDENCE)
    label = mastery_label_for(summary)
    status = mastery_status_for(summary)
    prerequisites = _serialize_prerequisites(catalog, concept.key, normalized_evidence)
    hard = [row for row in prerequisites if row["edge_type"] == "hard"]
    soft = [row for row in prerequisites if row["edge_type"] == "soft"]
    hard_met = all(row["mastered"] for row in hard)
    soft_met = all(row["mastered"] for row in soft)
    locked = (not hard_met) and status != STATUS_MASTERED
    eligible = hard_met and status != STATUS_MASTERED
    return {
        "key": concept.key,
        "name": concept.name,
        "description": concept.description,
        "objectives": list(concept.objectives),
        "domain": concept.domain,
        "difficulty": concept.difficulty,
        "estimated_minutes": concept.estimated_minutes,
        "fundamentals_depth": concept.fundamentals_depth,
        "interview_ready_depth": concept.interview_ready_depth,
        "scopes": list(concept.scopes),
        "target_depth": concept.target_depth(scope),
        "target_depth_label": concept.target_depth_label(scope),
        "module_key": concept.module_key,
        "topic_key": concept.topic_key,
        "subtopic_key": concept.subtopic_key,
        "order_index": concept.order_index,
        "mastery_label": label,
        "mastery_status": status,
        "evidence_count": summary["total_answers"],
        "correct_answers": summary["correct_answers"],
        "wrong_answers": summary["wrong_answers"],
        "prerequisites": prerequisites,
        "hard_prerequisites_met": hard_met,
        "soft_prerequisites_met": soft_met,
        "locked": locked,
        "eligible": eligible,
        "is_next": False,
    }


def _rank_candidates(
    catalog: CurriculumCatalog,
    scope: str,
    items: list[dict[str, Any]],
    normalized_evidence: Mapping[str, Mapping[str, Any]],
) -> list[tuple[tuple[Any, ...], dict[str, Any], str]]:
    ranked: list[tuple[tuple[Any, ...], dict[str, Any], str]] = []
    for item in items:
        if not item["eligible"]:
            continue
        status = item["mastery_status"]
        if status == STATUS_WEAK:
            p_known = normalized_evidence[item["key"]]["p_known"]
            sort_key = (0, p_known, item["order_index"])
            reason = REASON_WEAK_READY
        elif status == STATUS_LEARNING:
            p_known = normalized_evidence[item["key"]]["p_known"]
            sort_key = (1, p_known, item["order_index"])
            reason = REASON_IN_PROGRESS_READY
        else:
            unlocks = _in_scope_hard_dependents(catalog, scope, item["key"])
            sort_key = (2, -float(unlocks), item["order_index"])
            reason = REASON_PREREQUISITE_UNLOCKED
        ranked.append((sort_key, item, reason))
    ranked.sort(key=lambda entry: entry[0])
    return ranked


def _module_status(summary: Mapping[str, int]) -> str:
    if summary["total_concepts"] > 0 and summary["mastered_count"] == summary["total_concepts"]:
        return "completed"
    if summary["total_concepts"] > 0 and summary["locked_count"] == summary["total_concepts"]:
        return "locked"
    if summary["started_count"] > 0:
        return "in_progress"
    return "not_started"


def build_progress_payload(
    catalog: CurriculumCatalog,
    scope: str,
    evidence_by_key: Mapping[str, Mapping[str, Any]] | None = None,
    *,
    scope_source: str = "default",
) -> dict[str, Any]:
    """Combine the canonical curriculum with existing BKT evidence for a scope.

    The returned payload is JSON-ready and contains only qualitative mastery
    labels/statuses (no raw BKT probabilities).
    """
    resolved_scope = normalize_scope(scope)
    evidence_by_key = evidence_by_key or {}
    normalized_evidence: dict[str, dict[str, Any]] = {}
    for concept in catalog.concepts:
        normalized_evidence[concept.key] = _evidence_summary(evidence_by_key.get(concept.key))

    in_scope_keys = catalog.scope_concept_keys(resolved_scope)
    concept_payloads: dict[str, dict[str, Any]] = {}
    for concept in catalog.concepts:
        if concept.key in in_scope_keys:
            concept_payloads[concept.key] = _concept_progress(
                catalog, concept, resolved_scope, normalized_evidence
            )

    ranked = _rank_candidates(
        catalog,
        resolved_scope,
        list(concept_payloads.values()),
        normalized_evidence,
    )
    next_concept: dict[str, Any] | None = None
    if ranked:
        _sort_key, chosen, reason = ranked[0]
        chosen["is_next"] = True
        module = catalog.modules_by_key[chosen["module_key"]]
        next_concept = {
            **chosen,
            "module_name": module.name,
            "reason": reason,
            "reason_label": REASON_LABELS[reason],
            "unlocks_count": _in_scope_hard_dependents(
                catalog, resolved_scope, chosen["key"]
            ),
        }

    modules_payload: list[dict[str, Any]] = []
    for module in catalog.modules:
        topics_payload: list[dict[str, Any]] = []
        module_items: list[dict[str, Any]] = []
        for topic in module.topics:
            subtopics_payload: list[dict[str, Any]] = []
            for subtopic in topic.subtopics:
                items = [
                    concept_payloads[concept.key]
                    for concept in subtopic.concepts
                    if concept.key in concept_payloads
                ]
                if not items:
                    continue
                module_items.extend(items)
                subtopics_payload.append(
                    {
                        "key": subtopic.key,
                        "name": subtopic.name,
                        "description": subtopic.description,
                        "order_index": subtopic.order_index,
                        "concepts": items,
                    }
                )
            if subtopics_payload:
                topics_payload.append(
                    {
                        "key": topic.key,
                        "name": topic.name,
                        "description": topic.description,
                        "order_index": topic.order_index,
                        "subtopics": subtopics_payload,
                    }
                )
        if not module_items:
            continue
        module_summary = _summarize(module_items)
        modules_payload.append(
            {
                "key": module.key,
                "name": module.name,
                "description": module.description,
                "order_index": module.order_index,
                "summary": module_summary,
                "status": _module_status(module_summary),
                "has_next": bool(
                    next_concept is not None
                    and next_concept["module_key"] == module.key
                ),
                "topics": topics_payload,
            }
        )

    all_items = list(concept_payloads.values())
    summary = _summarize(all_items)
    weak_concepts = [
        {
            "key": item["key"],
            "name": item["name"],
            "module_key": item["module_key"],
            "target_depth": item["target_depth"],
            "target_depth_label": item["target_depth_label"],
            "mastery_label": item["mastery_label"],
            "evidence_count": item["evidence_count"],
        }
        for item in sorted(all_items, key=lambda entry: entry["order_index"])
        if item["mastery_status"] == STATUS_WEAK
    ]
    return {
        "curriculum_key": CURRICULUM_KEY,
        "curriculum_version": CURRICULUM_VERSION,
        "scope": resolved_scope,
        "scope_source": scope_source,
        "summary": summary,
        "modules": modules_payload,
        "next_concept": next_concept,
        "weak_concepts": weak_concepts,
    }


def _summarize(items: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "total_concepts": len(items),
        "mastered_count": sum(1 for item in items if item["mastery_status"] == STATUS_MASTERED),
        "learning_count": sum(1 for item in items if item["mastery_status"] == STATUS_LEARNING),
        "weak_count": sum(1 for item in items if item["mastery_status"] == STATUS_WEAK),
        "not_started_count": sum(
            1 for item in items if item["mastery_status"] == STATUS_NOT_STARTED
        ),
        "locked_count": sum(1 for item in items if item["locked"]),
        "started_count": sum(
            1 for item in items if item["mastery_status"] != STATUS_NOT_STARTED
        ),
        "eligible_count": sum(1 for item in items if item["eligible"]),
    }


__all__ = [
    "REASON_IN_PROGRESS_READY",
    "REASON_LABELS",
    "REASON_PREREQUISITE_UNLOCKED",
    "REASON_WEAK_READY",
    "STATUS_LEARNING",
    "STATUS_MASTERED",
    "STATUS_NOT_STARTED",
    "STATUS_WEAK",
    "build_progress_payload",
    "mastery_label_for",
    "mastery_status_for",
    "normalize_scope",
]
