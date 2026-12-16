# BKT Parameter Assumptions

These are fixed initial assumptions for the MVP, not fitted parameters:

| Parameter | Value | Meaning |
|---|---:|---|
| `P(L0)` | `0.40` | Initial probability of knowing a KC |
| `P(T)` | `0.15` | Learning transition probability |
| `P(S)` | `0.10` | Slip probability |
| `P(G)` MCQ | `0.25` | Guess probability for four-option MCQ |
| `P(G)` typed | `0.05` | Assumed guess probability for typed answer |

Document these as assumptions in code and reports. Do not claim DSA calibration. Do not expose an unseen learner's initial prior as observed mastery. The learner-facing label is `no_evidence` until at least two answers exist for the KC.

For each response, calculate the observation posterior first, then apply the learning transition. No forgetting model is included in the MVP.

## Day 5 diagnosis assumptions (not BKT parameters)

Diagnosis (`app/algorithms/diagnosis.py`) consumes BKT labels/counts unchanged and
adds proposed rules: a prerequisite gap is `confirmed` only for a `needs_practice`
label with a wrong-answer majority; conflicting evidence never confirms or
rejects a gap (ties/conflicts downgrade to `suspected` or `inconclusive`);
fewer than two answers can never confirm or reject a gap. Missing evidence for
the target yields `insufficient_evidence`, not `no_struggle`. Target evidence
uses the same overall classification (not the latest answer alone): rejected
`looks_solid` → `no_struggle`, confirmed/suspected → prerequisite
investigation, and inconclusive (e.g. single correct or conflicting `unclear`)
→ `insufficient_evidence`; explicit `target_struggle=True/False` overrides.
Probe budgets (max 2 per KC, max 4 per run) are unvalidated assumptions pending
pilot data. No BKT parameter values were changed by Day 5.
