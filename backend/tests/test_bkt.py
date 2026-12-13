from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.bkt import (  # noqa: E402
    ASSUMED_BKT_PARAMS,
    BKTParameters,
    guess_for_format,
    update_bkt,
    update_mastery,
)


def test_bkt_mcq_numeric_checkpoints():
    p0 = ASSUMED_BKT_PARAMS.p_l0
    assert p0 == pytest.approx(0.40, abs=1e-9)

    p1_correct = update_bkt(p0, correct=True, question_format="mcq")
    assert p1_correct == pytest.approx(0.75, abs=0.01)

    p2_correct = update_bkt(p1_correct, correct=True, question_format="mcq")
    assert p2_correct == pytest.approx(0.93, abs=0.01)

    p1_wrong = update_bkt(p0, correct=False, question_format="mcq")
    assert p1_wrong == pytest.approx(0.22, abs=0.01)

    p2_wrong = update_bkt(p1_wrong, correct=False, question_format="mcq")
    assert p2_wrong == pytest.approx(0.18, abs=0.01)

    p_high_wrong = update_bkt(0.90, correct=False, question_format="mcq")
    assert p_high_wrong == pytest.approx(0.61, abs=0.01)


def test_bkt_typed_uses_lower_guess_probability():
    assert guess_for_format("typed") == pytest.approx(0.05, abs=1e-9)
    assert guess_for_format("mcq") == pytest.approx(0.25, abs=1e-9)

    p_typed_correct = update_bkt(0.40, correct=True, question_format="typed")
    p_mcq_correct = update_bkt(0.40, correct=True, question_format="mcq")
    assert p_typed_correct == pytest.approx(
        update_mastery(0.40, True, p_learn=0.15, p_guess=0.05, p_slip=0.10),
        abs=1e-9,
    )
    assert p_typed_correct > p_mcq_correct

    p_typed_wrong = update_bkt(0.40, correct=False, question_format="typed")
    assert p_typed_wrong == pytest.approx(0.2057377, abs=0.01)


def test_bkt_observation_before_learning_order():
    # At prior=0.40, wrong MCQ:
    # Observation-first -> posterior=0.04/0.49=0.08163, then +0.15*(1-posterior) -> 0.21939.
    # Learning-first would yield prior'=0.49, posterior=(0.49*0.1)/(0.49*0.1+0.51*0.75)=0.11356.
    result = update_bkt(0.40, correct=False, question_format="mcq")
    assert result == pytest.approx(0.219388, abs=1e-5)
    assert abs(result - 0.11356) > 0.05


def test_bkt_boundary_priors_stay_within_probability_range():
    for prior in (0.0, 1.0):
        for correct in (True, False):
            updated = update_bkt(prior, correct=correct, question_format="mcq")
            assert 0.0 <= updated <= 1.0


def test_bkt_rejects_invalid_probabilities_and_formats():
    for bad in (-0.01, 1.01, float("nan"), float("inf"), True):
        with pytest.raises(ValueError):
            update_bkt(bad, correct=True, question_format="mcq")
        with pytest.raises(ValueError):
            update_mastery(0.40, correct=True, p_learn=bad)
        with pytest.raises(ValueError):
            BKTParameters(p_s=bad)

    with pytest.raises(ValueError):
        update_bkt(0.40, correct=True, question_format="essay")


def test_bkt_params_immutable_and_module_pure():
    with pytest.raises(FrozenInstanceError):
        ASSUMED_BKT_PARAMS.p_t = 0.50  # type: ignore[misc]

    source = (BACKEND_DIR / "app" / "algorithms" / "bkt.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])

    forbidden = {"fastapi", "sqlalchemy", "openai", "anthropic", "httpx", "requests"}
    assert imports.isdisjoint(forbidden)
