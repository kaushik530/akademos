# Day 9 — Immersive Knowledge Graph Workspace and Concept Navigation

## Goal

Turn the Day 8 diagnosis-focused graph page into a learning-first DSA curriculum map. The graph separates recommended curriculum stages from actual prerequisite relationships. Selecting a concept updates a persistent inspector; concept navigation and diagnosis are separate explicit actions.

## Functional requirements

1. The authenticated application shell provides a desktop sidebar toggle. Collapsing the sidebar removes its layout gutter. On mobile, the sidebar is an overlay drawer that starts closed and closes by backdrop, Escape, or navigation.
2. The Knowledge Graph uses the authenticated canonical graph endpoint as its only source of curriculum nodes, stages and edges. It renders 10 KCs, 4 recommended stages and 9 directed edges (5 required, 4 helpful) with fixed stage-based positions, pan, zoom and fit-to-view.
3. The graph uses the workspace shell, fills available page height, and displays a compact structural legend in ordinary curriculum mode.
4. Selecting a concept updates the inspector and highlights only its real adjacent edges; it does not navigate or call diagnosis. The inspector exposes separate View concept and Investigate learning gap actions.
5. Graph viewport x/y/zoom and last opened KC are persisted in a versioned, learner-scoped sessionStorage record. Storage failure must not break navigation.
6. /learn is a protected concept library backed by the canonical graph API. /learn/:conceptId is a protected concept overview showing real metadata and prerequisite/dependent concepts from the graph edges.
7. Unknown concept IDs show an honest not-found state. Full authored lesson material is not included in Day 9 and must not be fabricated.
8. The concept page provides a reliable Back to concept map action. Navigation from the graph returns to the previous graph history entry; direct links fall back to /knowledge-graph.
9. Assessment feedback offers an optional investigation action only when the submitted answer is incorrect and the server label is needs_practice or unclear. It uses the current question's primary KC and requires an explicit click.
10. /knowledge-graph?investigate=KC_ID is the only investigation entry mode. The target must be validated against the graph before any diagnosis request. Invalid values are not sent to the backend.
11. Existing Day 8 diagnosis summary and probe submission behaviour is retained in investigation mode, including server-defined probe order, safe public question data, UUID request IDs, retry handling, 409 resynchronisation and 403 track messaging.
12. Closing investigation removes the query parameter and restores ordinary curriculum mode.
13. Curriculum stages are groupings, not prerequisite edges. Stage completion is not enforced until lessons, learner activity state, question coverage and evidence thresholds can support honest gates.
14. BIGO is marked cross-cutting and cannot be an endpoint of a prerequisite edge. Solid edges are required; dashed edges are helpful and do not block access.
15. A stage-grouped List view is available as an alternative to the graph canvas.

## Architecture constraints

- Reuse the existing React, TypeScript, React Router, Vite, Tailwind and @xyflow/react stack.
- Reuse the single frontend API client and existing JWT learner identity.
- No database schema, BKT parameter, answer grading or question-bank changes. The canonical graph content, graph response schema and diagnosis handling of optional paths are changed and covered by tests.
- No second hardcoded copy of the canonical graph.
- No new dependencies.
- Do not conflate lesson completion with BKT mastery or assessment correctness.

## Verification approach

Run the frontend TypeScript check, production build to an isolated output directory, backend pytest suite, diff checks, and a browser walkthrough covering shell/drawer, graph navigation, concept library, viewport restoration, explicit investigation, and learning-track restrictions. Report only checks actually executed.
