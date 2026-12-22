# Day 9 — Curriculum Graph Redesign Verification

**Date:** 2026-12-22  
**Branch:** `feat/day09-immersive-graph`  
**Implementation approach:** Final changes were consolidated in the primary checkout on `feat/day09-immersive-graph`; overlapping task worktrees were reviewed and backed up before cleanup. No deployment was performed.

## Scope of this update

This update replaces the previous left-to-right/longest-path graph presentation with a stage-based learning map and an explicit concept inspector.

Changed:
- `backend/content/graph.json`: 10 KCs, 4 curriculum stages, 9 edge relationships (5 required, 4 helpful); Big-O marked cross-cutting with zero direct edges.
- Graph content model, validation and public graph response schema: stage metadata and cross-cutting attribute; stage partition validation; no direct edges to cross-cutting KCs.
- Diagnosis semantics/tests: helpful-only evidence cannot be asserted as a required prerequisite root.
- Frontend types, KnowledgeGraph canvas, GraphInspector, KnowledgeGraphPage, Graph/List presentation and styling.
- Curriculum, architecture, product and Day 9 verification documentation.

No database schema, BKT parameters, answer grading, question bank or dependency changes were made.

## Automated checks

| Check | Result |
|---|---|
| Backend `pytest tests/ -q` | **175 passed**, 1 existing Starlette/httpx deprecation warning |
| Focused graph/diagnosis/question tests | 57 passed before final three graph-validator tests were added |
| Frontend `tsc -b --noEmit` | Passed |
| Vite production build | Passed |
| `git diff --check` | Passed after documentation whitespace correction |

The final production build reported:
- Main JavaScript: 556.49 kB (gzip 176.22 kB)
- CSS: 84.45 kB (gzip 17.37 kB)
- Lazy diagnosis chunks: emitted separately
- Existing non-blocking warning: main JavaScript chunk exceeds Vite's 500 kB recommendation.

## Graph contract verified

The canonical graph returns:
- 10 knowledge components.
- 4 curriculum stages.
- 9 directed prerequisite relationships.
- 5 required/solid edges.
- 4 helpful/dashed edges.
- Big-O is cross-cutting and has no direct graph edges.

Every KC appears in exactly one stage. Stage IDs are sequential. The validator rejects unknown, duplicate or missing stage KC references and rejects any direct edge with a cross-cutting KC as an endpoint. The graph remains acyclic.

## Diagnosis semantics verified

The diagnosis engine still reports evidence by path, but optional paths are not mandatory prerequisites. When evidence exists only on a helpful path and required-path evidence is unresolved, the outcome remains insufficient/inconclusive rather than promoting the helpful concept to a required root. The updated algorithm and API expectations are included in the passing full backend suite.

## Desktop and mobile browser verification

The app was opened in Zen Browser at `http://127.0.0.1:5173/knowledge-graph` with the local backend running at `http://127.0.0.1:8000`.

Visually confirmed in the authenticated desktop app:
- Four stage bands and all ten concept cards render.
- Big-O appears as a separate cross-cutting card with no arrows.
- Solid and dashed legend distinguishes required and helpful relationships.
- The inspector shows objective, author-estimated time/difficulty, actual prerequisites and dependents with rationales, plus separate View concept and Investigate actions.
- No mastery percentages or fabricated completion states are displayed.
- Node positions preserve the direct Graph -> Dijkstra route and keep Big-O out of the dependency paths.

Playwright browser interaction tests used a mocked API payload derived from the canonical graph JSON. They did not create a learner, write to the database, or modify any real learner data.

**17 UI checks passed across desktop and mobile:**
1. Ten concept cards render.
2. Nine actual graph edges render.
3. Big-O has no incoming or outgoing dependency edges.
4. Big-O handles are visually hidden.
5. Ordinary graph loading makes no diagnosis request.
6. Selecting Trees updates the inspector.
7. The Trees inspector lists Recursion as its actual required prerequisite.
8. List view shows four stages and ten cards.
9. Selecting Graphs in List view updates the same inspector.
10. Switching back to Graph restores the canvas.
11. Explicit investigation sends the diagnosis request.
12. A mocked 403 is communicated with the track-restriction message.
13. Closing investigation returns to Selected Concept mode.
14. Closing investigation clears the diagnosis error state.
15. No browser runtime exceptions occurred.
16. View concept opens the correct `/learn/TREE` route.
17. At 390×844, the page defaults to the stage-grouped List view with all ten cards and inspector present; screenshot inspection confirmed readable cards.

The authenticated graph page rendered after restarting the backend to load the updated Pydantic schema. Backend health endpoint returned HTTP 200. The local app remains available at `http://127.0.0.1:5173/knowledge-graph`.

## Deliberate product limitation

Enforced stage unlocking is not implemented. Stage bands are recommended curriculum groupings only. Hard completion locks require published lessons, learner lesson/activity state, adequate question-bank coverage for every KC, validated evidence thresholds, and a prior-knowledge assessment/exemption path. The UI does not fabricate unlock or mastery states.



## Current runtime

- Frontend: Vite dev server on `127.0.0.1:5173`.
- Backend: Uvicorn on `127.0.0.1:8000`.
- Browser: Zen Browser opened to the Knowledge Graph page.
- Final Day 9 commit: recorded in the repository history on `feat/day09-immersive-graph`.
