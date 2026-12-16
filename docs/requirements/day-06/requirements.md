# Day 6 — Diagnostic Question Bank: Requirements and Results

## Goal
Extend the validated DSA question bank with the minimum coverage needed to
demonstrate prerequisite-aware diagnosis for DP and Dijkstra's Algorithm, and
make retrieval order/track scope sensible for learners.

## Added questions (8, diagnostic only)

| ID | Primary KC | Format | Purpose | Tagged KCs |
|---|---|---|---|---|
| `DP-DIAG-01` | DP | typed | Coin-change `dp[6]` table value with coins `[1,3,4]`, `dp[0]=0`, `dp[x]=1+min(dp[x-c])`; tests state/transition/base-case computation | ARR |
| `DP-DIAG-02` | DP | MCQ | Recognising optimal substructure + overlapping subproblems as DP preconditions; distractors target greedy/disjoint and data-structure confusions | MEMO |
| `DIJK-DIAG-01` | DIJK | typed | Shortest-path distance on a small directed weighted graph; tests relaxation and extraction order | GRAPH |
| `DIJK-DIAG-02` | DIJK | MCQ | Why Dijkstra requires non-negative edge weights; distractors target direction/storage/BFS confusions | — |
| `GRAPH-DIAG-01` | GRAPH | typed | BFS layer distance from `A` to `F` on an explicit undirected adjacency list (answer `3`) | STKQ |
| `GRAPH-DIAG-02` | GRAPH | MCQ | Why BFS requires a visited set with adjacency lists; distractors target distance-table/sorting/directed-only confusions | STKQ |
| `HEAP-DIAG-01` | HEAP | typed | Min-heap sift-up trace after inserting `3` into `[2,5,7,10,8,9]`; value at index 2 is `3` | ARR |
| `HEAP-DIAG-02` | HEAP | MCQ | Min-heap frontier extraction of the smallest tentative-distance vertex in Dijkstra | DIJK |

All are `kind="diagnostic"`, `reviewed_by=null`,
`review_status="author_checked_pending_peer_review"`, `author="akademos_team"`,
`difficulty_basis="author_estimate"`. No peer review is claimed.

## Coverage after Day 6
- 28 questions total across 8 of 10 KCs: original 20 (ARR, REC, STKQ, MEMO ×5) plus 8.
- `DP`, `DIJK`, `GRAPH`, `HEAP`: 2 diagnostic items each, no guided/reassessment items.
- `BIGO` and `TREE`: still **zero questions**. TREE is a soft prerequisite on
  `TREE → HEAP → DIJK`; diagnosis reports `bank_missing` for it rather than
  inventing weakness. BIGO is isolated and not needed for either target path.

## Assessment ordering and track scope
- Current ordering before Day 6 was pure ID sort; adding new IDs would have put
  DIJK/DP immediately after Arrays. Now ordered by canonical KC order from
  `content/graph.json` (already topological) then question ID.
- `fundamentals` excludes DP/DIJK items (24 items across foundational KCs);
  `interview_ready` and unset preferences receive all 28. Applies to both
  `GET /api/assessments` and post-submit next-question resolution.

## Known limitations
- No guided/reassessment content for the four new KCs; after both diagnostics
  are answered, diagnosis reports `all_probes_answered` honestly.
- Ten-KC completion is still impossible (BIGO/TREE empty; DP/DIJK diagnostic-only).
- All new questions are author-checked only, pending independent peer review.

## Test results
- `tests/test_questions.py` + `tests/test_question_bank_day06.py` + existing
  suite: **128 passed** (`backend/.venv/bin/python -m pytest tests/ -q`).
