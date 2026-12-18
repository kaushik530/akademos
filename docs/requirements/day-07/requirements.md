# Day 7 — Diagnosis API: Requirements and Results

## Goal
Expose the existing Day 5 prerequisite-aware diagnosis service through an
authenticated, read-only FastAPI endpoint so a future frontend can consume a
stable backend contract without changing diagnosis, BKT, or grading behavior.

## Endpoint
`GET /api/diagnosis/{target_kc}` (for example `GET /api/diagnosis/DIJK`)

- Requires a valid bearer JWT through the existing `get_current_user`
  dependency. Missing, malformed, invalid, or expired tokens return HTTP 401
  with `WWW-Authenticate: Bearer`, matching existing protected endpoints.
- The learner is identified only from the verified JWT `sub` claim. Supplying
  `user_id` in the query string or `X-Student-ID` cannot select another learner.
- `target_kc` is validated against `load_graph().kc_ids` using an exact,
  case-sensitive match. Unknown or wrongly cased identifiers return HTTP 404.
- `fundamentals` learners requesting `DP` or `DIJK` receive HTTP 403 because
  those targets are outside their selected curriculum. Foundational targets and
  unset / `interview_ready` preferences are allowed.
- Diagnosing a target with no evidence, insufficient evidence, or no question
  coverage returns HTTP 200 with the algorithm's honest result; these are not
  API errors.
- The endpoint is read-only: it does not insert responses, change BKT state or
  traces, consume probes, mark questions answered, or modify preferences.

## Response schema
`DiagnosisResponse` (`backend/app/schemas/diagnosis.py`):

- `target_kc`: requested KC.
- `outcome`: one of `no_struggle`, `insufficient_evidence`,
  `root_gap_confirmed`, `suspected_root`, `target_itself`.
- `primary_root_kc`: deepest confirmed hard prerequisite, suspected
  prerequisite, or null.
- `target_evidence`: `label`, `total_answers`, `correct_answers`,
  `wrong_answers`, or null when no BKT state exists. Raw probabilities are
  never exposed.
- `findings`: prerequisite KC, gap `state` (`suspected`, `confirmed`,
  `rejected`, `inconclusive`), `distance`, `is_soft_path`, `path`, reason codes,
  and answer counts. This mirrors what the algorithm calculates; no per-finding
  edge type is invented.
- `recommended_probes`: unanswered diagnostic questions serialized with the
  existing `to_public_question` helper (`PublicQuestion`), so answer keys,
  accepted variants, explanations, misconception metadata, and review/author
  metadata are excluded.
- `further_investigation_possible`: true when at least one probe is recommended.
- `reasons`: top-level algorithm reason codes.

Example (`GET /api/diagnosis/DP` for a learner with no evidence):

```json
{
  "target_kc": "DP",
  "outcome": "insufficient_evidence",
  "primary_root_kc": null,
  "target_evidence": null,
  "findings": [],
  "recommended_probes": [],
  "further_investigation_possible": false,
  "reasons": ["missing_evidence"]
}
```

## Integration and preserved boundaries
- The API calls `get_diagnosis_response` in
  `backend/app/services/diagnosis_service.py`, a thin adapter around the
  Day 5 `diagnose_learner` path and pure `diagnose()` algorithm (including the
  follow-up target-evidence classification fix).
- A wrong `DIJK` answer yields `insufficient_evidence` with inconclusive
  `GRAPH`/`HEAP` findings and public GRAPH/HEAP probes; confirmed HEAP evidence
  yields `root_gap_confirmed` with `primary_root_kc: "HEAP"`.
- Missing `TREE` coverage is reported as `bank_missing` and never produces
  probes or a fabricated weakness.
- The endpoint appears in FastAPI's OpenAPI document/Swagger UI at `/docs`
  (manual browser walkthrough is noted below).
- BKT parameters, update logic, labels, grading, idempotency, database schema,
  and frontend code are unchanged. The Day 5 diagnosis algorithm changed only
  for the target-evidence classification bug fix described below.

## Known limitations / observations
- **Target-evidence bug fix applied:** the original Day 5 target check used
  `last_correct` for `no_evidence` and `unclear` targets. One correct `DIJK` or
  `DP` answer returned `no_struggle`, and a one-correct/one-wrong `unclear`
  target also returned `no_struggle` when the latest answer was correct. The
  algorithm now classifies target evidence from overall label/counts via
  `classify_gap_state`: rejected (`looks_solid` with no conflict) →
  `no_struggle`; confirmed/suspected (`needs_practice`, single wrong, unclear
  with wrong majority) → prerequisite investigation; inconclusive (single
  correct/`no_evidence`, one-correct/one-wrong `unclear`, conflicting
  `looks_solid`) → `insufficient_evidence` with classification reasons.
  Explicit `target_struggle=True/False` still overrides derived status. BKT
  parameters, update logic and mastery labels are unchanged.
- `TREE` and `BIGO` still have no questions; `DP`, `DIJK`, `GRAPH`, and `HEAP`
  have diagnostic questions only.
- A browser walkthrough of `/docs` was not performed in this environment; an
  automated test verifies the OpenAPI path and documented 200/401/403/404
  responses.
- Pre-existing `frontend/node_modules/.vite/` working-tree changes were left
  untouched and unstaged.

## Test results
- Focused Day-7 API tests:
  `backend/.venv/bin/python -m pytest backend/tests/test_diagnosis_api.py -q`
  → **29 passed**.
- Focused diagnosis/API/service/question-bank regression set:
  `backend/.venv/bin/python -m pytest backend/tests/test_diagnosis.py backend/tests/test_diagnosis_service.py backend/tests/test_diagnosis_api.py backend/tests/test_question_bank_day06.py -q`
  → **70 passed**.
- Full backend suite:
  `backend/.venv/bin/python -m pytest backend/tests/ -q`
  → **165 passed, 1 warning** (Starlette/FastAPI `TestClient` deprecation
  warning about `httpx`; no failures).
