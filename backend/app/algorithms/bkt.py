from __future__ import annotations

from dataclasses import dataclass
import math


def validate_probability(value: float, name: str = "probability") -> float:
    """Ensure a probability value is a finite number within [0.0, 1.0]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a numeric probability, got {value!r}.")
    val = float(value)
    if not math.isfinite(val) or val < 0.0 or val > 1.0:
        raise ValueError(f"{name} must be within [0.0, 1.0], got {value!r}.")
    return val


@dataclass(frozen=True)
class BKTParameters:
    """Assumed initial BKT parameters for the Akademos MVP (not fitted from DSA data)."""

    p_l0: float = 0.40
    p_t: float = 0.15
    p_s: float = 0.10
    p_g_mcq: float = 0.25
    p_g_typed: float = 0.05

    def __post_init__(self) -> None:
        validate_probability(self.p_l0, "p_l0")
        validate_probability(self.p_t, "p_t")
        validate_probability(self.p_s, "p_s")
        validate_probability(self.p_g_mcq, "p_g_mcq")
        validate_probability(self.p_g_typed, "p_g_typed")


ASSUMED_BKT_PARAMS = BKTParameters()

# Version identifier stored alongside persisted BKT state/traces. It changes only
# when the assumed parameter set or update definition is intentionally revised.
BKT_PARAMETER_VERSION = "day1-assumed-v1"


def guess_for_format(
    question_format: str,
    params: BKTParameters = ASSUMED_BKT_PARAMS,
) -> float:
    """Return the assumed guess probability P(G) for a supported question format."""
    fmt = (question_format or "").strip().lower()
    if fmt == "mcq":
        return params.p_g_mcq
    if fmt == "typed":
        return params.p_g_typed
    raise ValueError(f"Unsupported question format: {question_format!r}. Expected 'mcq' or 'typed'.")


def update_mastery(
    p_known: float,
    correct: bool,
    p_learn: float = ASSUMED_BKT_PARAMS.p_t,
    p_guess: float = ASSUMED_BKT_PARAMS.p_g_mcq,
    p_slip: float = ASSUMED_BKT_PARAMS.p_s,
) -> float:
    """Apply observation posterior FIRST, then learning transition SECOND."""
    prior = validate_probability(p_known, "prior")
    learn = validate_probability(p_learn, "p_learn")
    guess = validate_probability(p_guess, "p_guess")
    slip = validate_probability(p_slip, "p_slip")

    if correct:
        numerator = prior * (1.0 - slip)
        denominator = numerator + (1.0 - prior) * guess
    else:
        numerator = prior * slip
        denominator = numerator + (1.0 - prior) * (1.0 - guess)

    if denominator <= 0.0:
        raise ValueError(
            "Invalid BKT probability combination leads to zero observation likelihood."
        )

    posterior = numerator / denominator
    return posterior + (1.0 - posterior) * learn


def update_bkt(
    prior: float,
    correct: bool,
    question_format: str = "mcq",
    params: BKTParameters = ASSUMED_BKT_PARAMS,
) -> float:
    """Pure BKT update selecting format-specific P(G) from an explicit parameter object."""
    guess = guess_for_format(question_format, params=params)
    return update_mastery(
        p_known=prior,
        correct=correct,
        p_learn=params.p_t,
        p_guess=guess,
        p_slip=params.p_s,
    )
