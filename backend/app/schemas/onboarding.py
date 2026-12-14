from __future__ import annotations

from datetime import date, datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator

Subject = Literal["dsa"]

# Curriculum scope values accepted by the active API. ``advanced`` is a valid
# stored value for a future enablement but is deliberately not selectable
# today because detailed advanced content does not exist yet.
ActiveDepth = Literal["fundamentals", "interview_ready"]

# Backwards-compatible alias for the stored scope. The database column keeps
# the historical ``desired_depth`` name; user facing copy calls it the
# Learning Track / Curriculum Scope.
DesiredDepth = Literal["fundamentals", "interview_ready", "advanced"]

Weekday = Literal[
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

# Canonical storage order for available days. The API accepts any order but
# rejects duplicates and persists a deterministic Monday-first list.
WEEKDAY_ORDER: tuple[str, ...] = get_args(Weekday)


class OnboardingPreferencesInput(BaseModel):
    """Validated onboarding payload for the redesigned Day 4 form.

    ``extra="forbid"`` means ownership fields such as ``user_id``, the removed
    ``primary_goal`` / ``additional_goals`` / ``current_proficiency`` fields,
    a learner-supplied ``subject`` and any other unknown field are rejected
    with HTTP 422. The learner always comes from the verified JWT and the
    subject is fixed server side.
    """

    model_config = ConfigDict(extra="forbid")

    desired_depth: ActiveDepth
    daily_study_minutes: int = Field(..., ge=10, le=480)
    available_days: list[Weekday] = Field(..., min_length=1, max_length=7)
    # Optional aspirational target date. Omitting it, or sending null, clears
    # any previously saved value (replace semantics on PUT).
    target_date: date | None = None

    @field_validator("available_days")
    @classmethod
    def _validate_available_days(cls, days: list[Weekday]) -> list[Weekday]:
        if len(set(days)) != len(days):
            raise ValueError("Available days must not contain duplicates.")
        return sorted(days, key=WEEKDAY_ORDER.index)

    @field_validator("target_date")
    @classmethod
    def _validate_target_date(cls, value: date | None) -> date | None:
        if value is not None and value < date.today():
            raise ValueError("Target date must not be in the past.")
        return value


class OnboardingPreferencesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject: Subject
    desired_depth: DesiredDepth
    daily_study_minutes: int
    available_days: list[Weekday]
    target_date: date | None = None
    created_at: datetime
    updated_at: datetime


class OnboardingStateResponse(BaseModel):
    """Documented GET/PUT envelope.

    ``completed`` is false and ``preferences`` is null when the authenticated
    learner has not saved onboarding yet. A saved record always has
    ``completed`` true and a non-null ``preferences`` object.
    """

    completed: bool
    preferences: OnboardingPreferencesResponse | None = None
