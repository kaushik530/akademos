# Day 2 Requirements — PostgreSQL Persistence, Authentication, and Assessment APIs

## Objective

Build on the Day 1 checkpoint without replacing it. Day 2 adds PostgreSQL-backed
learner accounts, authenticated assessment retrieval/submission, server-side
grading, BKT evidence persistence, idempotency, and 10 additional questions for
Arrays and Stack-and-Queue.

## Preconditions

- Base branch: `feat/day01-foundation`.
- Work branch: `feat/day02-auth-assessment`.
- PostgreSQL 16 at `127.0.0.1:5433` with a non-superuser application role
  (`akademos_app`), development database `akademos`, and test database
  `akademos_test`.
- The real `backend/.env` is local-only; `.env.example` contains placeholders.
- Day 1 BKT and label mathematics are reused unchanged.

## Database and configuration

- PostgreSQL via SQLAlchemy and the existing Psycopg 3 driver is the only active
  backend. Do not fall back to SQLite.
- Read `DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET_KEY`, and
  `ACCESS_TOKEN_EXPIRE_MINUTES` from the environment/local `.env`.
- Tests must use `TEST_DATABASE_URL` and refuse to run against the development
  database.

## Data models

1. `users`: primary key, unique normalized email/login identifier, password hash,
   created timestamp.
2. `responses`: primary key, user FK, question ID, primary KC, tagged KCs,
   submitted answer, correctness, request ID, submission timestamp; unique
   `(user_id, request_id)` and protection against answering one question twice.
3. `bkt_state`: primary key, user FK, KC ID, current probability, total/correct/
   wrong counts, parameter version, updated timestamp; unique `(user_id, kc_id)`.
4. `bkt_trace`: primary key, response FK, user ID, primary KC, probability before,
   probability after, label after, timestamp, parameter version; at most one trace
   per accepted response.

Use timezone-aware timestamps, foreign keys, indexes, range checks, and
transactional writes.

## Authentication

- `POST /api/auth/signup` and `POST /api/auth/login` keep the existing frontend
  request/response contract (`name`, `email`, `password`; `access_token`,
  `token_type`, `user`).
- Argon2 password hashing via `pwdlib[argon2]`; never store or return plaintext.
- Signed JWT access tokens with an explicit HS256 allowlist, `sub`, `exp`, an
  environment-provided secret, and a configurable expiry (default 60 minutes).
- Protected endpoints use the verified token; no learner ID is accepted from the
  client. Missing/invalid/expired credentials return HTTP 401.

## Assessment API

- `GET /api/assessments` returns the authenticated learner's next unseen question
  in deterministic order, or an explicit completion response.
- The public question serializer must never expose the correct answer, accepted
  typed answers, answer-key metadata, grading configuration, or pre-submission
  explanation.
- `POST /api/assessments/submit` validates the learner, question, format, and
  request ID; grades on the server; and returns correctness, explanation, the
  updated mastery label, and whether another question is available.
- MCQ grading compares option IDs. Typed grading uses deterministic whitespace/
  case normalization plus explicit accepted variants; no fuzzy or LLM matching.

## BKT integration

- Reuse `backend/app/algorithms/bkt.py` and `labels.py`.
- Only the primary KC receives the BKT update. Tagged KCs remain metadata.
- Record prior probability, updated probability, label, counts, and parameter
  version. Persist response, state, and trace atomically.
- Do not return raw probabilities in ordinary learner-facing responses.

## Idempotency

- Enforce `(user_id, request_id)` uniqueness.
- Identical retry returns the stored result without a second BKT update.
- Same request ID with a different question/answer returns HTTP 409.
- A different request ID cannot answer an already answered question.

## Content

Add exactly 10 questions under `backend/content/questions/`:
- 5 Arrays (`ARR`), 5 Stack-and-Queue (`STKQ`).
- Per KC: 2 diagnostic, 1 guided, 2 reassessment.
- At least 5 of the new 10 are typed-answer items.
- Preserve the existing 10 Recursion/Memoization questions and the 10-KC/9-edge
  graph. All 20 questions must validate. Review status remains honestly
  `author_checked_pending_peer_review`.

## Testing and documentation

- Real PostgreSQL integration tests for auth, assessment retrieval/submission,
  BKT integration, idempotency, persistence, and transaction rollback.
- Verify FastAPI startup and the full learner HTTP flow.
- Document the API/Postman flow, database model, auth/token configuration,
  idempotency behavior, test database setup, actual results, and limitations.
- Do not modify the React frontend or implement diagnosis/recommendation/roadmap/
  lesson/LLM functionality.
