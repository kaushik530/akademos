# Akademos — Completion Roadmap

**Status reviewed:** 2026-12-22
**Day 8 checkpoint:** `0cc9996` — committed Day 8 graph API and diagnosis frontend
**Day 9 branch:** `feat/day09-immersive-graph` (consolidated implementation committed after verification)
**Planning horizon:** Day 9 through Day 20, as milestone work packages rather than guaranteed calendar days.

This document replaces the informal remaining-days plan. It does not silently expand or rewrite the frozen MVP scope in `FROZEN_SCOPE.md`.

## 1. Product direction

Akademos is a **learning-first adaptive DSA education platform**. Lessons and useful learning activities are the learner-facing product. Assessments, BKT and prerequisite diagnosis support the platform by helping decide what the learner should study or practise next; they are not the entire experience.

The Knowledge Graph is a visual curriculum navigator:
- Stage bands show the recommended learning sequence; they are not prerequisite edges.
- Solid arrows show required prerequisite relationships; dashed arrows show helpful routes, not gates.
- Big-O is introduced after concrete foundations and is shown as a cross-cutting analytical skill with no direct edges.
- Selecting a concept opens its inspector. The learner explicitly chooses View concept or Investigate learning gap.
- Diagnostic evidence can influence the explanation shown in the separate investigation mode. Merely selecting or opening a concept must not silently start diagnosis.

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

### Day 8 checkpoint (committed)

- Authentication and JWT-protected learner identity.
- Persistent onboarding preferences.
- Server-side question retrieval, grading, response persistence and BKT updates.
- The prerequisite diagnosis engine and authenticated read-only diagnosis API.
- Authenticated read-only `GET /api/knowledge-graph`, serving the canonical 10 KCs and 9 edges.
- A React Flow graph driven by the API, with diagnosis overlays, concept details and diagnostic probes.
- Day 8 was committed as `0cc9996` on `feat/day08-diagnosis-frontend`; the original Day 8 worktree was clean when Day 9 work began.

Day 8 verification recorded 172 backend tests passing, a successful frontend build, 20 display-helper assertions, and a prior 30/30 headless Chromium walkthrough. The 30/30 walkthrough was historical and was not rerun during the Day 8 UX follow-up.

### Day 9 integration verification (2026-12-21)

- Integrated frontend TypeScript check: `tsc -b --noEmit` — passed.
- Integrated Vite production build to the isolated `.agent-worktrees/integration/validation-dist` directory — passed; main JS 549.86 kB and CSS 71.09 kB, with the existing non-blocking >500 kB chunk warning.
- `git diff --check` — passed.
- Backend regression suite passed (172 tests). The Chromium walkthrough passed for concept navigation, investigation gating, assessment handoff, graph viewport restoration and controls, responsive sidebar, error/retry paths, diagnostic probe retry/409, Fundamentals 403, Preferences/logout and keyboard activation. See `docs/requirements/day-09/verification-report.md` for details.

### Current content coverage

The canonical graph contains 10 KCs, 4 curriculum stages and 9 edges (5 required, 4 helpful). Big-O is cross-cutting and intentionally has no direct edges.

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

### Implemented in the Day 9 integration worktree (pending final verification)

- The application shell now has a desktop sidebar toggle and a mobile overlay drawer.
- The Knowledge Graph uses the workspace shell, exposes the canonical graph as its default curriculum-navigation view, and navigates node clicks to concept pages.
- Normal graph navigation no longer requests diagnosis. Investigation is an explicit `?investigate=KC_ID` mode with target validation and lazy-loaded diagnostic UI.
- Graph viewport and last-opened concept are stored in a versioned, learner-scoped session-storage key.
- `/learn` displays the graph-backed concept library; `/learn/:conceptId` displays real concept metadata, prerequisites and dependents, with an honest not-yet-connected lesson state.
- Assessment feedback exposes an optional investigation action only for incorrect answers labelled `needs_practice` or `unclear`.
- Product Brief and README have been aligned with the current learning-first DSA MVP.

### Still not implemented

- Authored and validated lesson content, a lesson schema and lesson API.
- A full lesson renderer, guided learning activities and learner-facing lesson completion persistence.
- The complete guided-practice and fresh-reassessment workflow.
- Adaptive recommendation API and generated time-aware Roadmap.
- Fully connected Dashboard, Progress and Resources pages.
- The complete end-to-end learning loop from graph → lesson → guided practice → recommendation → Roadmap → reassessment.
- A browser walkthrough against the integrated Day 9 implementation; this is required before the milestone is called complete.

### Repository and documentation risks

- Day 8 remains committed at `0cc9996`; the completed Day 9 implementation is consolidated on `feat/day09-immersive-graph`. The original Day 8 branch remains available. Redundant Day 9 task worktrees and local branches were removed after their diffs were backed up and reviewed.
- Generated `frontend/dist/` and `frontend/node_modules/` files remain tracked from earlier work. Remove them from version control only in a dedicated, reviewed hygiene change that preserves local copies.
- The integration build uses ignored native package symlinks inside the integration worktree to reuse existing Linux optional dependencies; no dependency was installed or updated.
- Legacy Student-based services and the unmounted legacy API router remain in the repository. They are not the active JWT learner architecture. Do not revive or build the new learning system on those services.
- The old `PROJECT_DOCUMENTATION.md` describes an earlier in-memory/demo architecture and is stale. Bring documentation into line with the real application before final release.
- Database startup currently combines `create_all` and custom startup migration behavior; Alembic files also exist. Select and verify one coherent deployment migration procedure before production.

## 4. Remaining milestones

### Day 9 — Immersive graph workspace and concept navigation

**Goal:** Make the graph a clean curriculum navigator, establish the concept-library routes, and move diagnosis behind an explicit learner action.

**Implementation status:** The original Day 9 workspace is now updated with the curriculum redesign. The graph serves 4 explicit stages, 5 required and 4 helpful relationships, a cross-cutting Big-O card, Graph/List views and a persistent concept inspector. Node selection does not navigate or trigger diagnosis; the inspector provides separate View concept and Investigate actions. Backend regression suite (175 tests), frontend TypeScript and Vite production build pass. The authenticated desktop browser renders the graph and inspector. The Day 9 implementation was committed after the final backend, frontend and diff checks passed.

- Review the complete Day 8 diff and the latest learner-facing copy before creating a clean checkpoint.
- Keep stage bands and node positions derived from the canonical stage/relationship model; pan and zoom should move the canvas, not alter node layout.
- Give the graph the available application viewport and preserve readable cards.
- Keep the compact Graph/List toolbar, Fit map control and persistent concept inspector.
- Implement a global sidebar toggle. On the graph page, allow an immersive collapsed state; on narrow screens use an overlay drawer.
- Selecting a concept updates the inspector and highlights its actual adjacent relationships without navigating away.
- The inspector provides separate View concept (`/learn/:kcId`) and explicit Investigate learning gap actions. Node selection alone must never call diagnosis.
- Replace the stale generic Learn navigation target (`/learn/sql`) with a real concept-library route or another valid entry point; do not hardcode an unrelated KC.
- Align `PRODUCT_BRIEF.md` and high-level product copy with the learning-first direction while preserving the DSA-only frozen scope and diagnostic research contribution.
- Keep the canonical graph API and current graph library. Do not add a second copy of graph data.

**Acceptance:** Canvas uses the available viewport; all 10 KCs appear in the correct stage; all 9 API edges preserve their real direction/type; Big-O has no direct edges; Graph/List, Fit map, node selection and inspector work; concept navigation and diagnosis require explicit inspector actions; no fake mastery or completion locks are displayed.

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
