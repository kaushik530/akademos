# Akademos Daily Development Log

Append one dated entry per work session. Record only verified facts.

## Template

### YYYY-MM-DD — Day N
- **Completed:**
- **Tests/commands run:**
- **Results:**
- **Blocked / not done:**
- **Known issues left open:**
- **Next session:**

### 2026-12-12 — Day 1
- **Completed:**
  - Created clean branch `feat/day01-foundation` from `title` (`2bd0e31`).
  - Promoted repository agent setup (`AGENTS.md`, `.agents/rules/`, `.agents/skills/`, `docs/`), added root `OVERVIEW.md` and `.gitignore`, updated `docs/architecture/OVERVIEW.md` and `README.md`.
  - Configured SQLite MVP default in `backend/app/database.py` while preserving pre-existing `title` models, routes, and auth.
  - Adapted `backend/app/algorithms/bkt.py` with frozen `ASSUMED_BKT_PARAMS` (`L0=0.40`, `T=0.15`, `S=0.10`, `G_MCQ=0.25`, `G_TYPED=0.05`), range validation, and strict posterior-before-transition order; added `backend/app/algorithms/labels.py` with Day 1 thresholds (`no_evidence` for `< 2` answers, `needs_practice` `< 0.30`, `unclear` `0.30..0.70`, `looks_solid` `> 0.70`).
  - Created canonical 10-KC / 9-edge graph (`backend/content/graph.json`) and loader/validator with stdlib 3-color DFS cycle detection (`backend/app/content/graph.py`).
  - Authored first 10 questions (`5 REC`, `5 MEMO`; `6` typed, `4` four-option MCQs; `author_checked_pending_peer_review`) in `backend/content/questions/` and loader/validator (`backend/app/content/questions.py`).
  - Added `backend/tests/{test_app,test_bkt,test_labels,test_graph,test_questions}.py`, including malformed JSON loader fixtures, duplicate option IDs, missing answers, and BKT boundary priors.
  - Added `pytest` and `httpx` to `backend/requirements.txt`; ignored `frontend/node_modules/` and `frontend/dist/` in `.gitignore`; aligned ADR-0001 with the standard-library DFS decision (no NetworkX).
- **Tests/commands run:**
  - `backend/.venv/bin/pytest -v backend/tests` -> 21 passed, 1 warning in 0.49s.
  - `cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8123` -> application startup complete; `GET /health` returned `200 {"status":"ok","service":"akademos-api"}`.
  - `cd backend && .venv/bin/python -c "from app.content.graph import load_graph; from app.content.questions import load_questions; ..."` -> loaded 10 KCs / 9 edges and 10 questions (6 typed).
- **Results:** All Day 1 acceptance criteria passed.
- **Blocked / not done:** None for Day 1.
- **Known issues left open:**
  - `backend/.env` locally retains an earlier PostgreSQL `DATABASE_URL` (ignored by `.gitignore`); the committed default remains SQLite.
  - Pre-existing `title` branch files (`models/`, `api/`, `services/`, `alembic/`, `frontend/`) remain untouched and untested against SQLite for Day 2+ workflows.
  - BKT parameters are assumed, not calibrated on real DSA learner data; question review is author-checked pending independent peer review.
- **Next session:** Proceed to Day 2 requirements when specified.

### 2026-12-13 — Day 2
- **Completed:**
  - Verified the Day 1 checkpoint and created `feat/day02-auth-assessment` from commit `4191d4a` (`Complete Day 1 foundation: graph, BKT, labels, questions, tests`). The Day 1 branch was not modified.
  - Verified PostgreSQL 16.16 on `127.0.0.1:5433` with the non-superuser `akademos_app` role. Created/verified `akademos` (development) and `akademos_test` (tests); confirmed `CREATE TABLE`/`DROP TABLE` in both. No SQLite fallback remains.
  - Added `backend/app/config.py` for environment-backed settings (`DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, fixed HS256 allowlist). Updated `backend/app/database.py` to PostgreSQL-only SQLAlchemy engine/session and startup `init_db()`.
  - Added `responses`, `bkt_state`, and `bkt_trace` models with FKs, indexes, timezone-aware timestamps, range checks, `(user_id, request_id)` idempotency uniqueness, `(user_id, question_id)` one-answer uniqueness, and one `bkt_trace` per response. Updated `users.created_at` to timezone-aware.
  - Replaced bcrypt with `pwdlib[argon2]`; kept `/api/auth/signup`, `/api/auth/login`, and `/api/auth/me` compatible with the existing frontend. Added a shared bearer dependency that returns HTTP 401 for missing/invalid/expired tokens and derives the learner only from the token.
  - Added `GET /api/assessments` with deterministic unseen selection and a public-only serializer (no answer keys, variants, explanations, or misconception metadata). Added `POST /api/assessments/submit` with server-side MCQ/typed grading, primary-KC-only BKT updates using the unchanged Day 1 functions, atomic response/state/trace persistence, and idempotent retries/HTTP 409 conflicts.
  - Added 10 questions: 5 `ARR` and 5 `STKQ` (2 diagnostic, 1 guided, 2 reassess each; 6 typed). Total validated bank is now 20, with the existing 10 `REC`/`MEMO` items and the 10-KC/9-edge graph unchanged.
  - Added PostgreSQL integration tests for auth, retrieval/submission, grading, BKT integration, KC isolation, idempotency, persistence across a fresh engine, and transaction rollback on trace failure. Added a safety guard that refuses to run when `TEST_DATABASE_URL` is missing, is not PostgreSQL, or names the development database.
  - Added `docs/requirements/day-02/`, `docs/testing/day-02-postman.md`, `docs/architecture/adr/ADR-0003-postgres-auth-assessment.md`, and updated architecture/scope/README documentation. Marked the Day 1 SQLite decision as superseded rather than rewriting it.
- **Tests/commands run:**
  - `backend/.venv/bin/pytest -q backend/tests` -> **51 passed, 1 warning**.
  - Focused content/BKT/graph/label run -> 19 passed.
  - Live Uvicorn smoke test on `127.0.0.1:8123` (development DB): health 200; signup; duplicate signup 409; login; invalid token 401; GET question; correct submission; identical request-ID retry; duplicate answer 409; then 20/20 questions to completion. Persisted rows before cleanup `(responses=20, bkt_state=4, bkt_trace=20)`; test rows cleaned up afterward.
  - Database inspection: application role `akademos_app` connected to `akademos`; required tables present; `created_at`/`submitted_at`/`updated_at` are `timestamp with time zone`; post-smoke row counts returned to zero.
- **Results:** All Day 2 acceptance criteria in `docs/requirements/day-02/acceptance-criteria.md` passed.
- **Blocked / not done:** None for Day 2.
- **Known issues left open:**
  - `backend/.env` was already tracked before Day 2. It has been removed from the Git index (the file remains on disk and is ignored), and tracked `__pycache__` artifacts were also removed from the index. Earlier local values remain in Git history and should be rotated. The local JWT signing secret was rotated after appearing in a development diagnostic output.
  - Day 2 uses the existing `Base.metadata.create_all` startup mechanism; no new Alembic revision was added. A future deployment milestone should add reviewed migrations.
  - Pre-existing legacy `title` models/routes/services remain in the app. They were not extended or removed, but they are outside the Day 2 acceptance path.
  - Concurrent submissions that both initialize the same new KC state can make one request return HTTP 409 and require a retry; normal retries with the same request ID are idempotent.
  - No inspector/debug view exists for raw BKT probabilities; ordinary learner responses expose labels only.
  - Question review remains `author_checked_pending_peer_review`; no independent peer reviewer was invented.
- **Next session:** Day 3 when specified (frontend integration/diagnosis work remains out of Day 2 scope).
