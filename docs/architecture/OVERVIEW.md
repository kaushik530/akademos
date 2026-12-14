# Akademos — Architecture Overview (Current MVP)

## Logical components
- **Frontend:** existing React + TypeScript + Vite application (`frontend/`, untouched on Day 1 and Day 2).
- **API/backend:** Python + FastAPI (`backend/app/main.py`).
- **Persistence:** SQLAlchemy + **PostgreSQL 16** via Psycopg 3 (`backend/app/database.py`, configured by `DATABASE_URL`). Day 2 supersedes the Day 1 SQLite default; SQLite is rejected at configuration time.
- **Content:** version-controlled JSON under `backend/content/` (`graph.json`, `questions/{recursion,memoization,arrays,stack_queue}.json`), loaded and validated by `backend/app/content/` (`graph.py`, `questions.py`).
- **Graph validation:** Standard-library DFS directed-cycle detection inside `backend/app/content/graph.py` (NetworkX is not required and was not added as a dependency).
- **Learner model:** pure BKT functions (`backend/app/algorithms/bkt.py`) and explicit plain-language labels (`backend/app/algorithms/labels.py`). Persisted evidence lives in `bkt_state` and `bkt_trace`.
- **Authentication:** Argon2 password hashing via `pwdlib[argon2]` and signed HS256 JWT access tokens via PyJWT (`backend/app/services/auth_service.py`, `backend/app/api/auth.py`).
- **Assessment APIs:** authenticated next-question retrieval and server-side answer submission (`backend/app/api/assessments.py`, `backend/app/services/assessment_service.py`).
- **Pre-existing modules preserved from `title`:** the legacy learner/roadmap/resource models, routers, services, schemas, and repeated `alembic/` directory remain in the repository. Day 2 does not build on their diagnosis/recommendation behavior.
- **LLM:** optional content drafting only; it must never determine correctness, BKT, diagnosis, or recommendation ranking.

## Actual Repository Path Mapping

| Component | Repository Path |
|---|---|
| App entrypoint, `/health`, startup lifespan | `backend/app/main.py` |
| Environment-backed settings | `backend/app/config.py` |
| DB engine, `SessionLocal`, `Base`, `get_db`, `init_db` | `backend/app/database.py` |
| Pure BKT parameters & update | `backend/app/algorithms/bkt.py` |
| Plain-language mastery labels | `backend/app/algorithms/labels.py` |
| Users model | `backend/app/models/user.py` |
| Responses model | `backend/app/models/response.py` |
| BKT state & trace models | `backend/app/models/bkt.py` |
| Authentication router & bearer dependency | `backend/app/api/auth.py` |
| Assessment router | `backend/app/api/assessments.py` |
| Assessment grading, selection, BKT transaction | `backend/app/services/assessment_service.py` |
| Public assessment schemas | `backend/app/schemas/assessment.py` |
| Canonical graph JSON | `backend/content/graph.json` |
| Graph loader & DFS cycle validator | `backend/app/content/graph.py` |
| Question JSON bank (20 items: `REC`, `MEMO`, `ARR`, `STKQ`) | `backend/content/questions/` |
| Question loader & validator | `backend/app/content/questions.py` |
| PostgreSQL integration tests | `backend/tests/` and `backend/tests/conftest.py` |

## Persistence model (Day 2)

| Table | Purpose | Key constraints |
|---|---|---|
| `users` | Learner account | unique `email`; Argon2 `password_hash`; timezone-aware `created_at` |
| `responses` | One accepted answer | unique `(user_id, request_id)` for idempotency; unique `(user_id, question_id)` so a question is answered once; FK to `users` |
| `bkt_state` | One current state per learner/KC | unique `(user_id, kc_id)`; probability/count checks; FK to `users` |
| `bkt_trace` | One immutable evidence record per response | unique `response_id`; FK to `responses` and `users`; prior/updated probability, label, parameter version |

All learner-owned rows cascade on user deletion. Probability and answer-count checks
are enforced in PostgreSQL. Raw probabilities are internal evidence and are not
part of learner-facing API contracts.

## Authentication and assessment flow

1. `POST /api/auth/signup` normalizes the email, hashes the password with Argon2,
   and returns a signed access token.
2. `POST /api/auth/login` verifies the Argon2 hash and returns a token.
3. Protected endpoints read the token with `HTTPBearer(auto_error=False)` and
   resolve the learner only from the verified `sub` claim. Missing, invalid,
   expired, or tampered tokens return HTTP 401.
4. `GET /api/assessments` selects the lexicographically first validated question
   the learner has not answered. The public serializer excludes answer keys,
   accepted variants, explanations, and misconception metadata.
5. `POST /api/assessments/submit` grades on the server, loads/locks the learner's
   primary-KC BKT state, calls the unchanged Day 1 `update_bkt`, applies the Day 1
   label function, and writes the response, state, and trace in one transaction.
6. Identical request-ID retries return the stored result. Changed payloads with the
   same request ID, and new request IDs for an answered question, return HTTP 409.

## Dependency direction
Presentation/API and persistence layers may call domain services. Domain engine
modules (`backend/app/algorithms/bkt.py`, `backend/app/algorithms/labels.py`) and
content validators (`backend/app/content/`) must not import API routers, database
sessions, frontend code, or LLM clients. Content loaders validate static content
before it is used by the engine.

## Day 2 implementation boundary
Day 2 adds PostgreSQL accounts, authentication, assessment retrieval/submission,
server-side grading, BKT evidence persistence, idempotency, and 10 additional
Arrays/Stack-and-Queue questions. It deliberately does **not** implement backward
diagnosis, root-gap probing, recommendation ranking, roadmap generation, lessons,
LLM grading, resource events, or frontend rewiring.

## Schema creation and migrations
For this MVP, FastAPI's startup lifespan calls `app.database.init_db()`, which uses
the existing SQLAlchemy `Base.metadata.create_all` mechanism. The pre-existing
Alembic directory is retained but no new revision was introduced in Day 2. See
`docs/architecture/adr/ADR-0003-postgres-auth-assessment.md` for the rationale and
the known limitation.
