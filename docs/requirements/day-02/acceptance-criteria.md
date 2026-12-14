# Day 2 Acceptance Criteria

## Branch and scope

- [x] Day 1 branch remains unchanged at its checkpoint commit.
- [x] Day 2 work exists on `feat/day02-auth-assessment`.
- [x] PostgreSQL is the only active database backend; SQLite is rejected.
- [x] No React/frontend modification and no Day 3+ diagnosis/recommendation/
  roadmap/lesson/LLM functionality was introduced.

## Authentication

- [x] `POST /api/auth/signup` creates a learner.
- [x] Duplicate email (case-insensitive) returns HTTP 409.
- [x] Passwords are stored as Argon2 hashes, never plaintext.
- [x] `POST /api/auth/login` returns a token for correct credentials.
- [x] Incorrect password returns HTTP 401.
- [x] Missing, malformed, and expired tokens return HTTP 401.
- [x] Protected endpoints derive the learner only from the verified token.
- [x] One learner cannot read or advance another learner's assessment history.

## Assessment retrieval

- [x] Authenticated learner receives an unseen question.
- [x] Selection is deterministic and excludes previously answered questions.
- [x] Unauthenticated requests are rejected with HTTP 401.
- [x] Answer keys, accepted variants, explanations, and misconception metadata are
  absent from GET responses.
- [x] When the learner has answered everything, the endpoint returns
  `200 {"done": true, "question": null}`.

## Submission and grading

- [x] Correct MCQ answers are graded correctly on the server.
- [x] Wrong MCQ answers are graded correctly on the server.
- [x] Typed answers use deterministic whitespace/case normalization and explicit
  accepted variants.
- [x] Invalid question IDs are rejected.
- [x] Invalid MCQ option IDs are rejected.
- [x] Explanation is available only after submission.
- [x] A client-supplied correctness value is never trusted.

## BKT integration and persistence

- [x] Correct and incorrect answers update the primary KC using the real Day 1
  `update_bkt` function.
- [x] Typed answers use the typed guess parameter.
- [x] Secondary tagged KCs are not updated.
- [x] BKT state is saved in PostgreSQL.
- [x] BKT traces are saved in PostgreSQL.
- [x] Responses are saved in PostgreSQL.
- [x] Labels match the Day 1 label function.
- [x] Raw probabilities are absent from learner-facing responses.
- [x] Response, state, and trace persist across a fresh session/engine.
- [x] A simulated trace-insertion failure rolls back the response and BKT state.

## Idempotency

- [x] First submission is stored.
- [x] Identical retry with the same request ID does not add a response or update
  BKT again.
- [x] Changed payload with the same request ID returns HTTP 409.
- [x] Two different request IDs cannot answer an already completed question twice.
- [x] Database uniqueness constraints protect the same rules under races.

## Content

- [x] Exactly 20 questions load: 5 REC, 5 MEMO, 5 ARR, 5 STKQ.
- [x] Each KC has 2 diagnostic, 1 guided, and 2 reassessment items.
- [x] At least 5 of the new 10 questions are typed-answer items.
- [x] The 10-KC graph and its 9 prerequisite edges are unchanged.
- [x] All answer keys were manually sanity-checked.
- [x] Review status remains `author_checked_pending_peer_review`; no reviewer was
  invented.

## Runtime and documentation

- [x] The complete test suite passes against PostgreSQL.
- [x] FastAPI starts successfully and `/health` returns 200.
- [x] The full learner flow works through live HTTP requests.
- [x] Postman/API instructions are documented in
  `docs/testing/day-02-postman.md`.
- [x] Database/auth/BKT/idempotency decisions and limitations are documented.

## Verification record (2026-12-13)

From the repository root:

```bash
backend/.venv/bin/pytest -q backend/tests
# 51 passed, 1 warning
```

Live Uvicorn smoke test (`127.0.0.1:8123`):

```text
live flow: health, signup, duplicate=409, login, invalid_token=401, submit,
idempotent retry, duplicate answer=409
questions submitted to completion: 20 of 20
persisted rows before cleanup (responses, bkt_state, bkt_trace): (20, 4, 20)
persisted rows after cleanup: (0, 0, 0)
```

Database verification:

```text
current user/db: ('akademos_app', 'akademos')  # non-superuser application role
tables: users, responses, bkt_state, bkt_trace (plus pre-existing legacy tables)
timestamp columns: timestamp with time zone
row counts after smoke cleanup: users=0, responses=0, bkt_state=0, bkt_trace=0
```

The test database is `akademos_test`; `backend/tests/conftest.py` refuses to run
if `TEST_DATABASE_URL` is missing, is not PostgreSQL, or names the development
database. No credentials are recorded in this document.
