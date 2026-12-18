# ADR-0003: PostgreSQL Persistence, Token Authentication, and Assessment Evidence

- **Status:** Accepted for Day 2
- **Date:** 2026-12-13
- **Supersedes for Day 2:** the SQLite database decision in ADR-0001

## Context

Day 1 established the FastAPI application, the validated 10-KC prerequisite graph,
the pure BKT update/label functions, and 10 Recursion/Memoization questions. Day 2
must let a learner sign up, authenticate, receive an unseen question, submit an
answer, receive server-side grading, and persist the response plus BKT evidence in
PostgreSQL across an application restart.

The local PostgreSQL 16 cluster runs at `127.0.0.1:5433`. The application role is
the non-superuser `akademos_app`; the development database is `akademos` and the
isolated test database is `akademos_test`. Both use the Psycopg 3 driver.

## Decisions

### Database and configuration

- `DATABASE_URL` and `TEST_DATABASE_URL` must use
  `postgresql+psycopg://`. There is no SQLite fallback; a missing or malformed URL
  is a configuration error.
- Configuration lives in `backend/app/config.py` and loads `backend/.env`
  explicitly without overriding process environment variables. Tests set
  `DATABASE_URL` to `TEST_DATABASE_URL` before importing application modules.
- The test harness refuses to run if `TEST_DATABASE_URL` names the development
  database or is not PostgreSQL.
- Tables are created through the existing `Base.metadata.create_all` mechanism at
  FastAPI startup (`app.database.init_db`). The pre-existing Alembic directory is
  retained and untouched. A new migration revision was deliberately not added for
  this MVP milestone; this is a known limitation for a future deployment-oriented
  milestone.

### Data model

- `users`: unique normalized email, Argon2 password hash, timezone-aware creation
  timestamp. Password hashes are never serialized.
- `responses`: one accepted answer, with `user_id`, question ID, primary KC,
  tagged KCs, submitted answer, correctness, request ID, and timestamp.
  Uniqueness is enforced on `(user_id, request_id)` for idempotency and on
  `(user_id, question_id)` so two different request IDs cannot answer one question
  twice.
- `bkt_state`: one row per `(user_id, kc_id)` with the current probability, answer
  counts, parameter version, and timezone-aware update timestamp.
- `bkt_trace`: immutable per-response evidence with prior/updated probability,
  label after the answer, parameter version, and timestamp. One trace per response
  is enforced by a unique constraint.
- All learner-owned rows cascade from `users` on delete. Common lookup paths have
  indexes, and probability/count range checks are enforced by the database.

### Authentication

- Passwords are hashed with `pwdlib[argon2]` (Argon2id). Plaintext passwords are
  never stored or logged.
- Access tokens are signed with PyJWT using HS256 and a secret from
  `JWT_SECRET_KEY`. Tokens require `sub` and `exp`; the algorithm allowlist is
  exactly `["HS256"]`.
- `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to 60. `JWT_EXPIRE_MINUTES` is accepted
  as a legacy fallback for the local environment.
- `HTTPBearer(auto_error=False)` plus a shared `get_current_user` dependency
  returns HTTP 401 for missing, malformed, expired, or tampered tokens.
- Protected endpoints derive the learner only from the verified token. No learner
  ID is accepted from the request path or body.

### Assessment contract

- `GET /api/assessments` returns the first unseen question in deterministic
  question-ID order, or `200 {"done": true, "question": null}` when exhausted.
- A separate public serializer returns only ID, primary/tagged KCs, kind, format,
  stem, and option IDs/text. Answer keys, accepted variants, explanations, and
  misconception metadata are never serialized before submission.
- `POST /api/assessments/submit` grades on the server. MCQ grading requires a valid
  option ID. Typed grading uses deterministic whitespace collapsing and
  case-folding against the expected answer plus explicit accepted variants; there
  is no fuzzy matching or LLM grading.
- Only the question's primary KC receives a BKT update. Tagged KCs are stored as
  assessment metadata and are never propagated automatically.

### BKT integration and idempotency

- The existing Day 1 `update_bkt` and `classify_kc_label` functions are reused
  unchanged. Parameters remain `P(L0)=0.40`, `P(T)=0.15`, `P(S)=0.10`,
  `P(G)=0.25` MCQ, `P(G)=0.05` typed, with observation before learning.
- The response insert, BKT state update, and trace insert happen in one database
  transaction. Any failure rolls back all three.
- The `(user_id, request_id)` unique constraint is the idempotency authority.
  Identical retries return the stored result without a second BKT update; changed
  payloads with the same request ID return HTTP 409. Database uniqueness races are
  resolved by re-reading the winning row after rollback.

## Consequences

- PostgreSQL is now the only supported backend; Day 1 SQLite commands are
  historical.
- `backend/.env` must stay out of version control. It was tracked before Day 2;
  the Day 2 branch removes it from the index and ships placeholders only in
  `.env.example`. Earlier values remain in Git history and should be rotated.
- Startup schema creation is acceptable for the MVP but not a production
  migration strategy. A future milestone should add reviewed Alembic revisions.
- Raw BKT probabilities are internal evidence. Learner-facing responses expose
  only the Day 1 machine label (`no_evidence`, `needs_practice`, `unclear`,
  `looks_solid`); an explicit inspector/debug view is still outstanding.
- No refresh tokens, password reset, email verification, social login, roles, or
  permissions were added.
