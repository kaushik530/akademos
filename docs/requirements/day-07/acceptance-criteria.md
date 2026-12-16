# Day 7 — Acceptance Criteria

- [x] `GET /api/diagnosis/{target_kc}` is mounted under `/api` and documented in OpenAPI/Swagger.
- [x] Valid JWT returns diagnosis; missing, invalid, and expired tokens return HTTP 401 with `WWW-Authenticate: Bearer`.
- [x] Learner identity comes only from the verified JWT; query `user_id` and legacy `X-Student-ID` cannot override it.
- [x] Two authenticated learners with different histories receive isolated diagnosis results.
- [x] Valid graph KCs return HTTP 200; unknown or wrongly cased KCs return HTTP 404.
- [x] Missing target evidence returns HTTP 200 `insufficient_evidence` (not an error).
- [x] Outcomes covered by tests: `no_struggle` (two correct target answers / `looks_solid`), `insufficient_evidence` (missing, single correct, conflicting unclear), `root_gap_confirmed` (HEAP), `suspected_root` (HEAP), `needs_practice` triggering investigation, rejected prerequisites / `target_itself`, and soft-path/missing-bank handling.
- [x] Target evidence uses overall label/counts/conflicts (not latest answer): one correct/`no_evidence` → `insufficient_evidence`; one-correct/one-wrong `unclear` → `insufficient_evidence`; two incorrect/`needs_practice` → prerequisite investigation; `looks_solid` → `no_struggle`; conflicting `looks_solid` stays inconclusive; explicit `target_struggle=True/False` still overrides.
- [x] Learning-track compatibility: `fundamentals` + DP/DIJK target returns HTTP 403; foundational targets still return 200; unset and `interview_ready` preferences allow DP/DIJK.
- [x] Recommended probes reuse the existing public question serializer and never leak answer keys, accepted variants, explanations, misconceptions, or review/author metadata.
- [x] GRAPH and HEAP probes are returned; answered probes are excluded; limits (≤2 per KC, ≤4 per run) are preserved; TREE has no probes and reports `bank_missing`.
- [x] Calling the GET endpoint does not create responses, alter BKT state or traces, or change learner preferences; repeated calls return equivalent results.
- [x] Full backend suite passes: **155 passed** (`backend/.venv/bin/python -m pytest backend/tests/ -q`).
- [x] No changes to BKT parameters/update logic/labels, grading, idempotency, database tables, legacy routes, or frontend; only the documented Day 5 target-evidence classification bug was fixed. No automatic commit.
