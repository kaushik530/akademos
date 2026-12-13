# Akademos — Architecture Overview (Current MVP)

## Logical components
- **Frontend:** existing React + TypeScript + Vite application (`frontend/`, untouched on Day 1).
- **API/backend:** Python + FastAPI (`backend/app/main.py`).
- **Persistence:** SQLAlchemy + SQLite for the MVP (`backend/app/database.py`, configurable via `DATABASE_URL`).
- **Content:** version-controlled JSON under `backend/content/` (`graph.json`, `questions/recursion.json`, `questions/memoization.json`), loaded and validated by `backend/app/content/` (`graph.py`, `questions.py`).
- **Graph validation:** Standard-library DFS directed-cycle detection inside `backend/app/content/graph.py` (NetworkX is not required for Day 1 validation and was not added as a dependency).
- **Learner model:** pure BKT functions (`backend/app/algorithms/bkt.py`) and explicit plain-language labels (`backend/app/algorithms/labels.py`).
- **Pre-existing modules preserved from `title`:** `backend/app/models/`, `backend/app/api/`, `backend/app/services/`, `backend/app/schemas/`, `backend/app/roadmap/`, `backend/app/knowledge_graph/`, and `backend/alembic/` remain untouched on Day 1.
- **LLM:** optional content drafting only; it must never determine correctness, BKT, diagnosis, or recommendation ranking.

## Actual Repository Path Mapping

| Component | Repository Path |
|---|---|
| App entrypoint & `/health` | `backend/app/main.py` |
| DB settings, SQLAlchemy `engine`, `SessionLocal`, `Base`, `get_db` | `backend/app/database.py` |
| Pure BKT parameters & update | `backend/app/algorithms/bkt.py` |
| Plain-language mastery labels | `backend/app/algorithms/labels.py` |
| Canonical graph JSON | `backend/content/graph.json` |
| Graph loader & DFS cycle validator | `backend/app/content/graph.py` |
| Question JSON bank (Day 1: `REC`, `MEMO`) | `backend/content/questions/` |
| Question loader & validator | `backend/app/content/questions.py` |
| Day 1 tests | `backend/tests/` |

## Dependency direction
Presentation/API and persistence layers may call domain services. Domain engine modules (`backend/app/algorithms/bkt.py`, `backend/app/algorithms/labels.py`) and content validators (`backend/app/content/`) must not import API routers, database sessions, frontend code, or LLM clients. Content loaders validate static content before it is used by the engine.

## Day 1 implementation boundary
Day 1 establishes the SQLite backend foundation, graph and question loaders/validators, BKT and labels, and unit tests. It does not build learner workflows, assessment submission endpoints, or frontend changes.
