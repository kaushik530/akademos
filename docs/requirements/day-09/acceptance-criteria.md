# Day 9 — Acceptance Criteria

## Application shell

- [x] Authenticated pages expose an accessible sidebar mode control.
- [x] Desktop sidebar supports pinned and edge-reveal modes with smooth transitions.
- [x] Mobile drawer starts closed, overlays content, and closes by backdrop, Escape and navigation.
- [x] Existing navigation, preferences, learner profile and logout remain functional.

## Curriculum graph and data contract

- [x] The page loads the canonical graph from authenticated `GET /api/knowledge-graph`.
- [x] The graph contains 10 KCs, 4 curriculum stages and 9 directed relationships.
- [x] Five required relationships render as solid arrows; four helpful routes render as dashed arrows.
- [x] BIGO is a cross-cutting analytical skill with no direct prerequisite edges.
- [x] Every KC belongs to exactly one validated stage.
- [x] The graph validator rejects cross-cutting KCs as edge endpoints and rejects incomplete stage partitions.
- [x] Stage grouping is visually separate from dependency edges.
- [x] Helpful edges are not treated as mandatory gates in diagnosis.
- [x] No fake mastery, completion, unlocked or progress states are displayed.
- [x] Nodes are fixed; canvas pan, zoom and Fit map remain available.

## Graph interaction and concept inspector

- [x] Graph view and stage-grouped List view are implemented.
- [x] The inspector shows the selected KC objective, area, author-estimated difficulty/time, direct prerequisites and dependents with rationales.
- [x] Inspector provides separate View concept and Investigate learning gap actions.
- [x] Selecting a concept does not navigate or automatically request diagnosis.
- [x] Diagnosis remains an explicit query-parameter mode and its UI is lazy-loaded.
- [x] Playwright browser test for node selection and Graph/List switching.
- [x] Playwright browser test for View concept and Investigate learning gap actions.
- [x] Mocked 403 track restriction is displayed; closing investigation returns to normal mode.

## Existing concept routes and diagnosis

- [x] The protected `/learn` route displays the 10 graph-backed concepts.
- [x] The protected `/learn/:conceptId` route shows real metadata and graph-derived prerequisites/dependents.
- [x] Unknown concept IDs show not-found; authored lesson content is not fabricated.
- [x] Assessment feedback exposes investigation only after an incorrect answer with label `needs_practice` or `unclear`.
- [x] Invalid investigation targets are rejected before diagnosis requests.
- [x] Helpful-only evidence cannot be promoted to a required diagnosis root.
- [x] Existing diagnosis probes retain server order, UUID retry semantics, 409 recovery and Fundamentals 403 behavior in backend regression tests.

## Quality and scope

- [x] Backend full test suite: 175 passed, 1 existing Starlette/httpx deprecation warning.
- [x] Frontend TypeScript check passes.
- [x] Vite production build passes.
- [x] `git diff --check` passes.
- [x] Authenticated desktop graph rendering was visually inspected.
- [x] Mobile 390×844 List fallback and inspector layout visually checked.
- [x] No database schema, BKT parameter, answer grading or question-bank changes.
- [x] No new dependencies.
- [x] Curriculum, architecture and verification documentation updated.

**Verification record:** See [verification-report.md](verification-report.md).  
**Status:** Curriculum model, API, frontend implementation, automated checks, desktop/mobile visual QA and Playwright interaction checks completed. The implementation is committed on `feat/day09-immersive-graph`.
