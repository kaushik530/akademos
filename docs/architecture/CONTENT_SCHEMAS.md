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
- The bank contains 28 items across 8 of 10 KCs. The original 20 items cover
  `REC`, `MEMO`, `ARR`, and `STKQ` with 2 diagnostic, 1 guided, and 2 reassessment
  items each.
- Day 6 adds 8 diagnostic-only items (1 typed + 1 MCQ per KC) for four KCs:
  - `DP` (`DP-DIAG-01` coin-change table state; `DP-DIAG-02` overlapping
    subproblems and optimal substructure)
  - `DIJK` (`DIJK-DIAG-01` weighted shortest-path relaxation; `DIJK-DIAG-02`
    non-negative edge-weight requirement)
  - `GRAPH` (`GRAPH-DIAG-01` BFS layer distance; `GRAPH-DIAG-02` visited-set
    necessity)
  - `HEAP` (`HEAP-DIAG-01` min-heap sift-up after insert; `HEAP-DIAG-02`
    min-frontier extraction for Dijkstra)
- `BIGO` and `TREE` still have no questions. TREE is a soft prerequisite on the
  `TREE → HEAP → DIJK` path, so TREE remains an honest `bank_missing` limitation
  in diagnosis; BIGO is isolated in the graph and is not required for either
  target walkthrough. Asked about any of the four new KCs, a learner has at most
  two diagnostic items and no guided/reassessment items yet.
- Assessment retrieval order is curriculum KC order (the KC declaration order in
  `content/graph.json`, which is already a topological order of the edges), then
  question ID. `fundamentals` learners receive the 24 items for the eight
  foundational KCs and never automatically receive DP or DIJK items;
  `interview_ready` and learners with no saved preferences receive all 28.

## Day 9 canonical curriculum schema

The legacy 10-KC graph and question conventions above remain unchanged for the Day 1–8 assessment/diagnosis flows. Day 9 adds a separate canonical curriculum schema whose source of truth is `backend/app/curriculum/dsa_curriculum.py` and `dsa_prerequisites.py`, validated by `curriculum_validator.py` and exported to `docs/curriculum/dsa_curriculum.json`.

Hierarchy: **module → topic → subtopic → knowledge component (KC)**.

- **Module / topic / subtopic:** stable lowercase slug `key`, non-empty `name`, non-empty `description`, ordered by declaration/`order_index`. Exactly 13 modules in required order (Programming / DSA Foundations through Advanced Problem-Solving Patterns); all 13 must contain Fundamentals KCs. Topics/subtopics must contain at least one concept and keys are globally unique per level.
- **Knowledge component (KC):**
  - `key`: stable uppercase identifier matching `^[A-Z][A-Z0-9_]*$` (e.g. `BIGO`, `ARR`, `FOUND_MEMORY`, `DIJK`).
  - `name`, `description`, `domain` (`dsa`): non-empty strings.
  - `objectives`: non-empty list of unique non-empty observable objectives.
  - `difficulty`: positive number; `estimated_minutes`: positive integer.
  - `fundamentals_depth`: integer L1–L3 or `null`; `interview_ready_depth`: integer L3–L5 or `null`.
  - Scope rules: every KC belongs to at least one scope; every Fundamentals KC must also have an Interview Ready depth ≥ its Fundamentals depth; `scopes` is derived from target depths. Target depths are instructional and separate from BKT mastery labels.
- **Prerequisite edge:** `from_key` (prerequisite), `to_key` (dependent), `edge_type` (`hard` or `soft`), non-empty `rationale`. Endpoints must exist, no self edges, no duplicate ordered pairs, no cycles; catalog KC declaration order must be a valid topological order. Hard edges gate adaptive eligibility; soft edges are informational only.
- **Legacy preservation mapping:** `EXISTING_KC_MAPPING` records action (`REUSE`, `EXPAND`), placement and notes for all 10 legacy KCs; legacy keys, names, difficulty, minutes, first objective and all 9 legacy edges are preserved verbatim. Total 61 KCs: 8 REUSE, 2 EXPAND (`REC`, `MEMO`), 51 ADD.
- **Scopes:** `fundamentals` = 57 KCs (13 modules, 30 topics, 53 subtopics, 90 edges, 1,765 min); `interview_ready` = 61 KCs (13 modules, 31 topics, 56 subtopics, 99 edges, 1,935 min). Interview-only KCs in this release: `TREE_LCA`, `DIJK`, `GRAPH_MST`, `DP`.
- **Persistence:** hierarchy and edges are stored in `curriculum_modules`, `curriculum_topics`, `curriculum_subtopics`, `curriculum_prerequisites`; canonical KC metadata lives on `concepts` rows with `is_canonical = true`. See `docs/curriculum/DATABASE_AND_MIGRATIONS.md`.
