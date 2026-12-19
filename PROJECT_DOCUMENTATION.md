# Akademos Project Documentation

## 1. Overview

Akademos is an adaptive Data Structures and Algorithms (DSA) learning platform for computer science students. It combines a canonical 13-module DSA curriculum with prerequisite-aware diagnosis, Bayesian Knowledge Tracing (BKT), and a curriculum-aware adaptive engine that tells a learner what to study next and why.

The core learning loop:

1. A learner creates an account and saves learning preferences (scope, daily minutes, available days, optional target date).
2. The learner answers validated assessment questions. Answers are graded on the server and update the learner's BKT state for the primary knowledge component (KC).
3. The adaptive engine combines the canonical curriculum hierarchy with that existing mastery evidence.
4. Hard prerequisite edges determine which KCs are eligible; soft edges provide context without locking.
5. Dashboard, Roadmap, Knowledge Graph, Learn and Progress screens present the resulting plan and evidence.
6. After new assessment evidence, the next eligible concept, locks, module statuses and roadmap regenerate from the updated state.

This document reflects the current Day 9 architecture. It supersedes the earlier draft documentation that described in-memory mock data and a SQL-only demo.

## 2. Current Architecture

### Backend (`backend/`)

- **Framework:** FastAPI + Pydantic; entrypoint `app/main.py`.
- **Database:** PostgreSQL via SQLAlchemy 2 and Psycopg 3 (`app/database.py`). SQLite and other backends are rejected at configuration time.
- **Auth:** Argon2 password hashing (`pwdlib[argon2]`) and HS256 JWTs (`PyJWT`). Active endpoints resolve the learner from the verified JWT `sub` claim.
- **Content:**
  - Legacy Day 1–8 DSA graph and question bank under `backend/content/` (10 KCs, 9 edges, 28 questions across 8 KCs), loaded by `app/content/`.
  - Canonical Day 9 DSA curriculum in `app/curriculum/` (13 modules, 61 KCs, 99 prerequisite edges), validated, persisted to PostgreSQL, and seeded idempotently.
- **Algorithms:** pure BKT (`app/algorithms/bkt.py`), plain-language labels (`app/algorithms/labels.py`), prerequisite diagnosis (`app/algorithms/diagnosis.py`), graph utilities including deterministic Kahn topological sort and cycle detection (`app/algorithms/graph.py`).
- **Services/routers:** auth, onboarding, assessments, diagnosis, curriculum; legacy learner/roadmap/resource service code remains including canonical DSA integration, but its header-authenticated router (`app/api/routes.py`) is intentionally not mounted.

### Frontend (`frontend/`)

- **Framework:** React 19 + TypeScript + Vite, React Router, TanStack Query, React Flow, Tailwind CSS (base styling plus custom `src/index.css`).
- **HTTP:** single fetch wrapper `src/services/api.ts` (base URL from `VITE_API_URL`, bearer token injection, typed errors); curriculum wrappers in `src/services/curriculum.ts`.
- **Routing:** protected routes for onboarding, assessment, dashboard, roadmap, knowledge graph, learn, progress and resources; public landing/login.
- **Data:** no hardcoded curriculum and no mock learner fallbacks. Pages show loading, error/retry, and empty states.

## 3. Canonical DSA Curriculum (Day 9)

| Property | Value |
|---|---|
| Curriculum key / version | `dsa` / `day9-v1` |
| Source of truth | `backend/app/curriculum/dsa_curriculum.py`, `backend/app/curriculum/dsa_prerequisites.py` |
| Hierarchy | module → topic → subtopic → knowledge component (KC) |
| Modules | 13 (fixed order, from Programming / DSA Foundations through Advanced Problem-Solving Patterns) |
| Topics / subtopics / KCs | 31 / 56 / 61 |
| Proficiency framework | L1 Recognise, L2 Understand, L3 Implement, L4 Apply, L5 Optimise |
| Fundamentals scope | 57 KCs across all 13 modules, target depths L1–L3, 1,765 min, 30 topics / 53 subtopics / 90 in-scope edges |
| Interview Ready scope | 61 KCs across all 13 modules, target depths L3–L5, 1,935 min, 31 topics / 56 subtopics / 99 edges |
| Interview-only extensions | `TREE_LCA`, `DIJK`, `GRAPH_MST`, `DP` |
| Prerequisite graph | 99 edges (77 hard, 22 soft), 4 roots (`BIGO`, `REC`, `FOUND_MEMORY`, `ARR`), acyclic |
| Legacy mapping | 10 existing KCs preserved: 8 REUSE, 2 EXPAND (`REC`, `MEMO`), 51 ADD |
| Machine-readable export | `docs/curriculum/dsa_curriculum.json` |

Each KC defines a stable uppercase key, name, description, one or more observable objectives, domain, difficulty, estimated minutes, `fundamentals_depth` (L1–L3 or null), `interview_ready_depth` (L3–L5 or null), and scopes. The validator enforces:

- exactly 13 modules in the required order; unique stable keys at every level; non-empty descriptions/objectives;
- both scopes share one catalog; every module has Fundamentals KCs; Fundamentals depths are L1–L3; Interview Ready depths are L3–L5; a KC in Fundamentals must also be in Interview Ready with depth ≥ Fundamentals depth;
- legacy 10-KC mapping consistency (key, name, legacy objective preserved, classification counts);
- prerequisite edges have known endpoints, no self edges, no duplicate pairs, non-empty rationale, type `hard`/`soft`; catalog declaration order is a valid topological order; graph is acyclic.

Both **target depth** (instructional) and **mastery** (BKT evidence) are deliberately distinct concepts. Target depths never imply or change mastery.

## 4. Adaptive Engine and Mastery

Mastery remains the single Day 1 BKT model and existing labels; Day 9 adds no second mastery system and changes no BKT parameters. Evidence is read from `bkt_state` keyed by `kc_id == concept_key`.

Status mapping:

| Evidence condition | `mastery_label` | `mastery_status` |
|---|---|---|
| No state or zero answers | `no_evidence` | `not_started` |
| Label `looks_solid` | `looks_solid` | `mastered` |
| Label `needs_practice` | `needs_practice` | `weak` |
| Other answer-backed label (e.g. `unclear`) | unchanged | `learning` |

Eligibility:

- `hard_prerequisites_met`: all in-scope hard prerequisites are mastered.
- `soft_prerequisites_met`: informational only; soft edges never gate.
- `locked`: hard prerequisites unmet and not mastered.
- `eligible`: hard prerequisites met and not mastered.
- Mastered KCs are never next.

Next-concept priority (`backend/app/curriculum/adaptive.py`):

1. Eligible **weak** KCs (`needs_practice`) — lower internal `p_known` first, then curriculum order.
2. Eligible **learning** (attempted, not mastered) KCs — lower internal `p_known` first, then curriculum order.
3. Eligible **not started** KCs — more in-scope hard dependents unlocked first, then curriculum order.

A weak/attempted KC with unmet hard prerequisites stays locked and is not recommended. If all in-scope KCs are mastered (or none eligible), `next_concept` is `null`. Progress is computed live from current BKT state, so submitting an assessment answer updates the next recommendation and unlocks on the next fetch. `p_known` is used only internally for ordering and is never serialized.

The pure engine is consumed by `app/services/curriculum_service.py` for `/api/curriculum/progress`. The legacy `app/services/adaptive_service.py` also uses canonical DSA rows for DSA learners without uploaded material (replacing the former generic five-stage scaffold), resolves canonical prerequisites from curriculum edges for roadmap computation, and never writes mastery onto canonical `Concept` rows. Non-DSA and uploaded-resource paths remain supported.

## 5. Database Model and Migrations

### Core tables

| Table | Purpose |
|---|---|
| `users` | Learner account (`email` unique, Argon2 `password_hash`) |
| `learner_preferences` | One onboarding record per learner: `desired_depth` (`fundamentals`/`interview_ready`), daily minutes, available days (JSONB), nullable `target_date`; deprecated goal/proficiency columns kept nullable |
| `responses` | One accepted answer per learner/question with request idempotency and server grading result |
| `bkt_state` | One current BKT state per `(user_id, kc_id)`; the sole mastery source |
| `bkt_trace` | Immutable per-response BKT update record |
| `concepts` | Knowledge components; extended in Day 9 with canonical metadata (`is_canonical`, `module_key`, `topic_key`, `subtopic_key`, `domain`, `objectives`, `estimated_minutes`, `fundamentals_depth`, `interview_ready_depth`, `scopes`, `order_index`) |
| `curriculum_modules`, `curriculum_topics`, `curriculum_subtopics` | Canonical hierarchy with unique keys, ordering, FKs with cascade |
| `curriculum_prerequisites` | Canonical typed edges (`hard`/`soft`) with rationale, unique pair, no-self check, edge-type check |
| Legacy tables (`students`, `assessments`, `assessment_questions`, `assessment_results`, `roadmap_items`, `mastery_breakdowns`, `progress_snapshots`, `resources`, `learning_sessions`, `concept_prerequisites`) | Retained for legacy service code and tests; legacy router unmounted |

### Migration and seeding

- **Startup path:** `init_db()` runs `Base.metadata.create_all`, then `apply_startup_migrations` (additive `ALTER TABLE`/`CREATE INDEX IF NOT EXISTS` for existing databases), then `ensure_curriculum_seeded`.
- **Seed behavior:** idempotent upsert by natural keys; preserves row IDs; adopts an existing legacy `Concept` row with the same `concept_key` in place (preserving id, `student_id`, mastery/status) rather than duplicating; removes stale edges; never touches users/preferences/responses/BKT state/traces.
- **Alembic:** revision `20261218_day09_curriculum` (down_revision `20261003_scope_concepts_to_learners`) mirrors the Day 9 schema changes and cleanly reverses them. `alembic/env.py` imports all models and pre-creates `alembic_version` at `VARCHAR(64)` only if missing (needed because a pre-existing revision id is 33 chars).
- Detailed schema and verified migration steps: `docs/curriculum/DATABASE_AND_MIGRATIONS.md`.

## 6. API Surface

All routes are under `/api` except `/health`. Active endpoints require `Authorization: Bearer <token>` unless noted.

| Group | Endpoints | Notes |
|---|---|---|
| Health | `GET /health` | Public liveness |
| Auth | `POST /api/auth/signup`, `POST /api/auth/login`, `GET /api/auth/me` | Signup/login public; JWT returned |
| Onboarding | `GET /api/onboarding`, `PUT /api/onboarding` | JWT; strict payload validation; preferences are self-report |
| Assessments | `GET /api/assessments`, `POST /api/assessments/submit` | JWT; first unseen question in legacy KC order; server grading; idempotent `request_id`; fundamentals accounts skip DP/DIJK |
| Diagnosis | `GET /api/diagnosis/{target_kc}` | JWT; read-only prerequisite diagnosis; fundamentals DP/DIJK → 403 |
| Curriculum | `GET /api/curriculum`, `/api/curriculum/modules`, `/api/curriculum/modules/{module_id}`, `/api/curriculum/concepts/{concept_key}`, `/api/curriculum/graph`, `/api/curriculum/progress` | JWT; optional `scope` query (`fundamentals`/`interview_ready`); invalid scope → 422; unknown/out-of-scope module/concept → 404 |

Curriculum API details (fields, scope behavior, errors, progress semantics) are in `docs/curriculum/CURRICULUM_API.md`. Catalog endpoints are independent of learner progress and identical across learners; `/progress` is read-only and exposes qualitative labels/statuses and answer counts but no raw probabilities or legacy numeric mastery fields.

The legacy router (`app/api/routes.py`) that used the `X-Student-ID` header is **not mounted**; requests to those legacy paths do not resolve, and curriculum endpoints reject header-only authentication with 401.

## 7. Frontend Experience

| Route | Screen | Data source |
|---|---|---|
| `/` | Landing | public |
| `/login` | Login | auth API |
| `/onboarding`, `/onboarding/complete` | Learning preferences and completion summary | onboarding API |
| `/dashboard` | Overview metrics, next eligible concept, weak concepts, assessment entry | default-scope progress |
| `/roadmap` | Scope toggle, adaptive recommendation, weak concepts, full expandable module → topic → subtopic → KC hierarchy with target depths, minutes, locks/up-next, Learn links | progress API |
| `/knowledge-graph` | Scope toggle, React Flow layered graph from real edges (solid hard, dashed soft), node status/locked/up-next styling, click to Learn | graph + progress APIs |
| `/learn` | Redirects to next eligible concept (fallback first concept) | progress API |
| `/learn/:conceptId` | Breadcrumbs, description, objectives, per-scope target depths, typed prerequisites/dependents with rationale and mastery badges, evidence summary, lock/eligibility message, 404 handling | concept + progress APIs |
| `/progress` | Scope toggle, summary metrics, weak concepts, module progress bars and expandable per-KC mastery labels | progress API |
| `/assessment`, `/assessment/:assessmentId` | Diagnostic assessment flow | assessments API |
| `/resources` | Resources placeholder screen (upload/indexing not connected yet) | none |

The scope toggle passes an explicit `scope` query override for the current page; it does not persist a new preference. Onboarding remains the place to change the saved learning track. No numeric mastery percentages or raw probabilities are rendered.

## 8. Setup and Running

### Prerequisites

- PostgreSQL at `127.0.0.1:5433` (project target PostgreSQL 16) with non-superuser role `akademos_app` and databases `akademos` and `akademos_test`.
- Python 3.11+ environment (verified locally with Python 3.14) and Node 20+ (verified with Node 22).

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set DATABASE_URL, TEST_DATABASE_URL, JWT_SECRET_KEY
cd ..
backend/.venv/bin/pytest -q backend/tests
cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Optional deployment migration: `cd backend && .venv/bin/alembic upgrade head`.

### Frontend

```bash
cd frontend
npm install
npm run dev
npm run build
```

Set `VITE_API_URL=http://localhost:8000` in `frontend/.env` if the API is not on the default URL.

## 9. Verification and Test Coverage

- **Backend:** `backend/.venv/bin/pytest -q backend/tests` → **234 passed** (165 pre-existing Day 1–8 tests + 69 new Day 9 tests; one third-party Starlette/httpx deprecation warning).
- **Day 9 test modules:**
  - `test_curriculum_catalog.py` — catalog counts/order/keys, objectives/depths, five proficiency levels, scope rules, legacy 10-KC preservation/mapping, legacy 9 edges verbatim, DAG validity/cycles, validator negative cases.
  - `test_curriculum_adaptive.py` — fresh learner next concept, scope validation, labels/statuses, weak prioritisation, locked weak concepts, soft non-gating/multi-hard prerequisites, priority tiers, regeneration after mastery, all-mastered `null`, out-of-scope evidence isolation, no raw probabilities, input immutability.
  - `test_curriculum_seed.py` — startup seeds full catalog, idempotent row IDs, preserves learner assessment history/BKT/preferences, adopts legacy `ARR` row preserving id/student_id/mastery/status, lazy auto-seed after table wipe, migration helper idempotence and Alembic head chain.
  - `test_curriculum_api.py` — JWT 401 on all six endpoints (incl. header-only auth), 404 unknown/out-of-scope, 422 invalid scope, overview metadata and counts, cross-learner catalog identity/read-only catalog, module list/detail/fundamentals filtering, concept detail objectives/prereqs/dependents, graph typed edges/scope filter, progress defaults/preferences/query override, BKT-driven mastery and post-assessment regeneration, weak eligible vs locked weak, scope filtering of interview extensions, absence of raw probabilities/legacy numeric fields.
  - `test_adaptive_service_canonical.py` — canonical DSA fallback scope selection and no per-learner copies, roadmap canonical rows/durations, diagnostic/progress never mutate canonical rows, non-DSA and uploaded-resource paths preserved.
- **Alembic:** disposable fresh DB verified `upgrade head` → `downgrade -1` → `upgrade head` with expected tables/columns created and removed.
- **Frontend:** `cd frontend && npm run build` (`tsc -b && vite build`) succeeded; Vite emits only its standard large-chunk advisory. No frontend unit-test framework exists in this repository.
- **Environment note:** verification ran against the isolated local PostgreSQL 18 instance on port 5433; PostgreSQL 16 itself was not separately exercised here.

Full details and requirement traceability are in `docs/curriculum/DAY9_IMPLEMENTATION_REPORT.md`.

## 10. Design Principles and Boundaries

- **No second mastery system.** BKT remains authoritative; curriculum target depths are instructional only; curriculum API progress is read-only.
- **Single canonical curriculum.** Both scopes reference the same 13-module catalog with different KC inclusion/target depths; no duplicated curriculum in frontend or database seed copies.
- **Real educational dependencies.** Hard/soft edges are explicit, rationaled and validated acyclic; no next-concept chaining, no prerequisite inferred solely from order, soft edges never gate.
- **No destructive migration.** Existing learner data, legacy KC identity/mastery and legacy graph/questions are preserved; legacy KC rows are adopted in place.
- **No silent fallbacks or fake mastery.** Unattempted KCs report no evidence; errors and loading states are explicit; raw probabilities and answer keys never reach learners.
- **Security.** Active endpoints require JWT bearer tokens and resolve learners from the token; the legacy header-auth router remains unmounted.
- **Scope of this release.** All 13 modules at Fundamentals plus selected Interview Ready extensions (`TREE_LCA`, `DIJK`, `GRAPH_MST`, `DP`). Advanced topics such as segment/Fenwick trees, heavy-light decomposition, network flow, advanced geometry, suffix arrays, persistent structures and advanced number theory/FFT are deferred and listed in the syllabus. Only 8 of 61 KCs currently have assessment questions; the remaining KCs await authored questions and honestly report no evidence.

## 11. Documentation Index

- `README.md` — quick start, endpoints and project overview
- `docs/curriculum/DSA_CURRICULUM_SYLLABUS.md` — full syllabus (every module/topic/subtopic/KC/objective/depth/prerequisite)
- `docs/curriculum/dsa_curriculum.json` — machine-readable export
- `docs/curriculum/EXISTING_KC_MAPPING.md` — legacy mapping report
- `docs/curriculum/PREREQUISITE_GRAPH.md` — graph summary, roots/branching, full edge list
- `docs/curriculum/DATABASE_AND_MIGRATIONS.md` — schema, seed and Alembic details
- `docs/curriculum/CURRICULUM_API.md` — API contracts
- `docs/curriculum/ADAPTIVE_INTEGRATION.md` — adaptive engine and legacy service integration
- `docs/curriculum/DAY9_IMPLEMENTATION_REPORT.md` — implementation report and test results
- `docs/architecture/OVERVIEW.md`, `docs/architecture/CONTENT_SCHEMAS.md` — architecture/schema context
- `docs/architecture/adr/` and `docs/requirements/` — historical decisions and milestone requirements
