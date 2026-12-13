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
