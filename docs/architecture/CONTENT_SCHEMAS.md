# Akademos Content Schemas — Initial Conventions

The exact schema should be implemented with the repository's existing validation library where practical. Do not maintain separate, contradictory schemas in Python code, JSON, and frontend code.

## Knowledge Component

Required fields:
- `id`: stable uppercase identifier.
- `name`: human-readable name.
- `concept` or `area`: broad subject area.
- `difficulty`: author estimate (for example, 1–3).
- `minutes`: estimated learning time.
- `objective`: observable learning objective.

## Prerequisite edge

Required fields:
- `from`: prerequisite KC ID.
- `to`: dependent KC ID.
- `type`: `hard` or `soft` for the initial dataset.
- `rationale`: why the relationship is proposed.
- `source`: `authors` for team-authored relationships unless a real source is recorded.
- `review`: explicit review state; author-created edges remain pending external review until independently checked.

## Question

Required fields:
- `id`: unique stable ID.
- `kc`: exactly one primary KC.
- `also`: zero or more secondary/tagged KCs, used only as diagnostic hints by default.
- `kind`: `diagnostic`, `guided`, or `reassess`.
- `format`: `mcq` or `typed`.
- `difficulty`: author estimate.
- `stem`: clear prompt.
- `options`: exactly four uniquely identified choices for MCQ; omit or leave empty for typed answer.
- `answer`: backend-only answer key; never include in learner-facing API response models.
- `explanation`: explanation of the correct reasoning.
- `author`: author identifier/name or agreed team label.
- `reviewed_by`: nullable until a real independent reviewer checks the question.
- `review_status`: explicit status such as `draft` or `author_checked_pending_peer_review`.

For MCQs, each distractor should have a `misconception` tag describing the misconception it represents. Use `null`/`none` only for the correct answer if the schema requires the field on every option.
