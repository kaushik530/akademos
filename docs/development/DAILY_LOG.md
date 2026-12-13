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
