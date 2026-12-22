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

### 2026-12-14 — Day 3
- **Completed:**
  - Verified the Day 2 checkpoint `c58183a` ("Complete Day 2: PostgreSQL auth and assessment APIs") and confirmed `feat/day03-frontend-integration` is based on it. No duplicate Day 2 commit was needed and no `.env` or `frontend/node_modules` content was staged.
  - Added `frontend/src/services/session.ts` (single `akademosToken`/`akademosUser` store, legacy `akademosAuthenticated` retired) and rewrote `frontend/src/services/api.ts` as the only HTTP client: one `VITE_API_URL` base, automatic bearer token, typed `ApiError` with FastAPI `detail` extraction, network-failure messaging, and a one-shot 401 handler.
  - Added `frontend/src/context/AuthContext.tsx` (token verified with `GET /api/auth/me`), `frontend/src/components/auth/ProtectedRoute.tsx`, `frontend/src/components/ui/MasteryLabel.tsx` and `frontend/src/components/ui/StatusPanel.tsx`; wired the provider inside the router in `main.tsx` and guarded authenticated routes in `App.tsx`.
  - Connected `pages/Login.tsx` to the real signup/login endpoints through the shared client, with in-flight button state, readable 401/409/network errors, removal of the hardcoded `127.0.0.1:8000` URLs, and removal of the fake authenticated flag.
  - Rebuilt `pages/Assessment.tsx` against `GET /api/assessments` and `POST /api/assessments/submit`: MCQ option IDs and typed answers, kind/primary-KC display, UUID `request_id` per attempt reused on retry (new UUID only for a new attempt/question), single-flight submit guard, server-graded verdict/explanation/mastery label, resync on 409, explicit completion state, and visible loading/error states.
  - Replaced the mocked onboarding flow with an honest placeholder (no saved-data claim) and removed all mock learner data: deleted `frontend/src/lib/data.ts`, the inline `data ?? {...}` fallbacks and fabricated percentages/counts in Dashboard, Roadmap, Progress, Resources, KnowledgeGraph and Learn; those pages now show a "not connected yet" panel inside the existing shell. Sidebar now shows the authenticated learner and offers logout. The landing-page preview is relabelled "ILLUSTRATIVE PREVIEW / Sample data" instead of claiming a live learner model.
  - Added `frontend/.env.example` with `VITE_API_URL=http://127.0.0.1:8000`; backend CORS now explicitly allows `http://localhost:5173` and `http://127.0.0.1:5173` (default in `app/main.py`, plus `.env.example` and the local `.env`); no wildcard was introduced.
  - Added `docs/requirements/day-03/`, `docs/testing/day-03-frontend.md`, and updated the architecture overview and frontend README.
- **Tests/commands run:**
  - `backend/.venv/bin/pytest -q backend/tests` -> **51 passed, 1 warning** (unchanged from Day 2).
  - `cd frontend && npm run build` -> `tsc -b` + `vite build` succeeded (JS 327.07 kB, CSS 40.47 kB; the previous 865 kB bundle shrank because unused mock-graph/chart code is no longer imported).
  - `git diff --check` -> no whitespace errors.
  - Live Uvicorn flow on `127.0.0.1:8000` with a temporary learner: signup 200, duplicate 409, wrong password 401, `/api/auth/me` 200, unauthenticated `GET /api/assessments` 401, question without answer-key fields, correct submit, identical request-ID retry returning the stored result, same request ID with a different answer 409, and 20/20 questions to `{"done": true, "question": null}`. Persisted rows for that learner: responses=20, bkt_state=4, bkt_trace=20; the temporary learner was then deleted (cascade cleaned children). A pre-existing development account was left untouched.
  - CORS preflight from `Origin: http://127.0.0.1:5173` returned the matching `access-control-allow-origin`.
  - Headless Chromium session (temporary profile, no repository files, no new dependencies): 37/37 checks passed — signup, onboarding placeholder, typed question, double-click submit producing exactly one POST, server feedback and mastery label, next MCQ question, logout, wrong-password error without redirect, invalid-token 401 redirect without loop, offline error state with no mock question, and recovery via retry.
- **Results:** All Day 3 acceptance criteria in `docs/requirements/day-03/acceptance-criteria.md` passed.
- **Blocked / not done:** None for Day 3.
- **Known issues left open:**
  - `frontend/node_modules/` and `frontend/dist/` still contain files that were committed long before Day 3; they remain tracked, are not part of this change, and are regenerated build artifacts. Removing them from Git is a separate cleanup.
  - No frontend unit-test framework exists; Day 3 relies on the TypeScript build, the live API walk, and the browser session.
  - Dashboard, roadmap, knowledge graph, progress, resources and lessons remain intentionally unconnected until their APIs are built.
  - Onboarding is a placeholder; goal/schedule persistence is Day 4 work.
- **Next session:** Day 4 when specified.

### 2026-12-14 — Day 3 security follow-up (legacy router)
- **Completed:**
  - Reviewed the pre-existing legacy router (`backend/app/api/routes.py`) and
    confirmed it authenticated only with a client-supplied `X-Student-ID` header:
    every route was registered with no security requirement, exposing learner
    reads (`/api/student`, `/api/dashboard`, `/api/roadmap`, `/api/progress`,
    `/api/resources`, `/api/learning/{concept_key}`, `/api/knowledge-graph`,
    `/api/assessment`) and writes (`POST /api/onboarding`,
    `POST /api/resources/upload`,
    `POST /api/assessment/{assessment_id}/submit`), plus a state-creating `GET`
    on `/api/learning/{concept_key}`.
  - Removed only the legacy router registration (and its import) from
    `backend/app/main.py`. The legacy router source, models, services, schemas and
    all ten legacy database tables were preserved; no files or rows were deleted.
    `init_db()` still registers every model through `import app.models`, so
    schema creation behaviour is unchanged.
  - The JWT auth and assessment routers, BKT code, database schemas, frontend and
    Day 3 scope were not modified.
  - Recorded the decision and the Day 4 constraint (onboarding must use the
    authenticated `users` system; do not re-enable the legacy endpoint) in
    `docs/requirements/day-03/requirements.md`,
    `docs/requirements/day-03/acceptance-criteria.md` and
    `docs/architecture/OVERVIEW.md`.
- **Tests/commands run:**
  - `GET /openapi.json` now lists only `/api/auth/*`, `/api/assessments*` and
    `/health`; the legacy paths are absent.
  - All eleven legacy routes return **404** with a fabricated `X-Student-ID`
    (`/api/student`, `/api/dashboard`, `/api/roadmap`, `/api/progress`,
    `/api/resources`, `POST /api/resources/upload`,
    `/api/learning/{concept_key}`, `/api/knowledge-graph`, `/api/assessment`,
    `POST /api/assessment/{id}/submit`, `POST /api/onboarding`).
  - Live Uvicorn re-check: `/health` 200, legacy `/api/dashboard` 404, signup 200,
    login 200, `/api/auth/me` 200, `GET /api/assessments` 200 with a real
    question, `POST /api/assessments/submit` 200 with server grading. The
    temporary learner was deleted afterwards.
  - `backend/.venv/bin/pytest -q backend/tests` -> **51 passed, 1 warning**.
  - `cd frontend && npm run build` -> succeeded (JS 327.07 kB, CSS 40.47 kB).
- **Results:** Legacy unauthenticated surface removed; JWT flow unaffected.
- **Unexpected route dependencies:**
  - `GET /api/health` came from the legacy router, so it is now 404; the root
    `GET /health` remains 200 and no frontend or test code used `/api/health`.
  - Importing `app.api.routes` previously created `backend/uploads/` at import
    time. That side effect is gone; the directory and any existing files were
    left in place.
- **Known issues left open:**
  - The legacy tables have no `user_id` ownership column, so an authenticated
    migration is still required before those features return.
  - `frontend/node_modules/` and `frontend/dist/` remain tracked build artifacts
    from before Day 3 (separate cleanup).

### 2026-12-14 — Day 4
- **Completed:**
  - Verified `feat/day04-onboarding` is based on the Day 3 checkpoint `eb8693f`
    and that only tracked `frontend/node_modules/**` build artifacts were dirty
    before work began.
  - Added `learner_preferences` (`backend/app/models/learner_preferences.py`):
    one row per user via `UNIQUE(user_id)`, `ON DELETE CASCADE` FK to `users`,
    JSONB `additional_goals`/`available_days`, and PostgreSQL checks for subject,
    goals, proficiency, depth, 10–480 minutes and array shape. Registered the
    model; no existing table was altered or dropped.
  - Added onboarding schemas (`app/schemas/onboarding.py`) with strict validation,
    `extra="forbid"`, duplicate-day rejection, Monday-first canonical day order,
    primary/additional goal non-duplication, and independent proficiency/depth.
  - Added `app/services/onboarding_service.py` (get/upsert by authenticated user,
    unique constraint as race authority) and `app/api/onboarding.py`
    (`GET`/`PUT /api/onboarding`, both JWT-protected). Mounted the router in
    `app/main.py`; the legacy router remains unmounted.
  - Added `backend/tests/test_onboarding.py` (38 tests) and included
    `learner_preferences` in the test truncate list.
  - Replaced the onboarding placeholder with the real form
    (`frontend/src/pages/Onboarding.tsx`), added `/onboarding/complete`
    (`OnboardingComplete.tsx`), both behind `ProtectedRoute`; added `api.put`,
    onboarding types and option metadata, and replaced the dead sidebar
    `/settings` link with **Preferences** → `/onboarding`.
  - Added Day 4 requirement, acceptance, testing and ADR-0004 documentation.
- **Tests/commands run:**
  - `backend/.venv/bin/pytest -q backend/tests/test_onboarding.py` -> **38 passed**.
  - `backend/.venv/bin/pytest -q backend/tests` -> **89 passed, 1 warning**.
  - `cd frontend && npm run build` -> `tsc -b` + `vite build` succeeded
    (JS 342.09 kB, CSS 43.06 kB).
  - `git diff --check` -> no whitespace errors.
  - Live API walkthrough against Uvicorn on `127.0.0.1:8000` and PostgreSQL
    `akademos`: 401 unauthenticated; create/retrieve/update; two-user isolation;
    logout/login retrieval; 422 for `user_id`, invalid/duplicate/missing values;
    OpenAPI exposes JWT-protected GET/PUT.
  - PostgreSQL inspection confirmed the PK, FK cascade, unique `user_id` and all
    check constraints. Temporary live learners had `learner_preferences=4`,
    `bkt_state=0`, `bkt_trace=0`, `responses=0`; users were deleted with zero
    orphaned preference rows.
  - Headless Chromium (temporary profile and accounts, no repository files):
    **73/73 checks passed** — render, validation, duplicate-goal prevention,
    loading/single-PUT, completion re-fetch, reload, prefill, offline save error
    and recovery, sidebar Preferences link, logout/login persistence, protected
    routes, second-learner isolation, no runtime exceptions.
- **Results:** All Day 4 acceptance criteria in
  `docs/requirements/day-04/acceptance-criteria.md` passed.
- **Blocked / not done:** None for Day 4.
- **Known issues left open:**
  - No frontend unit-test framework exists; Day 4 used the production build plus
    a headless-browser session (same as Day 3).
  - The new table is created by startup `create_all`; no Alembic revision was
    added (see ADR-0003 and ADR-0004).
  - `frontend/node_modules/` and `frontend/dist/` remain tracked build artifacts
    from earlier milestones (separate cleanup).
  - Preferences are stored but not yet used by diagnosis, pacing or
    recommendation engines (later milestones).
- **Next session:** Day 5 when specified.

### 2026-12-14 — Day 4 onboarding redesign
- **Completed:**
  - Inspected the implemented Day 4 form, the 20-question bank (primary KCs
    ARR/REC/STKQ/MEMO only), lesson surfaces (none connected), and the live
    `learner_preferences` schema/row before proposing the redesign.
  - Removed primary goal, additional goals and global current proficiency from
    the active API and UI. The Learning Track / Curriculum Scope
    (`desired_depth`) now selects Fundamentals (8 foundational KCs) or
    Interview-ready (all 10 KCs); Advanced is disabled/Coming soon and
    rejected by the API because no advanced content exists.
  - Added optional `target_date` (PostgreSQL `DATE`, ISO in API, past dates
    rejected, omitted/null on PUT clears). Subject is now server-controlled
    `dsa` and is not accepted in the request body.
  - Added the idempotent startup migration in `app/migrations.py`: adds
    `target_date`, drops `NOT NULL` from the three deprecated columns. No
    Alembic revision, no dropped columns, no recreated records. Verified the
    application role `akademos_app` owns the table before migrating.
  - Updated the frontend form and completion page (Learning Track heading,
    scope copy, coverage-in-progress note, disabled other subjects and
    Advanced, target-date field with guarantee disclaimer) and rewrote
    `test_onboarding.py` for the revised contract. ADR-0004, requirements,
    acceptance criteria, architecture overview and testing docs updated.
  - BKT, assessment responses, question content and the knowledge graph were
    not modified.
- **Tests/commands run:**
  - `backend/.venv/bin/pytest -q backend/tests/test_onboarding.py` -> **44 passed**.
  - `backend/.venv/bin/pytest -q backend/tests` -> **95 passed, 1 warning**.
  - `cd frontend && npm run build` -> succeeded (JS 340.88 kB, CSS 43.52 kB).
  - Migration on development PostgreSQL as `akademos_app`: run twice
    (idempotent); existing row id 8 verified UNCHANGED in every field;
    deprecated columns NULL for new records.
  - Live API walkthrough: 401 unauthenticated; create/update/clear-date;
    two-user isolation; 422 for `advanced`, removed fields, `subject`,
    `user_id`, unknown fields, past dates; logout/login retrieval.
  - Headless Chromium: **49/49 checks passed**, including removed-field
    absence, disabled Advanced, past-date validation, single-PUT save,
    completion values, offline error/recovery, logout/login persistence.
  - Temporary live/browser learners deleted; zero orphaned preference rows;
    temporary learners had `bkt_state=0`, `bkt_trace=0`, `responses=0`.
- **Results:** All redesign acceptance criteria passed.
- **Blocked / not done:** None.
- **Known issues left open:**
  - Only 4 of 10 KCs have questions, so Fundamentals/Interview-ready
    completion is not yet measurable end-to-end (documented; UI states it).
  - `target_date` is persisted only; no scheduler consumes it yet.
  - Deprecated columns remain nullable until a future deliberate cleanup.
  - `frontend/node_modules/` and `frontend/dist/` remain tracked artifacts.
- **Next session:** Day 5 when specified.

### 2026-12-16 — Day 5 (backfilled)
- **Completed:**
  - Added the pure prerequisite-aware diagnosis engine
    (`backend/app/algorithms/diagnosis.py`): evidence states
    (`confirmed`/`suspected`/`rejected`/`inconclusive`), layered reverse-BFS
    prerequisite traversal, hard-before-soft ordering, and probe recommendation
    with per-KC (max 2) and total (max 4) budgets over unanswered diagnostic
    questions only.
  - Added the DB evidence adapter (`backend/app/services/diagnosis_service.py`)
    building primary-KC evidence from `bkt_state` and `responses`; tagged KCs
    are ignored and no diagnosis state is persisted.
  - Added `backend/tests/test_diagnosis.py` (pure fixtures) and
    `backend/tests/test_diagnosis_service.py` (persisted-evidence integration).
  - Added `docs/requirements/day-05/` and BKT assumption notes; no API or UI in
    Day 5 and no BKT/grading/schema changes.
- **Tests/commands run:**
  - Focused diagnosis tests and the full backend suite
    (`backend/.venv/bin/python -m pytest tests/ -q`) passed; exact Day 5 suite
    count was not recorded in the Day 5 document.
- **Results:** All Day 5 acceptance criteria in
  `docs/requirements/day-05/acceptance-criteria.md` are checked.
- **Blocked / not done:** None for Day 5.
- **Known issues left open:**
  - The diagnosis algorithm has no API or frontend yet (Day 7 and Day 8).
  - Only 20 questions exist at Day 5; DP/DIJK/GRAPH/HEAP have no diagnostic
    coverage until Day 6, so findings honestly report `bank_missing`.
  - BKT parameters and probe budgets remain assumed, not calibrated.
- **Next session:** Day 6 when specified.

### 2026-12-16 — Day 6 (backfilled)
- **Completed:**
  - Added 8 diagnostic-only questions (2 each for DP, DIJK, GRAPH, HEAP) in
    `backend/content/questions/{dynamic_programming,dijkstra,graphs,heaps}.json`;
    all are `author_checked_pending_peer_review`.
  - Assessment retrieval order now follows canonical graph KC order, then
    question ID.
  - `fundamentals` retrieval excludes DP/DIJK items (24 foundational items);
    `interview_ready` and unset preferences receive all 28.
  - Added `backend/tests/test_question_bank_day06.py` and updated
    `backend/tests/test_questions.py`; added Day 6 docs and updated content
    schema/architecture docs.
  - No BKT, diagnosis-algorithm, API, or database-schema changes.
- **Tests/commands run:**
  - `backend/.venv/bin/python -m pytest tests/ -q` -> **128 passed**.
- **Results:** All Day 6 acceptance criteria in
  `docs/requirements/day-06/acceptance-criteria.md` are checked.
- **Blocked / not done:** None for Day 6.
- **Known issues left open:**
  - 28 questions across 8 of 10 KCs. BIGO and TREE still have zero questions;
    DP/DIJK/GRAPH/HEAP have diagnostic items only (no guided/reassessment).
  - Ten-KC completion is still not measurable.
- **Next session:** Day 7 when specified.

### 2026-12-16 — Day 7 (backfilled)
- **Completed:**
  - Added `GET /api/diagnosis/{target_kc}`
    (`backend/app/api/diagnosis.py`), `DiagnosisResponse` schemas
    (`backend/app/schemas/diagnosis.py`), and the service adapter in
    `backend/app/services/diagnosis_service.py`; mounted the router under
    `/api`.
  - Bearer JWT protection returns 401 for missing/invalid/expired tokens;
    learner identity comes only from the JWT. Unknown/wrong-case targets return
    404. `fundamentals` learners requesting DP/DIJK receive 403.
  - Response exposes target label/counts (no raw probabilities), findings,
    reason codes, outcome, primary root, and recommended probes through the
    existing public question serializer (no answer keys). The GET is read-only.
  - Fixed the Day 5 target-evidence classification bug: target status now uses
    overall label/counts/conflicts via `classify_gap_state` instead of
    `last_correct`; BKT and labels were unchanged.
  - Added `backend/tests/test_diagnosis_api.py` (29 tests), updated diagnosis
    tests, added Day 7 docs, and updated architecture/assumption docs.
- **Tests/commands run:**
  - `backend/.venv/bin/python -m pytest backend/tests/test_diagnosis_api.py -q`
    -> **29 passed**.
  - `backend/.venv/bin/python -m pytest backend/tests/ -q` -> **165 passed,
    1 warning**.
- **Results:** All Day 7 acceptance criteria in
  `docs/requirements/day-07/acceptance-criteria.md` are checked. No automatic
  commit.
- **Blocked / not done:** None for Day 7.
- **Known issues left open:**
  - No frontend diagnosis UI yet (Day 8).
  - BIGO/TREE still have no questions; DP/DIJK/GRAPH/HEAP have diagnostic
    items only.
  - `frontend/node_modules/.vite/` changes stayed unstaged.
- **Next session:** Day 8 when specified.

### 2026-12-16 — Day 8
- **Completed:**
  - Inspected the repository, Day 7 API contracts, existing frontend client and
    React Flow usage, then returned a plan first. Applied the user's correction
    to the layout columns: ARR/BIGO/REC/STKQ (0), TREE/MEMO/GRAPH (1), HEAP/DP
    (2), DIJK (3), produced by longest-path layering over the canonical DAG.
  - Added read-only JWT-protected `GET /api/knowledge-graph`
    (`backend/app/api/knowledge_graph.py`, `backend/app/schemas/knowledge_graph.py`),
    mounted in `backend/app/main.py`, serving all 10 KCs and 9 edges
    (prerequisite -> dependent; `from`/`to` aliases; hard/soft) from
    `load_graph()`. Added `backend/tests/test_knowledge_graph.py` (7 tests).
  - Frontend graph, diagnosis, and probes use the existing `services/api.ts`
    client and existing `@xyflow/react` dependency. Added graph/diagnosis types
    in `frontend/src/types/index.ts` and helpers/display maps/layout in
    `frontend/src/lib/diagnosis.ts`.
  - Rewrote `frontend/src/components/knowledge-graph/KnowledgeGraph.tsx`:
    10 canonical nodes, 9 directed edges (hard solid, soft dashed), pan/zoom/fit
    controls, legend, status colours (confirmed red, suspected amber, rejected
    green, inconclusive neutral, unassessed grey), target marker, separate
    `NO BANK` limitation for `bank_missing`, and path highlighting.
  - Added `DiagnosisSummary.tsx` (outcome, target evidence kept separate from
    outcome, primary root, findings with distance/soft path/path/counts/plain
    reason text; no raw probabilities), `NodeDetails.tsx` (metadata,
    prerequisites/dependents, target/finding status and `bank_missing` note),
    and `DiagnosticProbes.tsx` (real public probes, MCQ and typed answers,
    fresh UUID `request_id` per attempt reused on retry, double-submit guard,
    409 resync, refresh after success).
  - Rewrote `frontend/src/pages/KnowledgeGraphPage.tsx` to load the graph and
    diagnosis from the API, guard stale responses with `AbortController` plus a
    sequence counter, show loading/error/empty states, and show a clear
    learning-track message for 403 without auto-switching target or track.
  - Added Day 8 styles in `frontend/src/index.css`; added
    `docs/requirements/day-08/{requirements,acceptance-criteria,out-of-scope}.md`;
    backfilled Days 5–7 in this log; updated `docs/architecture/OVERVIEW.md`
    and `README.md` endpoint list.
  - Left Day 5 diagnosis algorithm, BKT, grading, question bank, database
    schema, and LLM behavior unchanged. Left pre-existing generated
    `frontend/node_modules/` changes untouched and unstaged.
- **Tests/commands run:**
  - `cd backend && .venv/bin/python -m pytest tests/test_knowledge_graph.py -q`
    -> **7 passed, 1 warning**.
  - `cd backend && .venv/bin/python -m pytest tests/ -q` -> **172 passed,
    1 warning**.
  - `cd frontend && npm run build` -> `tsc -b` and `vite build` succeeded
    (JS 542.87 kB, CSS 66.86 kB; chunk-size warning only).
  - Headless Chromium walk against live Uvicorn on `127.0.0.1:8000` and Vite on
    `127.0.0.1:5173` with temporary learners: **30/30 checks passed** — graph
    render (10 nodes / 9 edges, 8 solid + 1 dashed), column order, legend,
    real DIJK diagnosis (`root_gap_confirmed`, primary root HEAP, target
    evidence separate), status styling/unassessed nodes, `NO BANK` limitation,
    no raw probabilities, details panel, real probe submission with exactly one
    request on double click, diagnosis refresh after submit, fundamentals 403
    message with no auto-switch, and honest no-evidence/no-probe state.
    Screenshot inspected for layout.
  - Temporary browser learners were deleted from the development database
    after the walk. No automatic commit.
- **Results:** All Day 8 acceptance criteria in
  `docs/requirements/day-08/acceptance-criteria.md` are checked.
- **Blocked / not done:** None for Day 8.
- **Known issues left open:**
  - No frontend unit-test framework exists; verification used the production
    build plus the headless Chromium walk (same as Days 3 and 4).
  - Graph layout is fixed longest-path layering; nodes are not draggable.
  - BIGO and TREE still have no questions; TREE reports `bank_missing`
    honestly when investigated.
  - `frontend/node_modules/` and `frontend/dist/` remain tracked build
    artifacts from earlier milestones (separate cleanup).
- **Next session:** Day 9 when specified.


### 2026-12-21 — Day 8 follow-up (learner-facing UX and probe order)
- **Completed:**
  - Reworked outcome and reason-code copy to use concept names and the agreed learner-facing language; unknown backend reason codes now use a safe generic explanation.
  - Distinguished missing diagnostic question pools from fully answered pools. A finding with zero answers displays "Not assessed yet"; an absent finding displays "Not checked for this diagnosis".
  - Removed raw KC/question identifiers from the learner-facing graph nodes, concept details, diagnosis findings and question UI.
  - Changed probe interaction to show only the first server-recommended question. Submission refreshes diagnosis and the next probe is taken from the new server response; learners cannot select a later question or reorder the investigation.
  - Removed duplicated answer counts from the concept-details panel and hide the question section when no recommended probes remain.
  - Changed confirmed-gap styling from red to muted ochre; no percentages are shown.
  - Aligned graph behavior with fixed curriculum-derived positions: nodes are not draggable; canvas pan, zoom and fit remain available.
- **Tests/commands run:**
  - `cd backend && .venv/bin/python -m pytest tests/ -q` -> **172 passed, 1 warning**.
  - `cd frontend && npm run build` -> TypeScript and Vite production build succeeded (JS 547.63 kB, CSS 67.32 kB; non-blocking chunk-size warning).
  - One-off Node assertions for evidence display, question availability, unknown-reason fallback, outcome wording and graph layout -> **20 passed**.
  - `git diff --check` -> passed.
- **Results:** Day 8 learner-facing copy and ordered probe interaction follow-up completed. No backend diagnosis/BKT logic, grading, question-bank content, database schema or dependencies changed.
- **Blocked / not done:** Headless browser walkthrough was not rerun during this follow-up. The prior Day 8 30/30 result remains historical verification, not a fresh result.
- **Known issues left open:** BIGO and TREE have no questions; the immersive full-viewport graph, collapsible sidebar and concept-to-lesson navigation are Day 9 work.
- **Next session:** Day 9 — immersive Knowledge Graph workspace and lesson navigation.


### 2026-12-21 — Day 9 implementation (parallel-agent integration)

- **Starting checkpoint:** committed Day 8 `0cc9996` on `feat/day08-diagnosis-frontend`; the main worktree was clean before the swarm began.
- **Agent setup:** four independent OpenCode sessions using the working `Muse Ember 1.1 Free` model, each in a separate Git worktree:
  - Shell/sidebar: `feat/day09-shell`.
  - Graph workspace/investigation: `feat/day09-graph`.
  - Concept library/routes: `feat/day09-library`.
  - Assessment investigation entry: `feat/day09-assessment`.
  - Integration: `feat/day09-immersive-learning-graph`.
- **Model availability:** Claude Code was installed but not authenticated. Gemini 3.1 Pro Preview was listed but Google returned a zero free-tier quota. Muse Ember 1.1 returned a successful smoke-test response and was used for all four agents.
- **Implemented in isolated Day 9 integration worktree:**
  - AppShell supports default/workspace modes, a desktop sidebar toggle and a mobile overlay drawer with backdrop, Escape and navigation-close behaviour. Sidebar Learn points to `/learn`.
  - Knowledge Graph uses a full workspace layout and keeps the canonical graph data/layout. Normal node selection opens `/learn/:conceptId`; ordinary curriculum mode does not call diagnosis. Nodes remain fixed, keyboard-operable, and the normal legend is structural only.
  - Graph viewport and last-opened concept are stored in a versioned, learner-scoped sessionStorage record. The graph navigation state returns the learner to the previous graph history entry.
  - Diagnosis is an explicit `?investigate=KC_ID` mode. The query target is validated against the loaded graph before diagnosis; diagnosis components are lazy-loaded and are not rendered in ordinary curriculum mode.
  - The existing Day 8 summary/probe flow is retained in investigation mode.
  - Protected `/learn` displays the canonical concept library from the graph API. `/learn/:conceptId` shows real concept metadata and graph-derived prerequisites/dependents with an honest lesson-not-connected state; invalid IDs show a not-found state. The generic assessment CTA was removed.
  - Assessment feedback exposes a secondary investigation action only after an incorrect answer labelled `needs_practice` or `unclear`; it navigates only after an explicit learner click.
  - Product Brief and README were rewritten to describe the learning-first, DSA-only MVP without claiming that planned features already exist. Day 9 requirements, acceptance criteria and out-of-scope documents were added.
- **Verification performed on the integrated worktree:**
  - `./node_modules/.bin/tsc -b --noEmit` — passed.
  - `vite build --outDir ../validation-dist` — passed (JS 549.86 kB; CSS 71.09 kB; lazy diagnosis chunks emitted; non-blocking >500 kB chunk warning).
  - `git diff --check` — passed.
  - The integration build reused the existing Linux native optional packages via symlinks inside the ignored integration worktree node_modules. No packages were installed or upgraded.
- **Verified after implementation:** 172 backend tests passed; integrated TypeScript and Vite production build passed; Chromium walkthrough covered all 10 concept routes, concept library, unknown concept, investigation valid/invalid paths, assessment evidence gating and handoff, desktop/tablet/mobile sidebar, graph context restore, and Enter/Space node activation. No runtime exceptions were observed. See `docs/requirements/day-09/verification-report.md`.
- **Repository safety:** no Day 9 commit was made. The original Day 8 branch remains unchanged. The integrated patch was copied into the primary checkout on new branch `feat/day09-immersive-graph`; agent worktrees remain under the ignored `.agent-worktrees/` directory for review.
- **Known limitations:** the main frontend JS bundle remains above Vite's 500 kB warning threshold. Full lesson content, lesson API, guided learning, recommendations, Roadmap generation and dashboard/progress/resource integration remain later milestones.
- **Final manual checks completed:** Preferences display, sidebar navigation, logout/session clearing, React Flow canvas pan, zoom in/out, Fit View, tablet investigation layout, graph and concept-page error/retry paths, ordered diagnostic probe interaction, network-failure retry with the same UUID, 409 resynchronisation, and Fundamentals-track 403 messaging. All Day 9 acceptance criteria are checked in `docs/requirements/day-09/acceptance-criteria.md`; evidence is in `verification-report.md`.


### 2026-12-22 — Day 9 curriculum graph redesign (single-worktree implementation)

- **Approach:** Implemented directly on `feat/day09-immersive-graph`. No agents, deployment, commit, or changes outside the project.
- **Curriculum model:**
  - Added four validated curriculum stages: Concrete foundations; Reasoning and structural models; Specialized structures and techniques; Applied algorithms.
  - Big-O is introduced after concrete foundations, marked cross-cutting, and deliberately has no prerequisite edges.
  - Revised the nine relationships to five required and four helpful. Helpful routes include Arrays/Memoization to DP and Heap to Dijkstra; these are not gates.
  - The API now serves KC cross-cutting metadata and stage definitions alongside the graph.
  - Diagnosis now preserves uncertainty when only a helpful path has evidence; optional links cannot be reported as required root causes.
- **Frontend:**
  - Replaced the prior fixed topological row map with a stage-band graph canvas using the canonical API relationships only.
  - Added a restrained cream/ink/olive visual language, explicit solid/dashed legend, Graph/List view switch, concept inspector, relationship rationales, and explicit View concept / Investigate actions.
  - Selecting a concept keeps the learner on the graph and updates the inspector; diagnosis stays deliberate and lazy-loaded.
  - Big-O is shown separately as a cross-cutting card without connection handles or edges.
- **Progression limitation:** Stage bands are curriculum groupings, not enforced completion locks. Lesson publication, guided/reassessment coverage, learner activity state, and validated evidence thresholds are not ready to support honest hard locks.
- **Verification:**
  - Full backend suite after updating old expectations: **172 passed, 1 Starlette/httpx deprecation warning**.
  - Focused staged graph/diagnosis suite: **57 passed** before the final additional graph-validator tests.
  - Frontend `tsc -b --noEmit`: passed.
  - Vite production build: passed; existing >500 kB JS chunk warning remains.
  - `git diff --check`: passed before the final added graph tests and documentation updates; rerun final check before sign-off.
  - Live authenticated desktop browser screenshot confirms staged graph, 5 required links, 4 helpful links, Big-O without edges, and the concept inspector. The backend had to be restarted to load its new schema after the first stale-process 500 response.
- **Still to verify:** rerun the new graph-stage validator tests and full suite; rerun final typecheck/build/diff check; confirm node selection, Graph/List toggle and investigation action against refreshed browser state; mobile visual QA remains outstanding.


### 2026-12-22 — Day 9 curriculum graph v2 final verification

- The final full backend suite (including stage-partition validation and cross-cutting-edge rejection tests) passed: **175 passed, 1 existing Starlette/httpx deprecation warning**.
- Final frontend TypeScript check passed.
- Final Vite production build passed (main JS 556.49 kB, CSS 84.45 kB; existing >500 kB main chunk warning).
- `git diff --check` passed after the roadmap whitespace correction.
- Authenticated desktop browser rendering was visually checked after the graph spacing and edge-routing refinements. The visible graph uses only the canonical nine relationships; Big-O is offset in its own cross-cutting slot.
- A Playwright interaction walkthrough was prepared but Desktop Commander requires user approval for the command because it creates and cleans up a disposable QA learner. It has not been executed or counted as passed. Physical pointer QA and mobile QA remain open.
- Stage completion locking remains intentionally unimplemented until published lessons, learner activity state, full question coverage and validated evidence thresholds exist.

- Follow-up after initial Day 9 v2 entry: Playwright was run with a mocked auth/graph/diagnosis API (no test account or DB writes). 17 browser UI assertions passed, including graph rendering, selection/inspector, Graph/List, explicit diagnosis and mocked 403, closing investigation, concept route, 390px List fallback and absence of runtime exceptions. Browser screenshots were visually inspected. The earlier note that pointer/mobile UI checks were outstanding is superseded by this result.

### 2026-12-22 — Day 9 consolidation, verification and checkpoint

- **Consolidation:** Reviewed all five separate Day 9 task worktrees against the primary `feat/day09-immersive-graph` implementation. The active branch already contained the current graph, inspector, concept library and full shell implementation; the older graph/library/shell variants conflicted with the approved interaction and navigation design and were not imported. Carried over the assessment KC label detail (`primary_kc`) from the assessment task diff.
- **Repository safety:** Saved binary patches and untracked-file archives for the primary checkout and all five task worktrees under `/tmp/akademos-day09-backup/` before cleanup. Kept the current Day 9 branch and left Day 8, Day 10 and `main` branches untouched.
- **Verification:** Full backend suite: **175 passed**, 1 existing Starlette/httpx deprecation warning. Frontend TypeScript check and Vite production build passed. `git diff --check` passed. The existing main JavaScript chunk size warning (>500 kB) remains non-blocking.
- **Checkpoint:** The consolidated Day 9 implementation was committed on `feat/day09-immersive-graph`. Redundant local Day 9 worktrees and their corresponding local branches were removed after backup and review.
