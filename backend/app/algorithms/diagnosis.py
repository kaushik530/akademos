from __future__ import annotations

from dataclasses import dataclass, replace

from app.algorithms.bkt import validate_probability
from app.algorithms.labels import (
    LABEL_LOOKS_SOLID,
    LABEL_NEEDS_PRACTICE,
    LABEL_NO_EVIDENCE,
    LABEL_UNCLEAR,
    classify_kc_label,
)
from app.content.graph import PrerequisiteGraph

# --- Diagnostic gap states (per prerequisite KC) ---------------------------
STATE_SUSPECTED = "suspected"
STATE_CONFIRMED = "confirmed"
STATE_REJECTED = "rejected"
STATE_INCONCLUSIVE = "inconclusive"

# --- Diagnosis outcomes (for the target KC) --------------------------------
OUTCOME_NO_STRUGGLE = "no_struggle"
OUTCOME_ROOT_GAP_CONFIRMED = "root_gap_confirmed"
OUTCOME_SUSPECTED_ROOT = "suspected_root"
OUTCOME_TARGET_ITSELF = "target_itself"
OUTCOME_INSUFFICIENT_EVIDENCE = "insufficient_evidence"

# Reason codes attached to findings/results for explainability.
REASON_MISSING_EVIDENCE = "missing_evidence"
REASON_NO_ANSWERS = "no_answers"
REASON_SINGLE_INCORRECT = "single_incorrect"
REASON_SINGLE_CORRECT = "single_correct"
REASON_NEEDS_PRACTICE = "needs_practice"
REASON_LOOKS_SOLID = "looks_solid"
REASON_UNCLEAR_WRONG_MAJORITY = "unclear_wrong_majority"
REASON_UNCLEAR_NOT_WRONG_MAJORITY = "unclear_not_wrong_majority"
REASON_CONFLICTING_EVIDENCE = "conflicting_evidence"
REASON_BANK_MISSING = "bank_missing"
REASON_ALL_PROBES_ANSWERED = "all_probes_answered"
REASON_SOFT_PREREQUISITE = "soft_prerequisite"
REASON_TARGET_STRUGGLE = "target_struggle"
REASON_NO_PREREQUISITES = "no_prerequisites"


class DiagnosisError(ValueError):
    """Raised when diagnosis inputs are structurally invalid."""


@dataclass(frozen=True)
class DiagnosisConfig:
    """Proposed investigation budgets.

    These are Day-5 assumptions requiring validation with real learners;
    they are not derived from the BKT parameters or label thresholds.
    """

    max_probes_per_kc: int = 2
    max_total_probes: int = 4

    def __post_init__(self) -> None:
        for name, value in (
            ("max_probes_per_kc", self.max_probes_per_kc),
            ("max_total_probes", self.max_total_probes),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer, got {value!r}.")


@dataclass(frozen=True)
class ResponseEvidence:
    """One primary-KC response. Tagged (``also``) KCs never appear here."""

    question_id: str
    correct: bool


@dataclass(frozen=True)
class EvidenceSummary:
    """BKT/count evidence for one primary KC, decoupled from ORM rows."""

    kc_id: str
    p_known: float | None
    total_answers: int
    correct_answers: int
    wrong_answers: int
    responses: tuple[ResponseEvidence, ...] = ()

    def __post_init__(self) -> None:
        if not self.kc_id or not self.kc_id.strip():
            raise ValueError("kc_id must not be blank.")
        for name, value in (
            ("total_answers", self.total_answers),
            ("correct_answers", self.correct_answers),
            ("wrong_answers", self.wrong_answers),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer, got {value!r}.")
        if self.correct_answers + self.wrong_answers != self.total_answers:
            raise ValueError(
                "correct_answers + wrong_answers must equal total_answers: "
                f"{self.correct_answers} + {self.wrong_answers} != {self.total_answers}."
            )
        if self.p_known is not None:
            validate_probability(self.p_known, "p_known")

    @property
    def label(self) -> str:
        if self.p_known is None:
            return LABEL_NO_EVIDENCE
        return classify_kc_label(self.p_known, self.total_answers)

    @property
    def last_correct(self) -> bool | None:
        if not self.responses:
            return None
        return self.responses[-1].correct


def classify_gap_state(
    evidence: EvidenceSummary | None,
) -> tuple[str, tuple[str, ...]]:
    """Map one KC's evidence to a gap state: suspected/confirmed/rejected/inconclusive.

    Uses the existing Day-1 label thresholds (see ``labels.py``) plus answer
    counts. Never treats missing state as lack of knowledge, and never treats
    a single response as proof. The wrong-majority conditions are proposed
    Day-5 rules that downgrade label-only verdicts when evidence conflicts.
    """
    if evidence is None or evidence.p_known is None:
        return STATE_INCONCLUSIVE, (REASON_MISSING_EVIDENCE,)
    if evidence.total_answers == 0:
        return STATE_INCONCLUSIVE, (REASON_NO_ANSWERS,)

    label = evidence.label
    wrong_majority = evidence.wrong_answers > evidence.correct_answers
    has_conflict = evidence.correct_answers > 0 and evidence.wrong_answers > 0

    if evidence.total_answers < 2:
        # Label is necessarily no_evidence here regardless of p_known.
        if evidence.wrong_answers > evidence.correct_answers:
            return STATE_SUSPECTED, (REASON_SINGLE_INCORRECT,)
        return STATE_INCONCLUSIVE, (REASON_SINGLE_CORRECT,)

    if label == LABEL_NEEDS_PRACTICE:
        reasons = [REASON_NEEDS_PRACTICE]
        if has_conflict:
            reasons.append(REASON_CONFLICTING_EVIDENCE)
        if wrong_majority:
            return STATE_CONFIRMED, tuple(reasons)
        return STATE_SUSPECTED, tuple(reasons)

    if label == LABEL_LOOKS_SOLID:
        reasons = [REASON_LOOKS_SOLID]
        if has_conflict:
            reasons.append(REASON_CONFLICTING_EVIDENCE)
            if wrong_majority:
                return STATE_SUSPECTED, tuple(reasons)
            return STATE_INCONCLUSIVE, tuple(reasons)
        return STATE_REJECTED, tuple(reasons)

    # LABEL_UNCLEAR (includes p exactly 0.30 / 0.70 with >= 2 answers).
    if wrong_majority:
        reasons = [REASON_UNCLEAR_WRONG_MAJORITY]
        if has_conflict:
            reasons.append(REASON_CONFLICTING_EVIDENCE)
        return STATE_SUSPECTED, tuple(reasons)
    return STATE_INCONCLUSIVE, (REASON_UNCLEAR_NOT_WRONG_MAJORITY,)


@dataclass(frozen=True)
class PrerequisiteCandidate:
    """A prerequisite KC reachable from the target, with its best path."""

    kc_id: str
    distance: int  # 1 = immediate prerequisite of the target
    path: tuple[str, ...]  # target -> ... -> kc_id following prereq edges backwards
    edge_types: tuple[str, ...]  # edge types along path, target-side first
    is_soft_path: bool


@dataclass(frozen=True)
class GapFinding:
    """Diagnostic verdict for one investigated prerequisite KC."""

    kc_id: str
    state: str
    distance: int
    is_soft_path: bool
    path: tuple[str, ...]
    reasons: tuple[str, ...] = ()
    total_answers: int = 0
    correct_answers: int = 0
    wrong_answers: int = 0

    @property
    def label(self) -> str:
        return self.reasons[0] if self.reasons else ""


@dataclass(frozen=True)
class DiagnosisResult:
    target_kc: str
    outcome: str
    findings: tuple[GapFinding, ...] = ()
    recommended_probes: tuple[str, ...] = ()
    primary_root: str | None = None
    reasons: tuple[str, ...] = ()

    def finding_for(self, kc_id: str) -> GapFinding | None:
        for finding in self.findings:
            if finding.kc_id == kc_id:
                return finding
        return None


def _reverse_adjacency(
    graph: PrerequisiteGraph,
) -> dict[str, tuple[tuple[str, str], ...]]:
    """Map each KC to its immediate prerequisites: kc -> ((prereq, edge_type), ...).

    Sorted hard-edge-first, then KC id, so first discovery is the preferred path.
    """
    adjacency: dict[str, list[tuple[str, str]]] = {kc.id: [] for kc in graph.kcs}
    for edge in graph.edges:
        if edge.from_kc not in adjacency or edge.to_kc not in adjacency:
            raise DiagnosisError(
                f"Edge references unknown KC: {edge.from_kc!r} -> {edge.to_kc!r}."
            )
        adjacency[edge.to_kc].append((edge.from_kc, edge.type))
    return {
        kc_id: tuple(sorted(edges, key=lambda e: (0 if e[1] == "hard" else 1, e[0])))
        for kc_id, edges in adjacency.items()
    }


def _assert_acyclic_from(
    adjacency: dict[str, tuple[tuple[str, str], ...]]
) -> None:
    """3-color DFS over the whole prerequisite graph; raise on any cycle."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {kc_id: WHITE for kc_id in adjacency}

    def visit(node: str, stack: list[str]) -> None:
        color[node] = GRAY
        stack.append(node)
        for prereq, _edge_type in adjacency.get(node, ()):
            if color.get(prereq, BLACK) == GRAY:
                start = stack.index(prereq)
                cycle = stack[start:] + [prereq]
                raise DiagnosisError(
                    "Directed cycle detected in prerequisite graph: " + " -> ".join(cycle) + "."
                )
            if color.get(prereq, BLACK) == WHITE:
                visit(prereq, stack)
        stack.pop()
        color[node] = BLACK

    for kc_id in adjacency:
        if color[kc_id] == WHITE:
            visit(kc_id, [])


def _target_evidence_status(
    evidence: EvidenceSummary | None,
) -> tuple[str, tuple[str, ...]]:
    """Classify target evidence from overall counts and label, not latest answer.

    Reuses the same conservative gap-state rules applied to prerequisite KCs.
    """
    return classify_gap_state(evidence)


_STATE_PRIORITY = {
    STATE_CONFIRMED: 0,
    STATE_SUSPECTED: 1,
    STATE_INCONCLUSIVE: 2,
    STATE_REJECTED: 3,
}


def _finding_sort_key(finding: GapFinding) -> tuple:
    return (
        finding.distance,
        1 if finding.is_soft_path else 0,
        _STATE_PRIORITY[finding.state],
        finding.kc_id,
    )


@dataclass
class _Partial:
    candidate: PrerequisiteCandidate
    state: str
    reasons: tuple[str, ...]
    total: int = 0
    correct: int = 0
    wrong: int = 0


def diagnose(
    graph: PrerequisiteGraph,
    target_kc: str,
    evidence: dict[str, EvidenceSummary] | None = None,
    probe_pool: dict[str, tuple[str, ...]] | None = None,
    answered_question_ids: frozenset[str] | set[str] = frozenset(),
    target_struggle: bool | None = None,
    config: DiagnosisConfig = DiagnosisConfig(),
) -> DiagnosisResult:
    """Diagnose why a learner struggles with ``target_kc``. Pure and deterministic.

    ``probe_pool`` maps a KC to candidate diagnostic question IDs (already
    filtered to unanswered diagnostic items by the caller); IDs in
    ``answered_question_ids`` or in the learner's recorded responses are
    excluded defensively. ``target_struggle`` defaults to deriving from the
    target's overall evidence using the same gap-state classification as
    prerequisites: ``confirmed``/``suspected`` triggers investigation,
    ``rejected`` returns ``no_struggle``, and ``inconclusive`` returns
    ``insufficient_evidence``. The latest answer alone never decides.
    """
    evidence = evidence or {}
    probe_pool = probe_pool or {}
    if target_kc not in graph.kc_ids:
        raise DiagnosisError(f"Unknown target KC: {target_kc!r}.")
    for kc_id in evidence:
        if kc_id not in graph.kc_ids:
            raise DiagnosisError(f"Evidence references unknown KC: {kc_id!r}.")

    adjacency = _reverse_adjacency(graph)
    _assert_acyclic_from(adjacency)

    target_evidence = evidence.get(target_kc)
    if target_struggle is None:
        if (
            target_evidence is None
            or target_evidence.p_known is None
            or target_evidence.total_answers == 0
        ):
            # No evidence that the learner struggles is not evidence that they do not.
            return DiagnosisResult(
                target_kc=target_kc,
                outcome=OUTCOME_INSUFFICIENT_EVIDENCE,
                reasons=(REASON_MISSING_EVIDENCE,),
            )
        target_state, target_reasons = _target_evidence_status(target_evidence)
        if target_state == STATE_INCONCLUSIVE:
            return DiagnosisResult(
                target_kc=target_kc,
                outcome=OUTCOME_INSUFFICIENT_EVIDENCE,
                reasons=target_reasons,
            )
        target_struggle = target_state in (STATE_CONFIRMED, STATE_SUSPECTED)
    if not target_struggle:
        return DiagnosisResult(target_kc=target_kc, outcome=OUTCOME_NO_STRUGGLE)

    reasons_top: list[str] = [REASON_TARGET_STRUGGLE]
    immediate = adjacency.get(target_kc, ())
    if not immediate:
        reasons_top.append(REASON_NO_PREREQUISITES)
        return DiagnosisResult(
            target_kc=target_kc,
            outcome=OUTCOME_TARGET_ITSELF,
            reasons=tuple(reasons_top),
        )

    # Layered reverse BFS. A node's prerequisites are expanded only if the
    # node is confirmed/suspected, or inconclusive while no confirmed or
    # suspected explanation exists in any layer visited so far.
    partials: dict[str, _Partial] = {}
    frontier: list[PrerequisiteCandidate] = [
        PrerequisiteCandidate(
            kc_id=prereq,
            distance=1,
            path=(target_kc, prereq),
            edge_types=(edge_type,),
            is_soft_path=edge_type != "hard",
        )
        for prereq, edge_type in immediate
    ]
    discovered_states: list[str] = []

    while frontier:
        next_frontier: list[PrerequisiteCandidate] = []
        for cand in frontier:
            ev = evidence.get(cand.kc_id)
            state, reasons = classify_gap_state(ev)
            reasons = reasons + ((REASON_SOFT_PREREQUISITE,) if cand.is_soft_path else ())
            partials[cand.kc_id] = _Partial(
                candidate=cand,
                state=state,
                reasons=reasons,
                total=ev.total_answers if ev else 0,
                correct=ev.correct_answers if ev else 0,
                wrong=ev.wrong_answers if ev else 0,
            )
            discovered_states.append(state)
        has_explanation = any(
            s in (STATE_CONFIRMED, STATE_SUSPECTED) for s in discovered_states
        )
        for cand in frontier:
            partial = partials[cand.kc_id]
            expand = partial.state in (STATE_CONFIRMED, STATE_SUSPECTED) or (
                partial.state == STATE_INCONCLUSIVE and not has_explanation
            )
            if not expand:
                continue
            for prereq, edge_type in adjacency.get(cand.kc_id, ()):
                if prereq in partials or any(c.kc_id == prereq for c in next_frontier):
                    continue  # first (preferred) discovery wins
                next_frontier.append(
                    PrerequisiteCandidate(
                        kc_id=prereq,
                        distance=cand.distance + 1,
                        path=cand.path + (prereq,),
                        edge_types=cand.edge_types + (edge_type,),
                        is_soft_path=cand.is_soft_path or edge_type != "hard",
                    )
                )
        frontier = next_frontier

    findings = tuple(
        sorted(
            (
                GapFinding(
                    kc_id=p.candidate.kc_id,
                    state=p.state,
                    distance=p.candidate.distance,
                    is_soft_path=p.candidate.is_soft_path,
                    path=p.candidate.path,
                    reasons=p.reasons,
                    total_answers=p.total,
                    correct_answers=p.correct,
                    wrong_answers=p.wrong,
                )
                for p in partials.values()
            ),
            key=_finding_sort_key,
        )
    )

    confirmed_hard = [
        f for f in findings if f.state == STATE_CONFIRMED and not f.is_soft_path
    ]
    suspected_hard = [
        f for f in findings if f.state == STATE_SUSPECTED and not f.is_soft_path
    ]
    suspected_soft = [
        f for f in findings if f.state == STATE_SUSPECTED and f.is_soft_path
    ]
    inconclusive_hard = [
        f for f in findings if f.state == STATE_INCONCLUSIVE and not f.is_soft_path
    ]
    soft_only_unresolved = [
        f for f in findings
        if f.is_soft_path and f.state in (STATE_CONFIRMED, STATE_INCONCLUSIVE)
    ]

    def deepest(findings_group: list[GapFinding]) -> GapFinding:
        return min(findings_group, key=lambda f: (-f.distance, f.kc_id))

    primary_root: str | None = None
    if confirmed_hard:
        outcome = OUTCOME_ROOT_GAP_CONFIRMED
        primary_root = deepest(confirmed_hard).kc_id
    elif suspected_hard:
        outcome = OUTCOME_SUSPECTED_ROOT
        primary_root = deepest(suspected_hard).kc_id
    elif inconclusive_hard:
        # A soft-only suspicion never overrides unresolved hard evidence.
        outcome = OUTCOME_INSUFFICIENT_EVIDENCE
    elif suspected_soft:
        # A suspected helpful relationship can suggest a review topic, but it
        # is never promoted to a confirmed prerequisite root.
        outcome = OUTCOME_SUSPECTED_ROOT
        primary_root = deepest(suspected_soft).kc_id
    elif soft_only_unresolved:
        # Optional background links cannot establish that the target itself
        # is the only issue; leave the result inconclusive instead.
        outcome = OUTCOME_INSUFFICIENT_EVIDENCE
    else:
        outcome = OUTCOME_TARGET_ITSELF

    probes = _select_probes(findings, probe_pool, answered_question_ids, evidence, config)
    findings = tuple(_annotate_probe_availability(f, probe_pool, answered_question_ids, evidence) for f in findings)
    return DiagnosisResult(
        target_kc=target_kc,
        outcome=outcome,
        findings=findings,
        recommended_probes=probes,
        primary_root=primary_root,
        reasons=tuple(reasons_top),
    )


def _annotate_probe_availability(
    finding: GapFinding,
    probe_pool: dict[str, tuple[str, ...]],
    answered_question_ids: frozenset[str] | set[str],
    evidence: dict[str, EvidenceSummary],
) -> GapFinding:
    """Explain why no probe can resolve an investigable finding, when applicable."""
    if finding.state in (STATE_CONFIRMED, STATE_REJECTED):
        return finding
    pool = probe_pool.get(finding.kc_id, ())
    if not pool:
        return replace(finding, reasons=finding.reasons + (REASON_BANK_MISSING,))
    already = set(answered_question_ids)
    ev = evidence.get(finding.kc_id)
    if ev is not None:
        already.update(r.question_id for r in ev.responses)
    if all(qid in already for qid in pool):
        return replace(finding, reasons=finding.reasons + (REASON_ALL_PROBES_ANSWERED,))
    return finding


def _select_probes(
    findings: tuple[GapFinding, ...],
    probe_pool: dict[str, tuple[str, ...]],
    answered_question_ids: frozenset[str] | set[str],
    evidence: dict[str, EvidenceSummary],
    config: DiagnosisConfig,
) -> tuple[str, ...]:
    """Recommend unanswered diagnostic probes, hard/investigable KCs first."""
    probes: list[str] = []
    for finding in findings:
        if len(probes) >= config.max_total_probes:
            break
        if finding.state in (STATE_CONFIRMED, STATE_REJECTED):
            continue
        already_answered = set(answered_question_ids)
        ev = evidence.get(finding.kc_id)
        if ev is not None:
            already_answered.update(r.question_id for r in ev.responses)
        available = [
            qid for qid in probe_pool.get(finding.kc_id, ()) if qid not in already_answered
        ]
        if finding.total_answers < 2:
            wanted = min(config.max_probes_per_kc, 2 - finding.total_answers)
        else:
            wanted = 1  # one disambiguating probe for conflicting/unclear evidence
        wanted = min(wanted, config.max_probes_per_kc, config.max_total_probes - len(probes))
        probes.extend(available[: max(wanted, 0)])
    return tuple(probes)


__all__ = [
    "STATE_SUSPECTED",
    "STATE_CONFIRMED",
    "STATE_REJECTED",
    "STATE_INCONCLUSIVE",
    "OUTCOME_NO_STRUGGLE",
    "OUTCOME_ROOT_GAP_CONFIRMED",
    "OUTCOME_SUSPECTED_ROOT",
    "OUTCOME_TARGET_ITSELF",
    "OUTCOME_INSUFFICIENT_EVIDENCE",
    "DiagnosisConfig",
    "DiagnosisError",
    "DiagnosisResult",
    "EvidenceSummary",
    "GapFinding",
    "PrerequisiteCandidate",
    "ResponseEvidence",
    "classify_gap_state",
    "diagnose",
]
