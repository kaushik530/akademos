# Day 5 — Prerequisite-Aware Diagnosis: Requirements

## Goal
When a learner struggles with a target KC (DP, DIJK), identify which prerequisite
knowledge might be responsible, using existing BKT/response evidence and the
canonical prerequisite graph. Deterministic, explainable, no LLM, no mastery
propagation between KCs.

## Deliverables (implemented)
- `backend/app/algorithms/diagnosis.py` — pure diagnosis algorithm:
  evidence states (`suspected`/`confirmed`/`rejected`/`inconclusive`) derived from
  the existing Day-1 labels plus answer counts; layered reverse-BFS prerequisite
  traversal (expand only through confirmed/suspected, or inconclusive while
  unexplained); hard paths prioritised over soft paths (soft `TREE→HEAP→DIJK`
  never blocks while hard evidence is unresolved); probe recommendation with
  per-KC/total budgets over unanswered diagnostic questions only.
- `backend/app/services/diagnosis_service.py` — DB adapter building primary-KC
  evidence from `bkt_state`/`responses` (tagged KCs ignored) and the unanswered
  diagnostic probe pool; delegates all rules to the pure module.
- Tests: `tests/test_diagnosis.py` (pure, explicit C/W fixtures) and
  `tests/test_diagnosis_service.py` (persisted-evidence integration).

## Evidence-state rules
Existing values reused unchanged: labels from `app/algorithms/labels.py`
(min 2 answers; p<0.30 needs_practice; p>0.70 looks_solid). Proposed Day-5
rules on top: confirmed = needs_practice with wrong majority; suspected =
single wrong, or needs_practice/unclear with conflicting or wrong-majority
evidence; rejected = looks_solid with no conflicting answers; inconclusive =
missing state, single correct, unclear without wrong majority, or conflicting
looks_solid evidence (e.g. typed WC). Conflicts never confirm or reject a gap.
Missing BKT state is never a gap, and missing target evidence yields
`insufficient_evidence`, not `no_struggle`. When multiple confirmed hard
prerequisites exist, the deepest one is the primary root.

The target KC uses the same overall-evidence classification as prerequisites
(not the latest answer alone):
- `rejected` (`looks_solid` with no conflict) → `no_struggle`.
- `confirmed` / `suspected` (e.g. `needs_practice`, single wrong, unclear with
  wrong majority) → trigger prerequisite investigation.
- `inconclusive` (e.g. single correct/`no_evidence`, one-correct/one-wrong
  `unclear` without wrong majority, conflicting `looks_solid`) →
  `insufficient_evidence` with the classification reasons, no findings/probes.
- `target_struggle=True/False` explicitly overrides the derived status.

## Day 5 follow-up: target-evidence bug fix
The original `_target_is_struggling` helper fell back to `last_correct` for
`no_evidence` (<2 answers) and `unclear` evidence. That made one correct answer
return `no_struggle` and made a 1-1 conflicting target depend on answer order
(latest correct → `no_struggle`). The fix removes that latest-answer heuristic
and reuses `classify_gap_state` on the target evidence. BKT parameters, update
logic and mastery labels are unchanged.

## Assumptions requiring validation
- Wrong-majority condition for confirmed/suspected downgrades.
- Probe budgets: max 2 per KC, max 4 per diagnosis run.
- Diagnostic-kind questions only as probes.
- Minimum new question coverage for an end-to-end DP/DIJK demo (not authored
  Day 5): 2 diagnostic each for DP, DIJK, GRAPH, HEAP. TREE optional (soft),
  BIGO not needed (isolated). Until then, GRAPH/HEAP findings honestly report
  `bank_missing`/`inconclusive`.
