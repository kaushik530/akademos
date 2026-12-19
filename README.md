# Akademos

Akademos is an adaptive Data Structures and Algorithms (DSA) learning platform for computer science students. It diagnoses prerequisite gaps from assessment evidence, maintains mastery with Bayesian Knowledge Tracing (BKT), and adapts a roadmap over a complete 13-module DSA curriculum shared by Fundamentals and Interview Ready scopes.

For milestones, architecture decisions, and requirements see [OVERVIEW.md](OVERVIEW.md), [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md), [docs/project/FROZEN_SCOPE.md](docs/project/FROZEN_SCOPE.md), and [docs/architecture/OVERVIEW.md](docs/architecture/OVERVIEW.md).

## Current Stack

- **Frontend:** React 19 + TypeScript + Vite, React Router, TanStack Query, React Flow (`frontend/`)
- **Backend:** Python + FastAPI + Pydantic + SQLAlchemy + **PostgreSQL 16** via **Psycopg 3** (`backend/`)
- **Authentication:** Argon2 password hashing + signed HS256 JWT access tokens
- **Adaptive engine:** Existing Day 1 BKT (`app/algorithms/bkt.py`) + plain-language labels + Day 9 curriculum-aware eligibility/prioritisation (`app/curriculum/adaptive.py`)
- **Curriculum:** canonical 13-module / 61-KC DSA catalog in `backend/app/curriculum/`, persisted to PostgreSQL and served by six authenticated `/api/curriculum/*` endpoints
- **Testing:** `pytest` against a separate PostgreSQL test database; frontend production build via `tsc -b && vite build`

## Day 9 Curriculum At a Glance

- **13 modules** → 31 topics → 56 subtopics → **61 knowledge components (KCs)**
- **Two scopes on one curriculum:**
  - `fundamentals` — 57 KCs across all 13 modules, target depths L1–L3 (1,765 estimated minutes)
  - `interview_ready` — 61 KCs, target depths L3–L5, adding interview extensions (`TREE_LCA`, `DIJK`, `GRAPH_MST`, `DP`) (1,935 estimated minutes)
- **Five proficiency levels:** L1 Recognise, L2 Understand, L3 Implement, L4 Apply, L5 Optimise. Each KC carries separate Fundamentals and Interview Ready target depths; these are instructional targets and are distinct from BKT mastery.
- **Prerequisite DAG:** 99 directed edges (77 hard, 22 soft), 4 roots, explicit rationales, validated acyclic via Kahn topological sort/cycle detection. Hard edges gate eligibility; soft edges never lock concepts.
- **Existing 10 KCs preserved:** 8 REUSE, 2 EXPAND (`REC`, `MEMO`), 51 ADD. Legacy keys, names, difficulty, minutes, objectives and all 9 legacy edges are preserved verbatim; no learner progress is reset.

Full documentation lives in [docs/curriculum/](docs/curriculum/):

- [DSA_CURRICULUM_SYLLABUS.md](docs/curriculum/DSA_CURRICULUM_SYLLABUS.md) — complete syllabus
- [dsa_curriculum.json](docs/curriculum/dsa_curriculum.json) — machine-readable catalog, edges, mapping and change classification
- [EXISTING_KC_MAPPING.md](docs/curriculum/EXISTING_KC_MAPPING.md) — 10-KC preservation/mapping report
- [PREREQUISITE_GRAPH.md](docs/curriculum/PREREQUISITE_GRAPH.md) — DAG summary and full edge list
- [DATABASE_AND_MIGRATIONS.md](docs/curriculum/DATABASE_AND_MIGRATIONS.md) — schema, seeding and Alembic revision
- [CURRICULUM_API.md](docs/curriculum/CURRICULUM_API.md) — six API contracts
- [ADAPTIVE_INTEGRATION.md](docs/curriculum/ADAPTIVE_INTEGRATION.md) — eligibility, prioritisation, roadmap integration
- [DAY9_IMPLEMENTATION_REPORT.md](docs/curriculum/DAY9_IMPLEMENTATION_REPORT.md) — implementation report, verification results and limitations

## Quick Start

### 1. PostgreSQL

Configure PostgreSQL at `127.0.0.1:5433` with a non-superuser application role (`akademos_app`) and two databases: `akademos` (development) and `akademos_test` (tests). The application refuses to start if `DATABASE_URL` is missing or not a `postgresql+psycopg://` URL; there is no SQLite fallback. The included `docker-compose.yml` provisions PostgreSQL (and an optional legacy Neo4j service) for local use if adjusted to your local port/role.

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in real local DATABASE_URL, TEST_DATABASE_URL, JWT_SECRET_KEY
```

`.env` is gitignored; never commit real secrets.

```bash
# From the repository root
backend/.venv/bin/pytest -q backend/tests

# Start the API
cd backend
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On startup the FastAPI lifespan runs `init_db()`: creates registered tables, applies idempotent additive startup migrations, and seeds the canonical curriculum if missing. Seeding is idempotent and never touches learner users, preferences, responses, BKT state or traces. A reviewed reversible Alembic revision (`20261218_day09_curriculum`) is also available for deployments:

```bash
cd backend
.venv/bin/alembic upgrade head      # optional deployment path; verified upgrade/downgrade/re-upgrade
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173
npm run build     # TypeScript check + production build
```

If the API is not running on `http://localhost:8000`, create `frontend/.env` with `VITE_API_URL=http://localhost:8000`.

## Authenticated API Endpoints

All endpoints except signup/login require `Authorization: Bearer <token>`. The learner is always resolved from the verified JWT `sub` claim. Answer keys, raw BKT probabilities, and internal grading fields are never returned.

### Auth & onboarding

- `POST /api/auth/signup`
- `POST /api/auth/login`
- `GET  /api/auth/me`
- `GET  /api/onboarding`
- `PUT  /api/onboarding`

### Assessments & diagnosis

- `GET  /api/assessments`
- `POST /api/assessments/submit`
- `GET  /api/diagnosis/{target_kc}`

### Curriculum (Day 9)

All six accept an optional `scope` query parameter: `fundamentals` or `interview_ready` (invalid → `422`).

- `GET /api/curriculum` — overview, scopes, proficiency framework, module summaries
- `GET /api/curriculum/modules` — module summaries with counts/minutes
- `GET /api/curriculum/modules/{module_id}` — module → topic → subtopic → KC hierarchy with objectives and prerequisites
- `GET /api/curriculum/concepts/{concept_key}` — KC detail, objectives, target depths, prerequisites and dependents
- `GET /api/curriculum/graph` — prerequisite graph nodes and typed edges
- `GET /api/curriculum/progress` — catalog + authenticated learner's existing BKT mastery, eligibility and next concept (scope defaults to saved `desired_depth`, then `interview_ready`; read-only)

See [docs/curriculum/CURRICULUM_API.md](docs/curriculum/CURRICULUM_API.md) for response contracts, error behavior, and sample fields.

## Frontend Workspace

Authenticated routes (all behind `ProtectedRoute`):

- `/onboarding` & `/onboarding/complete` — preferences / learning track
- `/dashboard` — overview metrics, next eligible concept, weak concepts, assessment link
- `/roadmap` — scope toggle + module → topic → subtopic → KC roadmap with status, depth, prerequisites, lock/up-next markers
- `/knowledge-graph` — React Flow prerequisite graph with real hard/soft edges and mastery/lock styling
- `/learn` and `/learn/:conceptId` — concept description, objectives, target depths, prerequisites/unlocks, evidence summary
- `/progress` — scope toggle, module/KC mastery overview, weak concepts
- `/assessment` and `/assessment/:assessmentId` — adaptive diagnostic assessment flow
- `/resources` — resources placeholder screen (file upload/indexing is not connected yet)

Onboarding stores `desired_depth` (`fundamentals` or `interview_ready`), available days, daily minutes and optional target date. Self-reported preferences are separate from assessment evidence. The scope toggle on curriculum screens is a local query override for exploration; it does not overwrite saved preferences.

## Project Structure

```text
backend/
  app/
    algorithms/        # BKT, labels, pure diagnosis, graph utilities (BFS/Kahn/cycle)
    api/               # auth, onboarding, assessments, diagnosis, curriculum routers
    content/           # Day 1–8 graph + question loaders (legacy graph preserved)
    curriculum/        # Day 9 canonical catalog, edges, validator, seed, adaptive engine
    models/            # SQLAlchemy models incl. Concept extension + curriculum tables
    schemas/           # Pydantic contracts
    services/          # auth, onboarding, assessment, diagnosis, curriculum, legacy adaptive
    migrations.py      # additive idempotent startup schema updates
  alembic/             # Alembic config + reversible Day 9 curriculum revision
  content/             # graph.json (10 KCs) + questions (28 items across 8 KCs)
  tests/               # pytest suite (234 tests)
frontend/
  src/
    components/        # layout, auth, curriculum scope toggle, knowledge graph, UI primitives
    lib/               # curriculum helpers + onboarding option metadata
    pages/             # Landing, auth, onboarding, Dashboard, Roadmap, KnowledgeGraphPage, Learn, Progress, Assessment, Resources
    services/          # single fetch API client + typed curriculum API wrapper
    types/             # shared API/domain types
docs/
  architecture/        # architecture overview, content schemas, ADRs
  curriculum/          # Day 9 syllabus, catalog JSON, graph/mapping/API/DB/adaptive/report docs
  requirements/        # milestone requirements and acceptance docs
  testing/             # walkthroughs (e.g., day-02-postman.md, day-04-onboarding.md)
```

## Historical / Legacy Notes

Earlier milestones (Day 1–8) originally evolved from a draft multi-subject PostgreSQL/Neo4j design and SQLite prototype. Those paths were superseded by the current FastAPI + PostgreSQL + JWT + BKT stack. The legacy SQL/student router (`app.api.routes`) is intentionally **not mounted** because it relied on a client-supplied `X-Student-ID` header. Its source, models, and service layer (now with canonical DSA curriculum integration for DSA learners) remain in the repository, and `backend/content/graph.json` plus its 28-question bank remain unchanged for the authenticated assessment and diagnosis flows.

Only 8 of the 61 canonical KCs have questions in the current legacy question bank; the curriculum, adaptive engine, and progress API still operate over all 61 KCs, and unattempted KCs honestly report no evidence until questions are authored.
