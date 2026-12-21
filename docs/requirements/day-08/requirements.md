# Day 8 — Interactive Knowledge Graph and Diagnosis Frontend: Requirements and Results

## Goal

Make prerequisite-aware diagnosis visible and interactive in the React frontend. The page reads the canonical prerequisite graph and real diagnosis responses from the authenticated backend, lets the learner select a target concept, shows evidence and findings separately, and submits diagnostic probes in the order selected by the backend.

## Backend addition

- Added `GET /api/knowledge-graph` (`backend/app/api/knowledge_graph.py`, `backend/app/schemas/knowledge_graph.py`), mounted under `/api`.
- Requires the existing bearer JWT dependency (`get_current_user`); missing or invalid tokens return HTTP 401.
- Read-only. Serves the validated canonical graph from `load_graph()`: all 10 KCs (id, name, area, difficulty, difficulty_basis, minutes, objective) and all 9 directed edges (`from`, `to`, `type`, `rationale`, `source`, `review`).
- Edge direction is prerequisite -> dependent; `type` is `hard` or `soft`.
- No diagnosis, BKT, grading, question-bank, or database-schema change. The legacy `/api/knowledge-graph` route from the unmounted router stays unmounted.

## Frontend

- Added API contracts for the graph and diagnosis in `frontend/src/types/index.ts` and helper/display functions in `frontend/src/lib/diagnosis.ts`. All calls use the existing single client in `frontend/src/services/api.ts`; there is no second HTTP client or auth flow.
- Replaced the old mock graph component in `frontend/src/components/knowledge-graph/KnowledgeGraph.tsx` with a React Flow view driven by the API response. The existing `@xyflow/react` dependency is reused; no graph library was added.
- Layout is a left-to-right longest-path layering over the validated DAG: column 0 = ARR, BIGO, REC, STKQ; column 1 = TREE, MEMO, GRAPH; column 2 = HEAP, DP; column 3 = DIJK. All edges point prerequisite -> dependent, including TREE -> HEAP -> DIJK. Hard edges are solid; soft edges are dashed.
- Pan, zoom, fit view, and a legend are included. Node positions are fixed and not draggable; the graph canvas can be panned and zoomed without changing curriculum layout.
- Node evidence states use a restrained, non-red palette: confirmed = ochre, suspected = amber, rejected = muted green, inconclusive = neutral, unassessed = grey. The selected target has a distinct outline. No mastery percentages or raw probabilities are shown.
- Missing question coverage is shown separately from learner evidence. A missing bank is labelled "No questions yet", not as a gap.
- Clicking a concept node selects it as the diagnosis target and fetches `GET /api/diagnosis/{target_kc}`. Stale responses are ignored with an `AbortController` and request sequence counter.
- `DiagnosisSummary` shows the outcome, target evidence kept separate from the outcome, findings and plain-language reasons. It names concepts rather than showing internal KC identifiers. No raw BKT probabilities are shown.
- `NodeDetails` shows concept area/objective, difficulty, prerequisites and dependents, plus a compact finding state when applicable. It does not repeat answer counts already shown in the diagnosis summary.
- Diagnosis copy distinguishes:
  - confirmed: "Needs practice";
  - suspected: "Possible difficulty";
  - rejected: "No gap detected";
  - inconclusive: "Not enough evidence";
  - a finding with zero answers: "Not assessed yet";
  - a concept absent from the findings: "Not checked for this diagnosis";
  - no diagnostic question pool: "No diagnostic questions exist for this topic yet";
  - an exhausted diagnostic question pool: "All diagnostic questions for this topic are answered".
- The target outcome copy handles all five outcomes in learner-facing language. The no-prerequisite explanation is shown only when the backend supplies the `no_prerequisites` reason; an empty findings array by itself is not interpreted as proof that no prerequisites exist.
- Unknown reason codes are mapped to "More detail isn't available." Backend reason identifiers and raw outcome identifiers are not shown.
- `DiagnosticProbes` displays only the first currently recommended public question. This prevents the learner from selecting a later question or reordering the algorithm's investigation. After each answer, it refreshes the diagnosis and renders the next question returned by the server.
- It supports MCQ and typed answers and submits through `POST /api/assessments/submit` with a fresh UUID `request_id` per attempt (reused on retry). Double submission is blocked client-side.
- On successful submission, the diagnosis and graph state refresh from the server. HTTP 409 responses trigger a resync and a message; no result is invented.
- Fundamentals/Interview-ready 403 responses show a clear learning-track message using the concept name. The app does not change the learner's track or target automatically.
- The diagnostic-question section is hidden when no recommended probes remain. Question-bank coverage and exhausted-probe explanations remain in the diagnosis findings/reasons.
- Loading, error, refreshing, and no-target states use the existing `StatusPanel` component.

## Changed files

- Backend: `backend/app/api/knowledge_graph.py`, `backend/app/schemas/knowledge_graph.py`, `backend/app/main.py`, `backend/tests/test_knowledge_graph.py`.
- Frontend: `frontend/src/types/index.ts`, `frontend/src/lib/diagnosis.ts`, `frontend/src/components/knowledge-graph/KnowledgeGraph.tsx`, `frontend/src/components/knowledge-graph/DiagnosisSummary.tsx`, `frontend/src/components/knowledge-graph/NodeDetails.tsx`, `frontend/src/components/knowledge-graph/DiagnosticProbes.tsx`, `frontend/src/pages/KnowledgeGraphPage.tsx`, `frontend/src/components/ui/MasteryLabel.tsx`, `frontend/src/index.css`.
- Docs: `docs/requirements/day-08/*`, `docs/development/DAILY_LOG.md`, `docs/architecture/OVERVIEW.md`, `README.md`.

## Known limitations

- No frontend unit-test framework exists. Verification uses the TypeScript production build, one-off Node assertions for pure display helpers, and the previously recorded headless Chromium walk.
- The graph remains a fixed longest-path layout. It is not the immersive, full-viewport learning navigator planned for Day 9.
- Clicking a graph node still selects a diagnosis target. Direct navigation from a concept to its lesson is Day 9 work.
- BIGO and TREE still have no questions; the graph and diagnosis UI report missing coverage honestly.
- `bank_missing` limitations are shown for KCs present in the current diagnosis findings; an unassessed KC that is not part of the current findings has no diagnosis state for this target.

## Test results — original Day 8 implementation

- Focused graph API tests:
  `cd backend && .venv/bin/python -m pytest tests/test_knowledge_graph.py -q`
  -> **7 passed, 1 warning** (existing Starlette `TestClient` deprecation warning).
- Full backend suite: **172 passed, 1 warning**.
- Frontend build succeeded. The original Day 8 build was JS 542.87 kB and CSS 66.86 kB, with a Vite chunk-size warning.
- Previously recorded headless Chromium walk against live Uvicorn and Vite servers with temporary learners: **30/30 checks passed**. It covered graph rendering, column order, edge styles, diagnosis, probe submission, MCQ/typed input, refresh, 403 handling and no-evidence states. This browser walkthrough was not repeated during the later UX follow-up.
- Temporary browser learners were deleted from the development database after the walkthrough.

## 2026-12-21 — Learner-facing UX and investigation-order follow-up

- Corrected outcome and reason-code copy to use concept names and the agreed plain-language vocabulary. Unknown reason codes are never rendered as backend strings.
- Made question availability distinguish a missing question pool from a pool whose diagnostic questions have all been answered. A finding with zero answers is "Not assessed yet"; an absent finding is "Not checked for this diagnosis".
- Removed raw KC/question IDs from learner-facing graph nodes, concept details, diagnosis findings and diagnostic question UI.
- Changed diagnostic interaction to present only the first server-recommended question. After submission, the diagnosis refreshes and the next server-recommended question is shown. This prevents the learner from selecting a later probe out of order.
- Removed duplicated answer counts from the concept-details panel and hide the question section when no probes remain.
- Replaced red confirmed-gap styling with a muted ochre state colour; no percentages are shown.
- Aligned the graph with its fixed curriculum layout: nodes cannot be dragged; the learner can pan, zoom and fit the graph.
- Re-verified:
  - `cd backend && .venv/bin/python -m pytest tests/ -q` -> **172 passed, 1 warning**.
  - `cd frontend && npm run build` -> TypeScript and Vite production build succeeded (JS **547.63 kB**, CSS **67.32 kB**; non-blocking chunk-size warning).
  - One-off Node assertions for finding labels, question availability, unknown-reason fallback, outcome copy and graph layout -> **20 passed**.
  - `git diff --check` -> passed.
- No backend diagnosis/BKT logic, assessment grading, question-bank content, database schema or dependencies were changed in this follow-up.
- No headless browser walkthrough was available/rerun in this follow-up; the existing 30/30 browser result remains the previously recorded result, not a fresh verification.
