from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.labels import (  # noqa: E402
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
    classify_kc_label,
    display_label,
    learner_label_display,
)


def test_no_evidence_when_fewer_than_two_answers():
    for p in (0.0, 0.20, 0.40, 0.75, 0.95):
        assert classify_kc_label(p, 0) == LABEL_NO_EVIDENCE
        assert classify_kc_label(p, 1) == LABEL_NO_EVIDENCE

    assert learner_label_display(0.40, 0) == "No evidence yet"
    assert "40%" not in learner_label_display(0.40, 0)


def test_label_thresholds_and_exact_boundaries():
    assert classify_kc_label(0.299, 2) == LABEL_NEEDS_PRACTICE
    assert classify_kc_label(0.30, 2) == LABEL_UNCLEAR
    assert classify_kc_label(0.50, 2) == LABEL_UNCLEAR
    assert classify_kc_label(0.70, 2) == LABEL_UNCLEAR
    assert classify_kc_label(0.701, 2) == LABEL_LOOKS_SOLID


def test_display_labels_and_validation():
    assert display_label(LABEL_NO_EVIDENCE) == "No evidence yet"
    assert display_label(LABEL_NEEDS_PRACTICE) == "Needs practice"
    assert display_label(LABEL_UNCLEAR) == "Unclear"
    assert display_label(LABEL_LOOKS_SOLID) == "Looks solid"

    with pytest.raises(ValueError):
        classify_kc_label(-0.1, 2)
    with pytest.raises(ValueError):
        classify_kc_label(0.5, -1)
    with pytest.raises(ValueError):
        display_label("unknown_label")
