# Akademos — Architecture Overview (Current MVP)

## Logical components
- **Frontend:** React + TypeScript + Vite application (`frontend/`). Day 3 wires
  it to the Day 2 auth and assessment APIs through a single `fetch` client; Day 4
  adds the authenticated onboarding form and completion view; Day 8 connects the
  interactive knowledge graph, diagnosis details, and diagnostic probes to the
  Day 7 API and a read-only graph endpoint. Pages whose APIs belong to later
  milestones show an explicit "not connected yet" state instead of mock data.
- **API/backend:** Python + FastAPI (`backend/app/main.py`).
- **Persistence:** SQLAlchemy + **PostgreSQL 16** via Psycopg 3 (`backend/app/database.py`, configured by `DATABASE_URL`). Day 2 supersedes the Day 1 SQLite default; SQLite is rejected at configuration time.
- **Content:** version-controlled JSON under `backend/content/` (`graph.json`, `questions/{recursion,memoization,arrays,stack_queue,dynamic_programming,dijkstra,graphs,heaps}.json`), loaded and validated by `backend/app/content/` (`graph.py`, `questions.py`).
- **Graph validation:** Standard-library DFS directed-cycle detection inside `backend/app/content/graph.py` (NetworkX is not required and was not added as a dependency).
- **Learner model:** pure BKT functions (`backend/app/algorithms/bkt.py`) and explicit plain-language labels (`backend/app/algorithms/labels.py`). Persisted evidence lives in `bkt_state` and `bkt_trace`.
- **Authentication:** Argon2 password hashing via `pwdlib[argon2]` and signed HS256 JWT access tokens via PyJWT (`backend/app/services/auth_service.py`, `backend/app/api/auth.py`).
- **Assessment APIs:** authenticated next-question retrieval and server-side answer submission (`backend/app/api/assessments.py`, `backend/app/services/assessment_service.py`).
- **Onboarding API:** authenticated retrieval and upsert of self-reported learner preferences (`backend/app/api/onboarding.py`, `backend/app/services/onboarding_service.py`). Preferences are separate from BKT evidence.
- **Diagnosis API (Day 7):** authenticated, read-only prerequisite diagnosis (`backend/app/api/diagnosis.py`, `backend/app/schemas/diagnosis.py`, adapter in `backend/app/services/diagnosis_service.py`) over the unchanged Day 5 pure engine (`backend/app/algorithms/diagnosis.py`).
- **Knowledge graph API (Day 8):** authenticated, read-only canonical graph endpoint (`backend/app/api/knowledge_graph.py`, `backend/app/schemas/knowledge_graph.py`) serving the validated 10-KC / 9-edge graph from `load_graph()`.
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
| Authentication router & bearer dependency | `backend/app/api/auth.py` |
| Assessment router | `backend/app/api/assessments.py` |
| Assessment grading, selection, BKT transaction | `backend/app/services/assessment_service.py` |
| Public assessment schemas | `backend/app/schemas/assessment.py` |
| Onboarding router / service / schemas | `backend/app/api/onboarding.py`, `backend/app/services/onboarding_service.py`, `backend/app/schemas/onboarding.py` |
| Pure prerequisite diagnosis engine | `backend/app/algorithms/diagnosis.py` |
| Diagnosis router / schemas / service adapter | `backend/app/api/diagnosis.py`, `backend/app/schemas/diagnosis.py`, `backend/app/services/diagnosis_service.py` |
| Knowledge graph router / schemas | `backend/app/api/knowledge_graph.py`, `backend/app/schemas/knowledge_graph.py` |
| Connected knowledge graph and diagnosis UI | `frontend/src/pages/KnowledgeGraphPage.tsx`, `frontend/src/components/knowledge-graph/`, `frontend/src/lib/diagnosis.ts` |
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
   curriculum scope (`desired_depth`: `fundamentals` = 8 foundational KCs,
   `interview_ready` = all 10 KCs), 10–480 daily minutes, canonical available
   days and an optional nullable `target_date DATE`. The unique `user_id`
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

## Day 8 interactive graph and diagnosis boundary

Day 8 exposes the canonical graph through authenticated `GET /api/knowledge-graph`
(all 10 KCs, 9 edges, prerequisite -> dependent, hard/soft) and connects the
knowledge-graph page to real diagnosis responses:

1. `frontend/src/components/knowledge-graph/KnowledgeGraph.tsx` renders the
   server graph with `@xyflow/react` (existing dependency). Longest-path layering
   places ARR/BIGO/REC/STKQ in column 0, TREE/MEMO/GRAPH in column 1, HEAP/DP in
   column 2, and DIJK in column 3; hard edges are solid and soft edges dashed.
   Node states map confirmed/suspected/rejected/inconclusive/unassessed to
   distinct styles, the target has its own marker, and `bank_missing` is shown as
   a separate coverage limitation.
2. Clicking a node selects it as the diagnosis target and fetches
   `GET /api/diagnosis/{target_kc}`. Stale responses are ignored with
   `AbortController` plus a request sequence counter. The summary keeps target
   evidence separate from the outcome and never shows raw BKT probabilities.
3. Recommended probes are the existing public question shape. They submit
   through `POST /api/assessments/submit` with a fresh UUID `request_id` per
   attempt (reused on retry, double-submit guarded). Success refreshes the
   diagnosis and graph; 409 triggers a resync; 403 shows a learning-track message
   without automatic target/track switching.

No Day 5 diagnosis algorithm, BKT, grading, question-bank, database-schema, or
LLM behavior changed. See `docs/requirements/day-08/` for details and test
results.

## Schema creation and migrations
For this MVP, FastAPI's startup lifespan calls `app.database.init_db()`, which uses
the existing SQLAlchemy `Base.metadata.create_all` mechanism. The pre-existing
Alembic directory is retained but no new revision was introduced in Day 2 or
Day 4. Day 4 adds only the new `learner_preferences` table through this mechanism;
the Day 4 redesign then applies additive changes (nullable `target_date`,
nullable deprecated columns) through the idempotent startup helper in
`app/migrations.py`. Existing tables and data are untouched. See
`docs/architecture/adr/ADR-0003-postgres-auth-assessment.md` and
`docs/architecture/adr/ADR-0004-learner-preferences.md` for the rationale and
the known limitation.


## Day 8 learner-facing UX follow-up

The graph keeps its fixed longest-path layout and uses non-red evidence styling (confirmed ochre, suspected amber, rejected muted green, inconclusive neutral, unassessed grey). The selected concept's diagnosis and evidence use learner-facing names and copy; missing question banks are kept distinct from exhausted question pools. Diagnostic questions are presented one at a time in the server-recommended order. Day 8 still selects a diagnosis target on node click; immersive graph navigation and direct lesson navigation are Day 9.


## Day 9 curriculum graph and concept inspector (2026-12-22 update)

The Day 9 graph workspace now separates curriculum stages from direct prerequisite relationships.

1. The canonical `backend/content/graph.json` contains 10 KCs, 4 curriculum stages and 9 directed edges. The stages group the recommended learning sequence; they do not imply that every concept in one stage is a prerequisite of every concept in the next.
2. Five edges are marked required and four are marked helpful. Required relationships follow the current authored scope: REC -> TREE, REC -> MEMO, STKQ -> GRAPH, ARR -> HEAP, GRAPH -> DIJK. Helpful routes are TREE -> HEAP, ARR -> DP, MEMO -> DP, and HEAP -> DIJK. The source/review metadata records these as an internal design review, not external peer approval.
3. BIGO is introduced after concrete foundations, is marked `cross_cutting`, and has no direct prerequisite edges. The content validator rejects any direct graph edge with a cross-cutting KC as an endpoint. It remains an analysis skill to revisit across later lessons, not a node that blocks the rest of the graph.
4. Authenticated `GET /api/knowledge-graph` now returns KC metadata (including `cross_cutting`), stage definitions and edge rationales/types. The Pydantic loader verifies sequential stage IDs, complete one-stage-per-KC coverage, valid edge endpoints, no direct edges to cross-cutting KCs, and DAG acyclicity.
5. The Knowledge Graph UI renders stage bands, node cards and the real API edges only. Solid lines represent required relationships; dashed lines are helpful routes and are explicitly not gates. A Graph/List toggle shares a selected concept and right-side inspector. Selecting a node does not navigate or automatically request diagnosis.
6. The inspector shows the selected KC's objective, author-estimated difficulty/time, actual direct prerequisites and dependents with rationales, and actions for `/learn/{kc_id}` or explicit investigation. Big-O receives a cross-cutting explanation rather than fabricated dependencies.
7. Investigation is entered deliberately through `/knowledge-graph?investigate={kc_id}`. The frontend validates the target against the loaded canonical graph before calling `GET /api/diagnosis/{target_kc}`; diagnosis summary/probes remain lazy-loaded.
8. The diagnosis engine does not treat helpful-only evidence as a required root cause. Unresolved required-path evidence keeps the outcome inconclusive even when a helpful route has suspected or confirmed evidence.
9. The graph viewport and selected concept use a versioned, learner-scoped session-storage record. The shell's desktop sidebar supports pinned and edge-reveal modes; mobile retains a click-operated drawer.

The four stages are currently curriculum groupings, not hard completion locks. Lesson content, learner lesson/activity state, full guided/reassessment coverage and validated BKT gate thresholds are not yet available to enforce meaningful stage unlocking. Do not add locked/mastered claims until those signals exist.

See `docs/design/knowledge-graph-redesign.md` for the curriculum rationale and visual specification, and `docs/requirements/day-09/` for the original Day 9 workspace requirements.
