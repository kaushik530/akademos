from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.assessment import PublicQuestion


class DiagnosisFindingResponse(BaseModel):
    """One investigated prerequisite KC from the Day 5 diagnosis result."""

    kc_id: str
    state: Literal["suspected", "confirmed", "rejected", "inconclusive"]
    distance: int = Field(..., ge=1, description="1 means an immediate prerequisite of the target.")
    is_soft_path: bool = Field(
        ...,
        description="True when at least one edge on the target-to-KC prerequisite path is soft.",
    )
    path: list[str] = Field(..., description="Target-to-KC path following prerequisite edges backwards.")
    reasons: list[str] = Field(default_factory=list, description="Algorithm reason codes for this finding.")
    total_answers: int = Field(..., ge=0)
    correct_answers: int = Field(..., ge=0)
    wrong_answers: int = Field(..., ge=0)


class TargetEvidenceResponse(BaseModel):
    """The learner's existing evidence for the target KC (raw probability is not exposed)."""

    label: str = Field(..., description="Day-1 learner label: no_evidence, needs_practice, unclear, or looks_solid.")
    total_answers: int = Field(..., ge=0)
    correct_answers: int = Field(..., ge=0)
    wrong_answers: int = Field(..., ge=0)


class DiagnosisResponse(BaseModel):
    """Read-only prerequisite-aware diagnosis for the authenticated learner."""

    target_kc: str
    outcome: Literal[
        "no_struggle",
        "insufficient_evidence",
        "root_gap_confirmed",
        "suspected_root",
        "target_itself",
    ]
    primary_root_kc: str | None = Field(
        default=None,
        description="Deepest confirmed hard prerequisite, suspected prerequisite, or null when not applicable.",
    )
    target_evidence: TargetEvidenceResponse | None = Field(
        default=None,
        description="Null when no BKT evidence exists for the target KC.",
    )
    findings: list[DiagnosisFindingResponse] = Field(default_factory=list)
    recommended_probes: list[PublicQuestion] = Field(
        default_factory=list,
        description="Unanswered diagnostic questions (learner-safe public shape).",
    )
    further_investigation_possible: bool = Field(
        ...,
        description="True when at least one unanswered diagnostic probe is recommended.",
    )
    reasons: list[str] = Field(default_factory=list, description="Top-level algorithm reason codes.")
