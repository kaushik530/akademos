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

## Day 2 public serialization and grading notes

- The canonical JSON remains backend-only content. Learner-facing assessment
  responses use a separate public schema containing only `id`, `primary_kc`,
  `tagged_kcs`, `kind`, `format`, `stem`, and (for MCQs) option `id`/`text`.
- Never serialize `answer`, `accepted_variants`, `explanation`, `author`,
  `review_status`, `reviewed_by`, or distractor `misconception` fields before
  submission.
- MCQ grading compares the submitted option ID with `answer.expected`.
- Typed grading collapses whitespace and applies case-folding, then compares
  against `answer.expected` plus every explicit `accepted_variants` entry. There
  is no fuzzy, substring, numerical, or LLM grading.
- The bank now contains 20 items across `REC`, `MEMO`, `ARR`, and `STKQ`; each KC
  has 2 diagnostic, 1 guided, and 2 reassessment items.
