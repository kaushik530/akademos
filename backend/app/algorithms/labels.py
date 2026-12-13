from __future__ import annotations

from app.algorithms.bkt import validate_probability

MIN_EVIDENCE_ANSWERS = 2
NEEDS_PRACTICE_THRESHOLD = 0.30
LOOKS_SOLID_THRESHOLD = 0.70

LABEL_NO_EVIDENCE = "no_evidence"
LABEL_NEEDS_PRACTICE = "needs_practice"
LABEL_UNCLEAR = "unclear"
LABEL_LOOKS_SOLID = "looks_solid"

DISPLAY_LABELS: dict[str, str] = {
    LABEL_NO_EVIDENCE: "No evidence yet",
    LABEL_NEEDS_PRACTICE: "Needs practice",
    LABEL_UNCLEAR: "Unclear",
    LABEL_LOOKS_SOLID: "Looks solid",
}


def classify_kc_label(p_known: float, answer_count: int) -> str:
    """Map BKT probability and answer count to a canonical Day 1 machine label."""
    p = validate_probability(p_known, "p_known")
    if isinstance(answer_count, bool) or not isinstance(answer_count, int) or answer_count < 0:
        raise ValueError(f"answer_count must be a non-negative integer, got {answer_count!r}.")

    if answer_count < MIN_EVIDENCE_ANSWERS:
        return LABEL_NO_EVIDENCE
    if p < NEEDS_PRACTICE_THRESHOLD:
        return LABEL_NEEDS_PRACTICE
    if p > LOOKS_SOLID_THRESHOLD:
        return LABEL_LOOKS_SOLID
    return LABEL_UNCLEAR


def display_label(machine_label: str) -> str:
    """Convert an internal machine label into learner-facing display text."""
    if machine_label not in DISPLAY_LABELS:
        raise ValueError(f"Unknown learner label: {machine_label!r}.")
    return DISPLAY_LABELS[machine_label]


def learner_label_display(p_known: float, answer_count: int) -> str:
    """Return display text directly from probability and answer count."""
    return display_label(classify_kc_label(p_known, answer_count))
