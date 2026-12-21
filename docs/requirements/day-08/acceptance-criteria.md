# Day 8 — Acceptance Criteria

## Graph API and visualization

- [x] `GET /api/knowledge-graph` requires a valid bearer JWT and returns the canonical 10 KCs and 9 edges from `load_graph()`; missing/invalid tokens return 401.
- [x] Graph endpoint is read-only and returns the same canonical graph for every authenticated learner (not filtered by learning track).
- [x] Frontend renders all 10 nodes and 9 edges from the API, with edge direction prerequisite -> dependent; hard edges are solid and soft edges are dashed.
- [x] Layout columns match the approved longest-path order: ARR/BIGO/REC/STKQ (0), TREE/MEMO/GRAPH (1), HEAP/DP (2), DIJK (3); prerequisite direction includes TREE -> HEAP -> DIJK.
- [x] Zoom, pan, fit control, and a legend covering edge types, finding states, target, and question-coverage limitations are present.
- [x] Nodes use fixed curriculum-derived positions and cannot be dragged; canvas pan and zoom do not alter the canonical layout.
- [x] Node evidence styling uses muted, non-red states: confirmed = ochre, suspected = amber, rejected = muted green, inconclusive = neutral, unassessed = grey. No percentages are displayed.
- [x] Missing question coverage is shown separately from learner evidence; the graph uses a compact "No questions yet" label rather than presenting it as a knowledge gap.

## Diagnosis and learner-facing language

- [x] Clicking a node selects it as the diagnosis target and shows real diagnosis data from `GET /api/diagnosis/{target_kc}`; no learner evidence is hardcoded.
- [x] Target evidence is shown separately from the diagnosis outcome; raw BKT probabilities are never shown.
- [x] Outcome headings and details use learner-facing language for all five backend outcomes.
- [x] Finding states distinguish confirmed, suspected, rejected, inconclusive, not assessed yet, and not checked for this diagnosis.
- [x] Question availability distinguishes a missing question bank (`bank_missing`) from a question pool whose diagnostic questions are all answered (`all_probes_answered`).
- [x] No-prerequisite wording is shown only when the backend supplies `no_prerequisites`; an empty findings list alone is not treated as proof that no prerequisites exist.
- [x] Unknown reason codes are replaced with "More detail isn't available."; backend reason strings and raw outcome identifiers are not rendered.
- [x] Concept details show prerequisites/dependents and a compact diagnosis status where relevant; target/finding answer counts are not duplicated in the concept details panel.
- [x] Raw KC IDs and question IDs are not displayed in the learner-facing node, inspector, diagnosis summary, or probe UI.

## Diagnostic questions

- [x] Recommended probes render learner-safe public questions; MCQ options and typed input both work; answer keys are not sent before submission.
- [x] Only the first currently recommended probe is presented. Learners cannot choose a later probe or reorder the investigation; after submission the diagnosis is refreshed and the next probe is taken from the updated server response.
- [x] Probe submission uses `POST /api/assessments/submit` with a UUID `request_id` per attempt, prevents double submission, and refreshes diagnosis and graph state on success.
- [x] HTTP 409 responses resync the diagnosis and show a message without inventing a result.
- [x] Fundamentals 403 shows a clear learning-track message using the concept name, hides diagnosis/probes for that target, and does not auto-switch the target or track.
- [x] Empty question sections are hidden when no recommended probes remain; coverage limitations and exhausted probe pools are explained in the findings/reasons instead.

## Scope and verification

- [x] No changes to the Day 5 diagnosis algorithm, BKT, grading, question-bank content, database schema, or LLM behavior; no new dependencies or frontend test framework.
- [x] Required docs exist (`docs/requirements/day-08/requirements.md`, `acceptance-criteria.md`, `out-of-scope.md`); `DAILY_LOG.md` records Days 5–7 (backfilled), Day 8, and the Day 8 follow-up.
- [x] Full backend suite passes: **172 passed, 1 warning**.
- [x] Frontend production build passes; the current build reports JS 547.63 kB and CSS 67.32 kB, with a non-blocking Vite chunk-size warning.
- [x] One-off Node assertions for display states, question availability, unknown-reason fallback, outcome copy and graph layout pass: **20 passed**.
- [x] The previously recorded headless Chromium Day 8 walkthrough passed **30/30 checks**. It was not rerun during the 2026-12-21 UX follow-up.
- [x] Generated files under `frontend/dist/` and `frontend/node_modules/` are not staged or committed. The production build regenerated tracked `dist/` outputs; those remain uncommitted with the other pre-existing working-tree changes.
- [x] No automatic commit or Git history change.
