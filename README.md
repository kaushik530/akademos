# Akademos

Akademos is a learning-first adaptive learning platform for Data Structures and Algorithms (DSA). Its Knowledge Graph is the curriculum navigator; concept lessons and practice are the intended primary learning experience. Assessments, BKT and prerequisite diagnosis provide evidence to support future adaptive recommendations.

The current MVP is deliberately DSA-only. It uses ten canonical knowledge components, four recommended curriculum stages and nine dependency relationships (five required, four helpful), with Dynamic Programming (coin change) and Dijkstra's Algorithm as the two target tasks. Big-O is introduced after concrete foundations as a cross-cutting analysis skill with no direct dependency arrows. See the [Product Brief](docs/project/PRODUCT_BRIEF.md), [Frozen Scope](docs/project/FROZEN_SCOPE.md), [Architecture Overview](docs/architecture/OVERVIEW.md), and [Completion Roadmap](docs/project/COMPLETION_ROADMAP.md).

## Current implementation

- JWT-authenticated accounts and learner preferences.
- Server-side question retrieval, grading, response persistence and primary-KC BKT updates.
- Deterministic prerequisite diagnosis using saved learner evidence.
- Authenticated read-only Knowledge Graph API serving the canonical graph.
- React Flow curriculum navigator with concept navigation and an explicit, optional investigation mode.
- Concept library and concept overview pages backed by the canonical graph API.
- Responsive application shell with a collapsible desktop sidebar and mobile navigation drawer.

Full validated lesson content, lesson APIs, guided learning activities, the adaptive recommendation service, generated Roadmap, and complete progress/dashboard integration are still planned milestones. The Day 9 concept page reports that lesson content is not connected yet; it does not fabricate lesson text or mastery values.

## Stack

- **Frontend:** React, TypeScript, Vite, React Router, Tailwind CSS, and the existing @xyflow/react graph library.
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy and PostgreSQL 16 via Psycopg 3.
- **Authentication:** Argon2 password hashing and signed HS256 JWT access tokens.
- **Testing:** pytest against a separate PostgreSQL test database, plus frontend typecheck/build and browser verification.

## Quick start

### Backend

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env   # Fill in local values; never commit .env.

Configure PostgreSQL 16 at 127.0.0.1:5433 with a non-superuser application role (akademos_app) and two databases: akademos and akademos_test. The application requires a postgresql+psycopg:// DATABASE_URL; there is no SQLite fallback.

From the repository root, run the backend tests:

    backend/.venv/bin/python -m pytest backend/tests/ -q

Start the API:

    cd backend
    .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

The FastAPI startup lifespan creates registered tables through SQLAlchemy metadata and the existing idempotent startup migration helper. The pre-existing Alembic directory remains; no new Alembic revision was added for the current MVP. See docs/architecture/adr/ADR-0003-postgres-auth-assessment.md and docs/architecture/adr/ADR-0004-learner-preferences.md.

### Frontend

    cd frontend
    npm install
    npm run dev

If the API is not running at http://127.0.0.1:8000, set VITE_API_URL in the local frontend environment file.

## Authenticated API endpoints

- POST /api/auth/signup
- POST /api/auth/login
- GET /api/auth/me
- GET /api/onboarding
- PUT /api/onboarding
- GET /api/assessments
- POST /api/assessments/submit
- GET /api/diagnosis/{target_kc}
- GET /api/knowledge-graph

All endpoints except signup and login require Authorization: Bearer <token>. Learner identity is resolved from the verified token. Public assessment responses exclude answer keys, grading metadata and explanations before submission.

## Scope exclusions

The current MVP does not include Neo4j, Redis, arbitrary document ingestion, automatic graph generation, learner-submitted code execution, other subject domains, runtime LLM grading/diagnosis/recommendation ranking, or a completed adaptive scheduler.
