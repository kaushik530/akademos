# Akademos — Completion Roadmap

**Status reviewed:** 2026-12-21  
**Current branch:** `feat/day08-diagnosis-frontend`  
**Current HEAD:** `29d014c` — Day 7 diagnosis API checkpoint  
**Planning horizon:** Day 9 through Day 20, as milestone work packages rather than guaranteed calendar days.

This document replaces the informal remaining-days plan. It does not silently expand or rewrite the frozen MVP scope in `FROZEN_SCOPE.md`.

## 1. Product direction

Akademos is a **learning-first adaptive DSA education platform**. Lessons and useful learning activities are the learner-facing product. Assessments, BKT and prerequisite diagnosis support the platform by helping decide what the learner should study or practise next; they are not the entire experience.

The Knowledge Graph is a visual curriculum navigator:
- The default graph view shows the real prerequisite structure.
- Clicking a concept opens its lesson.
- Diagnostic evidence can influence the concept's status and recommendations.
- A separate, deliberate investigation action can explain a possible learning difficulty. Merely opening a lesson must not silently start a diagnostic session.

The Roadmap is a time-ordered list of learning activities. It must not duplicate the graph's structural relationships.

## 2. Scope guardrails

Keep the completed project within the current frozen MVP:
- One subject domain: DSA.
- The existing 10 canonical knowledge components (KCs) and 9 prerequisite edges, unless a graph change is justified, documented and reviewed.
- The two target tasks remain Dynamic Programming (coin change) and Dijkstra's Algorithm.
- The question-bank target remains 52 validated questions.
- Keep BKT, diagnosis and recommendation logic deterministic and explainable. No live LLM involvement in grading, diagnosis or recommendation ranking.
- No learner code execution, code sandbox, arbitrary file-upload ingestion, automatic graph generation, or additional subject domains.
- Reuse FastAPI, PostgreSQL, React, TypeScript, Vite and the existing `@xyflow/react` dependency.
- Do not introduce Neo4j, Redis, another backend, or a second frontend API/authentication stack for this MVP.

Learning completion and demonstrated understanding are different signals:
- Opening or completing a lesson does not update BKT.
- Only accepted, server-graded assessment answers update the appropriate primary KC.
- A completed lesson must not automatically mean a concept is mastered.
- Keep BKT labels and evidence states separate from lesson/activity completion.
- BKT parameters remain assumptions unless an appropriate calibration study is performed.

## 3. Verified baseline on 2026-12-21

### Implemented and re-verified in this review

- Authentication and JWT-protected learner identity.
- Persistent onboarding preferences.
- Server-side question retrieval, grading, response persistence and BKT updates.
- The prerequisite diagnosis engine and authenticated read-only diagnosis API.
- Authenticated read-only `GET /api/knowledge-graph`, serving the canonical 10 KCs and 9 edges.
- A React Flow graph driven by the API, with diagnosis overlays, concept details and diagnostic probes.
- The existing `/learn/:conceptId` route exists, but its page is still a placeholder.

Commands run during this review:
- `backend/.venv/bin/python -m pytest backend/tests/ -q` — **172 passed, 1 warning**.
- `cd frontend && npm run build` — TypeScript and Vite build succeeded. Vite reported a non-blocking JavaScript chunk-size warning (546.68 kB).
- `git diff --check` — passed.

The Day 8 log records a prior headless Chromium walkthrough of 30/30 checks. That prior browser result was not rerun during this review; the backend suite and production build above were rerun.

### Current content coverage

The canonical graph contains 10 KCs and 9 edges.

| KC | Diagnostic | Guided | Reassessment | Total |
|---|---:|---:|---:|---:|
| ARR | 2 | 1 | 2 | 5 |
| REC | 2 | 1 | 2 | 5 |
| STKQ | 2 | 1 | 2 | 5 |
| MEMO | 2 | 1 | 2 | 5 |
| DP | 2 | 0 | 0 | 2 |
| DIJK | 2 | 0 | 0 | 2 |
| GRAPH | 2 | 0 | 0 | 2 |
| HEAP | 2 | 0 | 0 | 2 |
| BIGO | 0 | 0 | 0 | 0 |
| TREE | 0 | 0 | 0 | 0 |
| **Total** | **16** | **4** | **8** | **28** |

The remaining 24 questions must close real coverage gaps, not just inflate the count. Proposed allocation:
- Bring every KC to at least 2 diagnostic, 1 guided and 2 fresh reassessment items: 50 questions.
- Add one additional guided target-task item each for DP and DIJK: 52 total.
- This is a planning proposal; validate it against the question-authoring rules and the diagnosis probe budget before authoring.
- Existing content is author-checked and pending independent peer review. Do not describe it as peer-reviewed until an actual reviewer has reviewed it.

### Not implemented yet

- The graph is not an immersive, full-viewport workspace. It currently sits inside the normal page shell, a 430 px canvas and a two-column graph/details layout.
- The application sidebar is permanently visible; there is no user-controlled collapse/overlay behavior.
- Clicking a graph node selects a diagnosis target. It does not open the lesson.
- The graph's diagnosis summary and diagnostic questions are currently prominent parts of the page.
- The lesson page, dashboard, Roadmap, Progress and Resources pages still display explicit placeholder states.
- There is no validated lesson-content library or active lesson API.
- There is no active adaptive recommendation API or generated learner roadmap.
- There is no learner-facing persistence for lesson progress.
- There is no complete end-to-end learning loop from graph → lesson → guided practice → recommendation → roadmap → reassessment.

### Repository and documentation risks

- Day 8 implementation is present in the working tree but is not committed. HEAD remains `29d014c`. Do not assume the Day 8 acceptance checkboxes make it committed.
- The working tree also includes the recently added coding-agent principles documentation, generated `frontend/dist/` and `frontend/node_modules/` changes, and an untracked `graph_files.txt`. Inspect unknown/unrelated files before deciding their fate; do not discard them.
- `frontend/node_modules/` and `frontend/dist/` contain about 15,280 tracked files despite ignore rules. Remove generated files from version control only in a dedicated, reviewed repository-hygiene change that preserves local copies.
- The current graph code enables node dragging, while the Day 8 log says nodes are not draggable. Decide and document the intended behavior during the graph workspace milestone.
- Legacy `Student`-based services and the unmounted legacy API router remain in the repository. They are not the active JWT learner architecture. Do not revive or build the new learning system on those services.
- The old `PROJECT_DOCUMENTATION.md` describes an earlier in-memory/demo architecture and is stale. Bring documentation into line with the real application before final release.
- Database startup currently combines `create_all` and custom startup migration behavior; Alembic files also exist. Select and verify one coherent deployment migration procedure before production.

## 4. Remaining milestones

### Day 9 — Close Day 8 and build the immersive graph workspace

**Goal:** Make the graph a clean curriculum navigator and prepare its lesson navigation.

- Review the complete Day 8 diff and the latest learner-facing copy before creating a clean checkpoint.
- Resolve the draggable-node documentation/code mismatch. Prefer stable, curriculum-derived positions; pan and zoom should move the canvas, not accidentally alter node layout.
- Give the graph the available application viewport rather than a fixed 430 px card.
- Add a compact top toolbar for essential controls (sidebar toggle, view/evidence options, fit-to-screen, and only other controls that have a clear use).
- Implement a global sidebar toggle. On the graph page, allow an immersive collapsed state; on narrow screens use an overlay drawer.
- Make a single click on a concept open `/learn/:kcId`. Preserve the learner's graph context (selected concept and viewport) when returning.
- Move diagnostic investigation to a secondary, explicit action shown only when the current evidence warrants it. Do not start diagnosis merely because a learner wants to open a lesson.
- Replace the stale generic Learn navigation target (`/learn/sql`) with a real concept-library route or another valid entry point; do not hardcode an unrelated KC.
- Align `PRODUCT_BRIEF.md` and high-level product copy with the learning-first direction while preserving the DSA-only frozen scope and diagnostic research contribution.
- Keep the canonical graph API and current graph library. Do not add a second copy of graph data.

**Acceptance:** Canvas uses the available viewport at desktop and mobile sizes; sidebar can be opened/closed and does not leave a blank gutter; graph controls work; a node opens the correct concept lesson route; returning restores graph context; no diagnosis/probe request is triggered by ordinary lesson navigation.

### Day 10 — Define and serve validated lesson content

**Goal:** Establish the content contract before creating lesson pages full of hardcoded text.

- Define a versioned, validated lesson schema keyed by the existing KC ID.
- Store authored lesson material as version-controlled content under a dedicated path such as `backend/content/lessons/`.
- Include learning objectives, prerequisite context, explanations, worked examples, misconceptions, guided activity references and curated sources.
- Add a content loader/validator that rejects unknown KCs, malformed sections, broken internal references and missing required lesson fields.
- Add an authenticated read-only lesson endpoint (for example `GET /api/lessons/{kc_id}`) returning learner-safe content.
- Keep answer keys and assessment authoring metadata out of lesson/public responses.
- Use authored/curated content. Do not make live LLM generation a runtime dependency.

**Acceptance:** Every canonical KC resolves to either a valid published lesson or an explicit unpublished-content state; invalid lesson files fail validation; API auth and public serialization are tested.

### Day 11 — Build the lesson learning workspace

**Goal:** Make the lesson the primary learning surface.

- Replace the placeholder in `frontend/src/pages/Learn.tsx` with a reusable lesson renderer.
- Render concept overview, objectives, explanations, worked examples, visual/step traces where useful, misconception notes and related concepts.
- Provide clear previous/next concept navigation based on the canonical graph and the learner's available track.
- Show prerequisites and dependent concepts without pretending the graph is a single chain.
- Make the lesson usable on mobile and keyboard-accessible.
- Keep lesson reading/visiting separate from BKT evidence.

**Acceptance:** Opening any published lesson renders real API-backed content; unknown/unpublished lessons show an honest state; reload, back navigation and mobile layout work; no placeholder or fabricated lesson text remains for published KCs.

### Day 12 — Author and review the 10 DSA lessons

**Goal:** Give every graph node meaningful educational content.

- Author one complete lesson for each of the 10 KCs.
- Each lesson should teach intuition and terminology, demonstrate a worked example, expose important edge cases/misconceptions and connect to prerequisites and dependents.
- Use interactive step-by-step visualizations only where they teach something that static text does not. No arbitrary code execution.
- Curate trustworthy external resources with title, source, URL and a reason to use them.
- Have content reviewed by an actual knowledgeable reviewer. Preserve review status and reviewer identity accurately.
- Prioritize DP/coin change and Dijkstra as the two target tasks, while ensuring the eight prerequisite concepts are taught properly.

**Acceptance:** All 10 lessons pass the content validator, match their KC objectives, contain useful worked examples and curated references, and have truthful author/review metadata.

### Day 13 — Complete the 52-question bank

**Goal:** Complete diagnostic, guided-practice and reassessment coverage.

- Use a coverage matrix before authoring.
- Follow the proposed 50-item baseline (2 diagnostic, 1 guided, 2 reassessment per KC) plus one extra guided item for DP and one for DIJK, subject to content review.
- Keep diagnostic questions distinct from guided practice and reassessment.
- Reassessment items must be fresh and must not be reused as the diagnostic probe that identified a gap.
- Validate unique IDs, primary KC references, format, answer shape, MCQ options, misconception tags and review status.
- Keep server-side grading and public serializers safe.

**Acceptance:** Exactly 52 validated items, coverage across all 10 KCs, correct retrieval by learning track and question kind, fresh reassessment enforcement, and tests for answer-key non-disclosure and idempotent submission.

### Day 14 — Integrate learning activities and practice

**Goal:** Put questions in the service of teaching.

- Embed guided practice in the appropriate lesson flow rather than making the learner navigate to a quiz-only product.
- Explain the purpose of each activity: demonstrate, practise, diagnose or reassess.
- Keep feedback instructional: explain why the answer works and what misconception an incorrect choice reflects, using only authored content.
- Preserve the one-primary-KC update rule for BKT.
- Record lesson/activity completion separately from correctness evidence.
- Add a distinct reassessment flow using fresh reassessment items.

**Acceptance:** Learners can move through explanation → worked example → guided practice → feedback → reassessment; lesson completion alone does not change BKT; scored answers update only the primary KC; diagnostic and reassessment data remain distinguishable.

### Day 15 — Implement explainable adaptive recommendations

**Goal:** Convert evidence into one useful next learning action.

- Add a pure, independently testable recommendation function/service.
- Consume current BKT labels/counts, diagnosis findings, prerequisite graph, learning-track scope and saved preferences.
- Choose among explicit actions such as study a prerequisite lesson, continue the target lesson, complete guided practice, or take a fresh reassessment.
- Explain each recommendation in learner-facing language and preserve uncertainty.
- Treat missing questions/content as a coverage limitation, not a learner failure.
- Keep diagnosis, BKT updating and recommendation ranking as separate responsibilities.
- Do not let an LLM choose or reorder recommendations.

**Acceptance:** The same learner state and preferences produce deterministic recommendations; every recommendation has a reason and a valid destination; confirmed, suspected and inconclusive evidence produce appropriately different wording/actions; missing content never creates a fabricated lesson or probe.

### Day 16 — Build the time-based Roadmap

**Goal:** Turn recommendations into a manageable sequence of learning activities.

- Keep the Roadmap distinct from the Knowledge Graph: it is an ordered list of activities, not another concept network.
- Use saved available days, daily study minutes and optional target date.
- Include lessons, guided practice and reassessment as activities, with explicit reasons and estimated durations.
- Treat current graph `minutes` values as author estimates, not measured study times. Label estimates honestly.
- Respect prerequisites and learning-track restrictions; do not make blocked activities appear ready.
- Start with the simplest deterministic generation/update strategy. Persist snapshots only if needed for a real learner workflow.

**Acceptance:** A learner receives a coherent, track-valid activity list that respects their available schedule; completion changes the appropriate activity state; the list does not duplicate or contradict graph structure.

### Day 17 — Connect dashboard, progress and curated resources

**Goal:** Replace the remaining placeholder pages with real learner state.

- Dashboard: show current recommended activity and a small set of verified learning signals.
- Progress: show per-KC mastery labels/evidence counts, lesson/activity completion and assessment history.
- Resources: show curated external resources connected to concepts/lessons.
- Add minimal authenticated APIs and learner-owned persistence only where required.
- Avoid overall mastery percentages or claims of mastery unsupported by the assumed BKT model.
- Resource clicks and self-reported study events must not update BKT.
- Do not add arbitrary file upload or document indexing to the frozen MVP.

**Acceptance:** All displayed data comes from authenticated APIs; two learners cannot see each other's data; no fake metrics remain; resource interactions do not change knowledge estimates.

### Day 18 — End-to-end quality, security and repository hardening

**Goal:** Make the whole learning loop repeatably verifiable.

- Add one maintainable browser end-to-end test framework (prefer a single Playwright setup if compatible with the environment) for the critical learner journey.
- Cover signup/login, onboarding, graph → lesson, guided practice, diagnosis, recommendation, Roadmap, progress and reassessment.
- Keep backend pytest coverage for algorithms, API authorization, data isolation, transactions, validation and idempotency.
- Verify responsive layouts, keyboard navigation, loading/error/empty states and stale-request handling.
- Resolve the migration strategy for production. Test schema creation/upgrade from a clean database and from the prior checkpoint; do not rely on ad hoc local-only state.
- Remove generated `frontend/node_modules/` and `frontend/dist/` files from Git tracking in a separate, reviewed hygiene change while preserving local directories.
- Inspect `graph_files.txt` and other unexplained artifacts before deciding whether they belong in the repository.
- Audit dormant legacy models/services/dependencies. Remove only code proven unused and only as a scoped change.
- Update stale `PROJECT_DOCUMENTATION.md`, README, architecture and run instructions.

**Acceptance:** A fresh checkout can install, migrate, test and run; the critical browser flow is repeatable; security/isolation checks pass; generated artifacts and secrets are not tracked; no legacy unauthenticated routes are re-enabled.

### Day 19 — Pilot and research evaluation

**Goal:** Evaluate the diagnostic contribution without overstating results.

- Define the experiment before collecting results: graph-plus-history probe selection versus repeating the failed target and versus always probing the nearest prerequisite.
- Use DP/coin change and Dijkstra as the target tasks.
- Establish ground-truth learner profiles or scenarios whose prerequisite gap is independently known; document how ground truth is established.
- Measure root-gap identification accuracy, number of probes used, cases that remain inconclusive, completion time and learner comprehension/usability.
- If recruiting real learners, obtain appropriate consent and avoid collecting unnecessary personal data. Keep a small pilot exploratory unless sample size supports stronger inference.
- Report BKT parameter assumptions and question-review limitations.
- Do not claim improved learning outcomes or superiority unless the evaluation actually supports those claims.

**Acceptance:** A reproducible evaluation protocol, documented baseline comparison, results with sample size and limitations, and a clear distinction between simulated validation and real learner pilot evidence.

### Day 20 — Deployment, demonstration and final handoff

**Goal:** Deliver a reproducible, usable project rather than a machine-specific demo.

- Deploy frontend, backend and PostgreSQL to a user-selected hosting environment.
- Configure HTTPS, secure environment variables, production CORS, JWT secret management, database migrations, backups and health checks.
- Verify signup through lesson study, practice, diagnosis, recommendation and reassessment against the deployed environment.
- Prepare a concise demonstration using the two target tasks and explain both successful and inconclusive diagnosis paths.
- Finalize architecture, setup, API, content review, testing, evaluation, limitations and deployment documentation.
- Record known limitations honestly: DSA-only scope, 10-KC curriculum, assumed BKT parameters and any content still awaiting review.

**Acceptance:** The deployed system works from a clean learner account; setup and deployment are reproducible; tests and demo steps are documented; project claims match the evidence.

## 5. Completion definition

Akademos is complete for this MVP when all of the following are true:

1. A learner can register, set preferences and explore all 10 DSA concepts in the real knowledge graph.
2. Clicking a concept opens a substantive, reviewed lesson.
3. Lessons contain explanations, worked examples, helpful visualizations where appropriate, guided practice and curated resources.
4. The question bank contains 52 validated items with the planned diagnostic, guided and reassessment coverage.
5. Server-side assessment and BKT updates remain secure, idempotent and primary-KC-specific.
6. Diagnosis can identify or honestly leave unresolved prerequisite hypotheses.
7. The system recommends a clear next learning action and generates a schedule-aware Roadmap.
8. Dashboard and Progress pages show real learner data, without fabricated percentages or conflating lesson completion with mastery.
9. The critical learner journey passes repeatable backend and browser tests.
10. The evaluation compares the diagnostic method with its baselines and reports limitations.
11. The project can be deployed, run and demonstrated from documented instructions.

## 6. Execution rules for this roadmap

- Treat each day as a milestone/work package. Content review, pilot recruitment and deployment may take longer than one calendar day.
- Before each milestone, create its own `docs/requirements/day-NN/` requirements, acceptance criteria and out-of-scope files.
- Follow `AGENTS.md` and `docs/agent/CODING_AGENT_PRINCIPLES.md` for every task.
- Inspect branch and working-tree state before editing; do not discard unrelated changes.
- Do not implement later milestones early merely to make a page look complete.
- Report only commands actually run and results actually observed.
- Do not commit automatically. Make a clean, scoped checkpoint when the user asks for a commit.
- If a milestone reveals a genuine scope conflict, pause and surface it rather than silently broadening the product.
