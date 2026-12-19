# Akademos — Architecture Overview (Current MVP)

## Logical components
- **Frontend:** React + TypeScript + Vite application (`frontend/`). Day 3 wired
  it to the auth and assessment APIs through a single `fetch` client; Day 4 adds
  authenticated onboarding; Day 9 connects Dashboard, Roadmap, Knowledge Graph
  (React Flow), Learn and Progress to the curriculum APIs through TanStack Query.
  There is no mock learner data or hardcoded curriculum in the frontend.
- **API/backend:** Python + FastAPI (`backend/app/main.py`).
- **Persistence:** SQLAlchemy + **PostgreSQL 16** via Psycopg 3 (`backend/app/database.py`, configured by `DATABASE_URL`). Day 2 supersedes the Day 1 SQLite default; SQLite is rejected at configuration time. Day 9 adds canonical curriculum tables and additive `concepts` metadata columns (startup helper + Alembic revision `20261218_day09_curriculum`).
- **Content:** Legacy Day 1–8 version-controlled JSON under `backend/content/` (`graph.json` with 10 KCs / 9 edges and 28 questions across 8 KCs), loaded and validated by `backend/app/content/`. Day 9 canonical curriculum lives in `backend/app/curriculum/dsa_curriculum.py` and `dsa_prerequisites.py` (13 modules / 31 topics / 56 subtopics / 61 KCs / 99 edges), validated, exported to `docs/curriculum/dsa_curriculum.json`, and seeded into PostgreSQL.
- **Graph validation:** Standard-library DFS cycle detection for the legacy graph (`backend/app/content/graph.py`); pure graph utilities `bfs`, deterministic `top_kahn_order` and `find_cycle` in `backend/app/algorithms/graph.py` validate the Day 9 curriculum DAG (NetworkX was not added).
- **Learner model:** pure BKT functions (`backend/app/algorithms/bkt.py`) and explicit plain-language labels (`backend/app/algorithms/labels.py`). Persisted evidence lives in `bkt_state` and `bkt_trace`; Day 9 adds no second mastery system and changes no BKT parameters.
- **Curriculum-aware adaptive engine (Day 9):** pure `backend/app/curriculum/adaptive.py` + `backend/app/services/curriculum_service.py`. Eligibility is gated by hard prerequisites only; weak/in-progress/untouched priority tiers; progress is read-only and derives labels from `bkt_state` only.
- **Curriculum APIs (Day 9):** six JWT-protected endpoints under `/api/curriculum` (`backend/app/api/curriculum.py`, schemas in `backend/app/schemas/curriculum.py`). Catalog endpoints are identical for every learner and independent of progress; `/progress` combines catalog with the authenticated learner's existing BKT evidence.
- **Authentication:** Argon2 password hashing via `pwdlib[argon2]` and signed HS256 JWT access tokens via PyJWT (`backend/app/services/auth_service.py`, `backend/app/api/auth.py`).
- **Assessment APIs:** authenticated next-question retrieval and server-side answer submission (`backend/app/api/assessments.py`, `backend/app/services/assessment_service.py`).
- **Onboarding API:** authenticated retrieval and upsert of self-reported learner preferences (`backend/app/api/onboarding.py`, `backend/app/services/onboarding_service.py`). Preferences are separate from BKT evidence.
- **Diagnosis API (Day 7):** authenticated, read-only prerequisite diagnosis (`backend/app/api/diagnosis.py`, `backend/app/schemas/diagnosis.py`, adapter in `backend/app/services/diagnosis_service.py`) over the unchanged Day 5 pure engine (`backend/app/algorithms/diagnosis.py`).
- **Pre-existing modules preserved from `title`:** the legacy learner/roadmap/resource models, routers, services, schemas, and repeated `alembic/` directory remain in the repository, but the legacy router is **no longer mounted** (see the Day 3 security follow-up below). Day 2 does not build on their diagnosis/recommendation behavior.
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
| Learner preferences model | `backend/app/models/learner_preferences.py` |
| Day 9 canonical curriculum catalog / edges | `backend/app/curriculum/dsa_curriculum.py`, `dsa_prerequisites.py` |
| Day 9 validator / seed / adaptive engine | `backend/app/curriculum/curriculum_validator.py`, `curriculum_seed.py`, `adaptive.py` |
| Day 9 curriculum models / startup migration / Alembic revision | `backend/app/models/curriculum.py`, `app/models/concept.py`, `app/migrations.py`, `backend/alembic/versions/20261218_day09_curriculum.py` |
| Day 9 curriculum APIs / service / schemas | `backend/app/api/curriculum.py`, `app/services/curriculum_service.py`, `app/schemas/curriculum.py` |
| Day 9 frontend curriculum client / pages | `frontend/src/services/curriculum.ts`, `lib/curriculum.ts`, `pages/{Dashboard,Roadmap,KnowledgeGraphPage,Learn,Progress}.tsx` |
| Day 9 curriculum documentation | `docs/curriculum/` (syllabus, JSON catalog, mapping, graph, DB, API, adaptive, report) |
| Authentication router & bearer dependency | `backend/app/api/auth.py` |
| Assessment router | `backend/app/api/assessments.py` |
| Assessment grading, selection, BKT transaction | `backend/app/services/assessment_service.py` |
| Public assessment schemas | `backend/app/schemas/assessment.py` |
| Onboarding router / service / schemas | `backend/app/api/onboarding.py`, `backend/app/services/onboarding_service.py`, `backend/app/schemas/onboarding.py` |
| Pure prerequisite diagnosis engine | `backend/app/algorithms/diagnosis.py` |
| Diagnosis router / schemas / service adapter | `backend/app/api/diagnosis.py`, `backend/app/schemas/diagnosis.py`, `backend/app/services/diagnosis_service.py` |
| Canonical graph JSON | `backend/content/graph.json` |
| Graph loader & DFS cycle validator | `backend/app/content/graph.py` |
| Question JSON bank (28 items across 8 KCs: original `REC`, `MEMO`, `ARR`, `STKQ`; Day 6 diagnostic-only `DP`, `DIJK`, `GRAPH`, `HEAP`) | `backend/content/questions/` |
| Question loader & validator | `backend/app/content/questions.py` |
| Shared frontend HTTP client | `frontend/src/services/api.ts` |
| Frontend session storage | `frontend/src/services/session.ts` |
| Auth provider / token verification | `frontend/src/context/AuthContext.tsx` |
| Route guard | `frontend/src/components/auth/ProtectedRoute.tsx` |
| Mastery label display | `frontend/src/components/ui/MasteryLabel.tsx` |
| Connected assessment UI | `frontend/src/pages/Assessment.tsx` |
| Connected onboarding UI | `frontend/src/pages/Onboarding.tsx`, `frontend/src/pages/OnboardingComplete.tsx` |
| PostgreSQL integration tests | `backend/tests/` and `backend/tests/conftest.py` |

## Persistence model (Day 2)

| Table | Purpose | Key constraints |
|---|---|---|
| `users` | Learner account | unique `email`; Argon2 `password_hash`; timezone-aware `created_at` |
| `responses` | One accepted answer | unique `(user_id, request_id)` for idempotency; unique `(user_id, question_id)` so a question is answered once; FK to `users` |
| `bkt_state` | One current state per learner/KC | unique `(user_id, kc_id)`; probability/count checks; FK to `users` |
| `bkt_trace` | One immutable evidence record per response | unique `response_id`; FK to `responses` and `users`; prior/updated probability, label, parameter version |
| `learner_preferences` | One self-reported onboarding record per learner | unique `user_id`; FK to `users` with cascade; JSONB day list; canonical-value, 10–480 minute and array checks; nullable `target_date DATE`; deprecated goal/proficiency columns preserved nullable |
| `concepts` (Day 9 extension) | Canonical KC rows (`is_canonical=true`) and preserved legacy learner rows | additive nullable columns: `module_key`, `topic_key`, `subtopic_key`, `domain`, `objectives`, `estimated_minutes`, `fundamentals_depth`, `interview_ready_depth`, `scopes`, `order_index`; `is_canonical` not null default false; curriculum/order indexes |
| `curriculum_modules`, `curriculum_topics`, `curriculum_subtopics` | Canonical module → topic → subtopic hierarchy | unique slug keys; ordered; topic→module and subtopic→topic FKs with cascade |
| `curriculum_prerequisites` | Canonical typed prerequisite edges | unique `(from_concept_key, to_concept_key)`, no-self and `edge_type IN ('hard','soft')` checks; rationale required |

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
4. `GET /api/assessments` selects the first unseen question in curriculum order
   (graph KC declaration order, then question ID). Learners whose saved
   `desired_depth` is `fundamentals` skip DP/DIJK items; `interview_ready` and
   unset preferences receive the full bank. The public serializer excludes answer
   keys, accepted variants, explanations, and misconception metadata.
5. `POST /api/assessments/submit` grades on the server, loads/locks the learner's
   primary-KC BKT state, calls the unchanged Day 1 `update_bkt`, applies the Day 1
   label function, and writes the response, state, and trace in one transaction.
6. Identical request-ID retries return the stored result. Changed payloads with the
   same request ID, and new request IDs for an answered question, return HTTP 409.

## Diagnosis API flow (Day 7)

1. `GET /api/diagnosis/{target_kc}` requires the same bearer dependency as the
   assessment and onboarding routes; missing, invalid, or expired tokens return
   HTTP 401. The learner is always taken from the JWT `sub` claim.
2. The target is validated against the graph KC IDs (unknown/wrong case → 404).
   `fundamentals` learners requesting DP or DIJK receive 403; foundational
   targets remain available. Unset, `interview_ready`, and legacy stored
   `advanced` preferences allow full-graph targets.
3. The service adapter builds evidence from the learner's persisted responses
   and BKT states, invokes the unchanged Day 5 algorithm, and serializes the
   result. Outcomes such as `insufficient_evidence` are ordinary HTTP 200
   results, not errors.
4. Recommended probe IDs are mapped through the existing `to_public_question`
   serializer, so no answer key, explanation, misconception, or review metadata
   is exposed. No diagnosis state is persisted and the GET performs no writes.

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

## Day 3 frontend integration boundary
Day 3 connects the existing React application to the Day 2 contracts:

1. `frontend/src/services/api.ts` is the only HTTP client. It reads
   `VITE_API_URL`, attaches `Authorization: Bearer <token>` to protected
   requests, and throws a typed `ApiError` carrying the HTTP status and FastAPI
   `detail`. It never returns fallback data.
2. `frontend/src/context/AuthContext.tsx` derives authentication from the stored
   token plus `GET /api/auth/me`. A 401 on a protected request clears the token
   and redirects to `/login` once; network and 5xx failures keep the token and
   display an error; failed login credentials stay on the login page.
3. `frontend/src/pages/Assessment.tsx` fetches the next unseen question, submits
   one answer with a UUID `request_id` (reused on retry, regenerated per new
   question), and renders server-graded feedback, the mastery label and the next
   step. Completion is an explicit state.
4. Pages whose APIs belong to later milestones (onboarding, dashboard, roadmap,
   knowledge graph, progress, resources, lessons) keep their shell and show a
   "not connected yet" state. All mock learner data and silent fallbacks were
   removed.

Day 3 deliberately does **not** implement onboarding persistence, diagnosis,
recommendations, roadmap generation, lessons, LLM features, resource tracking,
progress analytics, or a knowledge-graph API. The only backend change is the
explicit development CORS allow-list (`localhost` and `127.0.0.1` on port 5173).

## Day 4 onboarding boundary

Day 4 replaces the onboarding placeholder with persistent self-reported
preferences. The Day 4 redesign simplified the form to the information the
future engine can genuinely use:

1. `GET /api/onboarding` returns `{"completed": false, "preferences": null}` or
   the authenticated learner's saved record. `PUT /api/onboarding` upserts the
   record for the JWT learner and returns the saved values. Both require a valid
   bearer token; request bodies containing `user_id`, `subject`, removed fields
   or unknown fields are rejected with 422.
2. `learner_preferences` stores the server-controlled subject `dsa`, the
   curriculum scope (`desired_depth`: `fundamentals` or `interview_ready`),
   10–480 daily minutes, canonical available days and an optional nullable
   `target_date DATE`. (At Day 4 the docs described 8 vs 10 KCs; Day 9
   supersedes this with 57 vs 61 KCs across the shared 13-module curriculum.)
   The unique `user_id`
   constraint enforces one record per learner. The original goal/proficiency
   columns are deprecated, nullable and preserved; the active API neither
   reads nor writes them. An idempotent startup helper
   (`app/migrations.py`) applies these additive changes after `create_all`.
3. `frontend/src/pages/Onboarding.tsx` renders the fixed DSA domain (other
   subjects disabled as Coming soon), the Learning Track selector with scope
   explanations (Advanced disabled), daily minutes, available days and the
   optional target date, with validation and saved-value prefill. A successful
   save navigates to `/onboarding/complete`, which re-fetches the record before
   displaying it. Both routes are protected, and the authenticated sidebar
   links to Preferences.
4. Preferences are self-report, not evidence. Onboarding code never reads or
   writes BKT parameters, probabilities, labels, responses or traces. There is
   no self-reported proficiency; assessment answers establish knowledge.
   Interview-ready copy states that content coverage is still in progress —
   at Day 4 only four KCs had questions; Day 6 extends coverage to 8 of 10 KCs
   (BIGO and TREE remain empty), so ten-KC completion is still not measurable.
   No scheduler exists merely because `target_date` is stored.

Day 4 deliberately does **not** consume preferences in diagnosis, pacing,
scheduling, recommendations or roadmap logic, and adds no new BKT behaviour.
See `docs/architecture/adr/ADR-0004-learner-preferences.md`.

## Day 5 diagnosis and Day 6 question-bank boundary

Day 5 adds pure prerequisite-aware diagnosis (`backend/app/algorithms/diagnosis.py`)
and a DB evidence adapter (`backend/app/services/diagnosis_service.py`); it has no
API or UI and does not change BKT. Day 6 adds eight diagnostic-only questions
(two each for DP, DIJK, GRAPH, HEAP), makes assessment order follow graph KC
order, and filters retrieval for `fundamentals` learners to exclude DP/DIJK.
BIGO and TREE remain without questions; DP and DIJK now have target items but
their guided/reassessment coverage is still missing. BKT parameters, labels,
grading, idempotency, and the diagnosis algorithm are unchanged.

## Day 7 diagnosis API boundary

Day 7 mounts the existing diagnosis service at `GET /api/diagnosis/{target_kc}`
with a Pydantic response schema and OpenAPI documentation. The adapter reuses
the existing public question serializer for probes and avoids exposing raw BKT
probabilities. Learning-track scope reuses `FUNDAMENTALS_EXCLUDED_KCS` and the
stored preferences to return 403 for DP/DIJK under `fundamentals`; this is the
first API consumption of preferences beyond onboarding, and preferences remain
self-report rather than assessment evidence. BKT logic, grading, database
schema, and idempotency are unchanged. A follow-up bug fix made the Day 5
algorithm classify target evidence from overall label/counts via
`classify_gap_state` (instead of `last_correct`): inconclusive targets such as
single correct or conflicting unclear evidence now return
`insufficient_evidence`, while `looks_solid` returns `no_struggle` and
confirmed/suspected evidence triggers investigation. No diagnosis snapshots are
stored. See `docs/requirements/day-07/` for the contract and test results.

## Day 9 curriculum architecture boundary

Day 9 implements a complete, persistent, machine-readable DSA curriculum and wires it through the backend and frontend without changing BKT or the legacy assessment/diagnosis content:

1. **Canonical catalog.** `app/curriculum/dsa_curriculum.py` defines 13 modules in required order, 31 topics, 56 subtopics and 61 KCs with stable keys, descriptions, objectives, difficulty, estimated minutes, scope membership and separate Fundamentals/Interview Ready target depths on the five-level proficiency framework (L1 Recognise … L5 Optimise). `app/curriculum/dsa_prerequisites.py` defines 99 rationaled edges (77 hard, 22 soft), preserving the 9 legacy edges verbatim and the 10 legacy KCs (8 REUSE, 2 EXPAND, 51 ADD).
2. **Validation.** `curriculum_validator.py` enforces structure, key/format rules, objective uniqueness, scope/depth rules, legacy mapping consistency, edge validity and acyclicity using `top_kahn_order`/`find_cycle`. Catalog declaration order is validated as a topological order.
3. **Persistence and seeding.** Four `curriculum_*` tables plus additive `concepts` metadata columns are created by `create_all`/startup helper `app/migrations.py` and mirrored by reversible Alembic revision `20261218_day09_curriculum`. `curriculum_seed.py` upserts idempotently, preserves row IDs, adopts matching legacy Concept rows in place without resetting mastery/status/IDs, and never touches learner tables. Service loads re-validate persisted rows.
4. **APIs.** `GET /api/curriculum`, `/modules`, `/modules/{module_id}`, `/concepts/{concept_key}`, `/graph` and `/progress` are JWT-protected. Catalog endpoints are learner-independent; `/progress` resolves scope as query → saved `desired_depth` → default `interview_ready` and returns only qualitative labels/statuses/evidence counts (never raw probabilities).
5. **Adaptive engine.** Eligibility requires every hard prerequisite to be mastered; soft edges are informational. Next selection prioritises eligible weak KCs, then eligible in-progress KCs (lower internal `p_known` first), then untouched eligible KCs by number of in-scope hard dependents unlocked then curriculum order. Progress is computed live from `bkt_state`, so assessment submissions regenerate the next concept and locks on the next request. All-mastered learners get `next_concept: null`. No mastery is auto-marked.
6. **Legacy service integration.** `app/services/adaptive_service.py` uses canonical DSA rows for DSA learners without uploaded resources instead of the former generic five-stage scaffold, resolves canonical hard prerequisites in roadmap computation, and never writes mastery to canonical rows (`submit_assessment` filters `is_canonical=false`). Non-DSA and uploaded-resource paths remain functional. The legacy header-auth router remains unmounted and `backend/content/graph.json`/question bank remain untouched.
7. **Frontend.** Dashboard, Roadmap (full hierarchy), Knowledge Graph (React Flow real edges), Learn (objectives, targets, typed prerequisites/dependents) and Progress (module/KC mastery) read the curriculum APIs; a scope toggle applies a query override; no curriculum data is hardcoded.

Details and verification: `docs/curriculum/`.

## Schema creation and migrations
For local MVP/test startup, FastAPI's lifespan calls `app.database.init_db()`, which uses the existing SQLAlchemy `Base.metadata.create_all` mechanism, then `app/migrations.py` for additive idempotent schema updates (Day 4 preferences and Day 9 `concepts` columns/indexes), then idempotently seeds the canonical curriculum. Day 2 added no Alembic revision; Day 4 likewise relied on the startup helper. Day 9 adds a reviewed, reversible Alembic revision `20261218_day09_curriculum` (down_revision `20261003_scope_concepts_to_learners`) mirroring the curriculum schema, and `alembic/env.py` pre-creates `alembic_version` at `VARCHAR(64)` when missing so a fresh upgrade reaches head (a pre-existing revision id is 33 characters). Fresh-DB upgrade/downgrade/re-upgrade was verified. Existing learner tables/data are untouched by both paths. See `docs/curriculum/DATABASE_AND_MIGRATIONS.md`, `docs/architecture/adr/ADR-0003-postgres-auth-assessment.md` and `docs/architecture/adr/ADR-0004-learner-preferences.md`.
