# Day 6 — Acceptance Criteria

- [x] Exactly 8 new questions exist (`DP`, `DIJK`, `GRAPH`, `HEAP` × 2 diagnostics each).
- [x] All question IDs are unique; every question validates against the existing loader/schema.
- [x] Primary KC assignments match the new IDs; typed/MCQ answer keys are valid and unambiguous.
- [x] New questions are discoverable through assessment retrieval; answer keys/explanation/misconception metadata are not exposed before submission.
- [x] Correct and incorrect grading works for all 8; responses persist; only primary KC receives BKT state (tagged KCs do not).
- [x] Existing 20 questions and their allocation remain unaffected.
- [x] Curriculum ordering places prerequisites before dependent targets in the full 28-question sequence.
- [x] `fundamentals` retrieval is exactly the 24 foundational items and never automatically serves DP/DIJK; completes at 24.
- [x] `interview_ready` and unset preferences receive all 28 items in curriculum order.
- [x] Diagnosis recommends unanswered GRAPH/HEAP diagnostic probes for DIJK when missing, respects budgets (≤2/KC, ≤4/run), and never re-probes answered items.
- [x] Missing TREE (and BIGO) coverage is reported as `missing_evidence`/`bank_missing`; soft TREE cannot block DIJK diagnosis as a confirmed weakness.
- [x] No BKT parameter/label changes, no diagnosis algorithm changes, no new tables, no new API, no frontend refactor; full backend suite passes.
