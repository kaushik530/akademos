---
name: bkt-learner-model
description: Implements or reviews Bayesian Knowledge Tracing updates, assumed BKT parameters, evidence counts, learner labels, and mathematical unit tests. Use for learner modelling; do not use for content authoring or API/UI wiring.
---

# BKT Learner Model Skill

## Fixed Day 1 assumptions
- Initial knowledge `P(L0) = 0.40`.
- Learning transition `P(T) = 0.15`.
- Slip `P(S) = 0.10`.
- Guess for four-option MCQ `P(G) = 0.25`.
- Guess for typed answers `P(G) = 0.05` (an explicit assumption, not an empirically fitted value).

Keep these values in one named configuration/parameter object and label them as assumed in comments and documentation.

## Update order
1. Compute the observation posterior from the prior and answer correctness using the format-specific guess probability and slip probability.
2. Apply the learning transition to the posterior.
3. Return the new probability.

For a correct answer:
`posterior = prior * (1 - slip) / (prior * (1 - slip) + (1 - prior) * guess)`

For an incorrect answer:
`posterior = prior * slip / (prior * slip + (1 - prior) * (1 - guess))`

Learning transition:
`updated = posterior + (1 - posterior) * learn`

## Learner labels
- Fewer than 2 answers: `no_evidence` regardless of prior.
- With at least 2 answers and `p < 0.30`: `needs_practice`.
- With at least 2 answers and `p > 0.70`: `looks_solid`.
- Otherwise, including exactly `0.30` and `0.70`: `unclear`.

## Required unit-test checkpoints (MCQ unless noted)
- One correct from 0.40 -> approximately 0.75.
- A second correct -> approximately 0.93.
- One wrong from 0.40 -> approximately 0.22.
- A second wrong -> approximately 0.18.
- One wrong from 0.90 -> approximately 0.61.
- Typed answer uses guess probability 0.05.
- Invalid probabilities are rejected.

## Guardrails
- The module must be pure and independently testable.
- Never describe assumed probabilities as measured mastery or trained parameters.
- Do not implement forgetting or a review schedule in the MVP.
- Do not let graph edges automatically modify another KC's BKT state.
