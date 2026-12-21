# Akademos

Akademos is a DSA concept-gap diagnosis prototype for computer science students. For current scope, architecture decisions, and active milestone requirements, see [OVERVIEW.md](OVERVIEW.md), [docs/project/FROZEN_SCOPE.md](docs/project/FROZEN_SCOPE.md), and [docs/architecture/adr/ADR-0001-stack.md](docs/architecture/adr/ADR-0001-stack.md).

## Current MVP Stack

- **Frontend:** React + TypeScript + Vite (`frontend/`)
- **Backend:** FastAPI + Pydantic + SQLAlchemy + **PostgreSQL 16** via **Psycopg 3** (Day 2 supersedes the Day 1 SQLite default)
- **Authentication:** Argon2 password hashing + signed HS256 JWT access tokens
- **Testing:** `pytest` against a separate PostgreSQL test database, plus Uvicorn smoke tests

## Quick Start (Backend Day 2)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in real local values; never commit .env
```

Configure PostgreSQL 16 at `127.0.0.1:5433` with a non-superuser application role
(`akademos_app`) and two databases: `akademos` (development) and `akademos_test`
(tests). The application refuses to start if `DATABASE_URL` is missing or is not a
`postgresql+psycopg://` URL; there is no SQLite fallback.

```bash
# From the repository root
backend/.venv/bin/pytest -q backend/tests

# Start the API
cd backend
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The FastAPI startup lifespan creates the registered tables through SQLAlchemy
metadata for this MVP. The pre-existing Alembic directory is retained but Day 2
does not add a new revision; see `docs/architecture/adr/ADR-0003-postgres-auth-assessment.md`.

### Authenticated API endpoints

- `POST /api/auth/signup`
- `POST /api/auth/login`
- `GET  /api/auth/me`
- `GET  /api/onboarding`
- `PUT  /api/onboarding`
- `GET  /api/assessments`
- `POST /api/assessments/submit`
- `GET  /api/diagnosis/{target_kc}`
- `GET  /api/knowledge-graph`

All endpoints except signup/login require `Authorization: Bearer <token>`.
Onboarding returns `{"completed": false, "preferences": null}` until a learner
saves preferences (Learning Track / Curriculum Scope, daily minutes, available
days, optional target date); see `docs/testing/day-04-onboarding.md`. Answer
keys, raw BKT probabilities, and internal grading fields are never returned to
learners.
See `docs/testing/day-02-postman.md` for an assessment request walkthrough.

> **Historical note:** the Day 1 milestone used SQLite and did not include
> authentication or assessment persistence. Those decisions were superseded by
> Day 2 requirements; the earlier setup notes below are retained for reference.

---

## Earlier Setup Notes (Pre-MVP Draft)

> Note: The sections below reflect an earlier multi-subject PostgreSQL/Neo4j setup retained for reference; current MVP decisions live in `docs/architecture/adr/`.

Akademos is an adaptive learning platform. A learner supplies a subject, goal, target proficiency, time constraints, and optional learning material. The backend persists that learner state, extracts concepts from uploaded material, builds prerequisite relationships, creates a diagnostic assessment, updates mastery with BKT-style updates, and recalculates the roadmap after assessment.

## Stack

- React + TypeScript + Vite
- React Router + React Flow + Recharts
- FastAPI + SQLAlchemy + PostgreSQL
- Alembic migrations
- PDF/DOCX/TXT/Markdown extraction
- Optional Neo4j client retained for graph persistence/integration

## 1. Start PostgreSQL

The included Compose file provides PostgreSQL and Neo4j:

```bash
docker compose up -d postgres neo4j
```

If you do not need Neo4j yet, PostgreSQL alone is enough for the current application.

## 2. Configure the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

The earlier draft database configuration matched the included PostgreSQL container.
Use placeholders only in examples; real values belong in the ignored local `.env`:

```text
postgresql+psycopg://akademos_app:CHANGE_ME@127.0.0.1:5433/akademos
```

Historical migration command from the earlier draft (Day 2 uses the startup
`create_all` mechanism instead; see ADR-0003):

```bash
alembic upgrade head
```

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

## 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

If the API is not running on `http://localhost:8000`, create `frontend/.env`:

```text
VITE_API_URL=http://localhost:8000
```

## 4. First-use flow

1. Open the frontend.
2. Complete onboarding.
3. Optionally upload PDF, DOCX, TXT, or Markdown material.
4. Akademos creates the learner, concepts, prerequisite graph, roadmap, and diagnostic assessment.
5. Complete the assessment.
6. Assessment answers update concept mastery and trigger roadmap recalculation.
7. Dashboard, roadmap, graph, progress, learning, and resources read the persisted learner state.

## Important implementation note

There is deliberately no demo learner or frontend fallback dataset in the active application flow. A learner must be created through onboarding. The current concept extraction is deterministic and resource-grounded; an LLM provider can be added later for richer concept extraction, explanations, and question generation without changing the frontend data flow.
