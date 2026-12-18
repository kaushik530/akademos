# Day 1 Requirements — Backend, Graph, BKT, Initial Questions

## Objective
Establish a small, testable backend foundation; create and validate the DSA prerequisite graph; implement the BKT update and four learner labels; and author the first 10 question records for Recursion and Memoization.

## Backend foundation
- Use the existing Python/FastAPI project structure if present; otherwise create a minimal one.
- Use SQLAlchemy and SQLite for the MVP. Make the database URL configurable from one environment-backed setting.
- Ensure the FastAPI application imports and can start under Uvicorn.
- Add only a minimal health endpoint if needed for smoke testing.
- Create engine/session/Base wiring only. Do not add learner tables, authentication, answer persistence, or assessment API workflows on Day 1.
- Tests must not depend on a developer's persistent SQLite database.

## Approved knowledge components

| ID | Knowledge Component |
|---|---|
| `ARR` | Arrays |
| `BIGO` | Big-O / Time Complexity |
| `REC` | Recursion |
| `STKQ` | Stack and Queue |
| `TREE` | Trees |
| `HEAP` | Heaps |
| `GRAPH` | Graphs / BFS and DFS |
| `MEMO` | Memoization |
| `DP` | Dynamic Programming (coin change target) |
| `DIJK` | Dijkstra's Algorithm |

## Approved prerequisite edges
`A -> B` means A is a prerequisite of B. Do not add any other edges on Day 1.

| From | To | Type |
|---|---|---|
| `REC` | `TREE` | `hard` |
| `REC` | `MEMO` | `hard` |
| `MEMO` | `DP` | `hard` |
| `ARR` | `DP` | `hard` |
| `ARR` | `HEAP` | `hard` |
| `STKQ` | `GRAPH` | `hard` |
| `GRAPH` | `DIJK` | `hard` |
| `HEAP` | `DIJK` | `hard` |
| `TREE` | `HEAP` | `soft` |

There are exactly 10 KCs and 9 listed edges. `BIGO` is intentionally unconnected in this initial graph; do not add speculative edges.

Each KC requires stable ID, name, concept/area, author-estimated difficulty, estimated minutes, and a measurable learning objective. Each edge requires `from`, `to`, `type`, `rationale`, `source`, and `review` metadata. Author-created edges must be marked as such and pending external review.

## Graph validation
Reject duplicate/missing IDs, unknown endpoints, unsupported edge types, self-edges, duplicate edges, and directed cycles. The approved graph must load. A deliberately cyclic graph must fail with a clear error.

## BKT assumptions

| Parameter | Value | Meaning |
|---|---:|---|
| `P(L0)` | `0.40` | Initial probability of knowing the KC |
| `P(T)` | `0.15` | Learning transition |
| `P(S)` | `0.10` | Slip probability |
| `P(G)` for four-option MCQ | `0.25` | Guess probability |
| `P(G)` for typed answer | `0.05` | Assumed guess probability |

These values are assumptions, not parameters fitted from DSA learner data. Store them in one configuration/parameter object. Do not introduce alternative parameter sets on Day 1.

For a correct answer:
`posterior = prior * (1 - S) / (prior * (1 - S) + (1 - prior) * G)`

For an incorrect answer:
`posterior = prior * S / (prior * S + (1 - prior) * (1 - G))`

Then apply learning:
`updated = posterior + (1 - posterior) * T`

The observation posterior must be calculated before the learning transition.

## Learner labels
- `no_evidence`: fewer than 2 answers, regardless of the current prior/probability.
- `needs_practice`: at least 2 answers and `p < 0.30`.
- `unclear`: at least 2 answers and `0.30 <= p <= 0.70`.
- `looks_solid`: at least 2 answers and `p > 0.70`.

Keep machine values separate from display labels. Never show an unseen KC as 40% mastery.

## Initial question records
Create five questions for `REC` and five for `MEMO`. For each KC:
- 2 diagnostic.
- 1 guided-practice item with a full explanation.
- 2 reassessment.

Use a mix of typed answers and four-option MCQs. At least 5 of the 10 must be typed-answer items; aim for 6 where it does not reduce quality. Reassessment questions must be genuinely fresh. Include primary KC, secondary/tagged KCs, kind, format, author-estimated difficulty, stem, MCQ options/distractor misconception tags if applicable, backend-only answer key, explanation, author, and review status.

One question has one primary KC. Secondary KCs are diagnostic hints only. Do not update multiple KCs from a normal question.

Because peer review has not yet occurred, do not invent a reviewer. Record the author and mark review status honestly (for example, `author_checked_pending_peer_review`).

## Content validation
Reject unknown primary/secondary KC IDs, duplicate question IDs, unsupported kind/format, malformed typed answers, and MCQs that do not have exactly four uniquely identified options or whose answer key does not match an option.

## Implementation status (2026-12-12)

Day 1 is implemented and verified. See:

- Backend/database: `backend/app/main.py`, `backend/app/database.py`
- Graph loader and DFS validator: `backend/app/content/graph.py`, `backend/content/graph.json`
- BKT and labels: `backend/app/algorithms/bkt.py`, `backend/app/algorithms/labels.py`
- Question loader and bank: `backend/app/content/questions.py`, `backend/content/questions/`
- Tests: `backend/tests/`
- Acceptance evidence: `docs/requirements/day-01/acceptance-criteria.md`
- Session log: `docs/development/DAILY_LOG.md`

The assumed BKT parameters remain uncalibrated against real DSA learner data, and all questions remain author-checked pending independent peer review.
