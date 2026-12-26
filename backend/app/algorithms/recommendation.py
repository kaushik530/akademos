from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.algorithms.labels import (
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
)


@dataclass(frozen=True)
class ConceptCandidate:
    kc_id: str
    graph_order: int
    stage_id: int
    mastery_label: str
    total_answers: int
    lesson_completed: bool
    hard_prerequisite_gaps: tuple[str, ...] = ()
    soft_prerequisite_gaps: tuple[str, ...] = ()


@dataclass(frozen=True)
class Recommendation:
    kc_id: str
    action: Literal["lesson", "assessment", "review", "none"]
    reason: str


def rank_candidates(candidates: list[ConceptCandidate]) -> list[Recommendation]:
    """Rank eligible concepts deterministically; never infer mastery from completion."""
    def key(item: ConceptCandidate) -> tuple[int, int, int, str]:
        if item.hard_prerequisite_gaps:
            tier = 0
        elif item.mastery_label == LABEL_NEEDS_PRACTICE:
            tier = 1
        elif item.mastery_label == LABEL_UNCLEAR:
            tier = 2
        elif item.mastery_label == LABEL_NO_EVIDENCE:
            tier = 3
        elif item.mastery_label == LABEL_LOOKS_SOLID and not item.lesson_completed:
            tier = 4
        elif item.lesson_completed:
            tier = 5
        else:
            tier = 6
        return (tier, item.stage_id, item.graph_order, item.kc_id)

    ranked = sorted(candidates, key=key)
    results: list[Recommendation] = []
    for item in ranked:
        if item.hard_prerequisite_gaps:
            names = ", ".join(item.hard_prerequisite_gaps)
            results.append(Recommendation(item.kc_id, "review", f"Review a required prerequisite: {names}."))
        elif item.mastery_label == LABEL_NEEDS_PRACTICE:
            results.append(Recommendation(item.kc_id, "review", "Your assessment evidence indicates this topic needs practice."))
        elif item.mastery_label in (LABEL_NO_EVIDENCE, LABEL_UNCLEAR):
            results.append(Recommendation(item.kc_id, "assessment", "More assessment evidence is needed before choosing the next lesson."))
        elif not item.lesson_completed:
            results.append(Recommendation(item.kc_id, "lesson", "This topic is ready for a first lesson."))
        else:
            results.append(Recommendation(item.kc_id, "none", "This topic has a completed lesson and solid assessment evidence."))
    return results
