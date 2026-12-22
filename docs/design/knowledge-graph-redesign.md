# Akademos Knowledge Graph — Curriculum and Interface v2

**Date:** 22 December 2026  
**Branch:** `feat/day09-immersive-graph`  
**Implementation:** Direct, single-worktree update; no agents or deployment.

## Product principle

The graph is a visual explanation of the curriculum, not an illustration that needs to look symmetrical. Every arrow must correspond to a reviewed relationship in the curriculum data. Empty space and asymmetry are preferable to invented dependencies.

The graph has three separate ideas:

1. **Stages** describe a recommended progression through the curriculum.
2. **Prerequisite edges** describe actual conceptual dependencies between two specific knowledge components.
3. **Cross-cutting skills** are applied throughout learning and do not create prerequisite links or locks.

Stages are not dependency edges. Stage placement alone does not mean one concept is a prerequisite for every concept in the next stage.

## Curriculum stages

| Stage | Name | Concepts |
|---|---|---|
| 1 | Concrete foundations | Arrays; Stack & Queue; Recursion |
| 2 | Reasoning and structural models | Big-O; Trees; Graphs/BFS/DFS; Memoization |
| 3 | Specialized structures and techniques | Heaps/Priority Queues; Dynamic Programming |
| 4 | Applied algorithms | Dijkstra's Algorithm |

Big-O is introduced after concrete examples have been encountered. It is marked as a cross-cutting analytical skill: learners apply it to algorithms in later lessons. It has no incoming or outgoing dependency edges.

## Relationship model

The graph contains 9 directed edges: 5 required relationships and 4 helpful routes.

| Prerequisite | Concept | Relationship | Reason in the current authored curriculum |
|---|---|---|---|
| Recursion | Trees | Required | The current tree lesson uses recursive traversals and subtree decomposition. |
| Recursion | Memoization | Required | The current memoization lesson focuses on top-down caching of recursively defined subproblems. |
| Stack & Queue | Graphs/BFS/DFS | Required | The combined lesson uses a queue frontier for BFS and stack/call-stack reasoning for DFS. |
| Arrays | Heaps | Required | The current heap lesson uses an array-backed complete tree and parent/child index arithmetic. |
| Graphs/BFS/DFS | Dijkstra | Required | Dijkstra operates on weighted graphs and relaxes outgoing edges. |
| Trees | Heaps | Helpful | Tree structure helps explain heap shape, but the array-backed heap can be taught without previous tree-traversal mastery. |
| Arrays | Dynamic Programming | Helpful | Arrays are convenient for tabulation, but other state representations are possible. |
| Memoization | Dynamic Programming | Helpful | Memoization is the top-down route; bottom-up tabulation does not require prior memoization mastery. |
| Heaps | Dijkstra | Helpful | A min-heap efficiently implements the priority queue; a linear-scan implementation can still teach Dijkstra. |

These are curriculum design decisions grounded in the current authored scope and referenced teaching materials. They are recorded as internal design review, not claimed to be independently peer-reviewed or empirically validated. As lessons are revised, the graph edges must be reviewed alongside the lesson objectives.

## Visual grammar

| Visual element | Meaning |
|---|---|
| Solid thin arrow | Required prerequisite |
| Dashed thin arrow | Helpful learning route, not a gate |
| Stage band | Recommended curriculum grouping, not an edge |
| Separate cross-cutting card | Skill applied across stages; no prerequisite edge |
| Selected card outline | Current inspector selection; no mastery implication |
| Diagnosis evidence color/text | Only shown in explicit investigation mode and only from learner evidence |

Use a warm paper background, dark ink text, muted olive and stone accents, hairline borders and small shadows. Avoid gradients, glows, decorative icons on every node, fake checkmarks and progress percentages. Keep node text compact; the inspector carries the objective, relationship rationales and next actions.

## Interactions implemented

- Authenticated graph API supplies all KCs, stages and edges. The client does not maintain a second copy of the curriculum.
- Graph view and grouped List view share a selected concept and inspector.
- Selecting a node highlights its actual adjacent relationships and updates the inspector; it does not automatically navigate or trigger diagnosis.
- Inspector lists direct prerequisites and dependents with their edge kind and rationale.
- “View concept” navigates to the protected concept page.
- “Investigate learning gap” explicitly opens the existing diagnosis mode.
- Diagnosis summary and probes remain lazy-loaded and only appear after investigation is requested.
- Fit, zoom and canvas pan remain available. Nodes are fixed.
- Keyboard focus is on each concept button; the stage background is decorative.
- Graph viewport and selected concept use a versioned, learner-scoped session storage key.
- List mode offers a compact stage-grouped alternative, especially for narrow screens.

## Diagnosis semantics

Optional links can surface a helpful review topic, but they cannot be treated as mandatory prerequisites or asserted as confirmed root causes. Required-path evidence takes precedence. If a helpful-only path is unresolved, the result stays inconclusive rather than claiming the target itself is the only problem. This change is covered in the diagnosis engine and API tests.

## Progression gate limitation

The four stages are presently curriculum groupings and learning order, not enforced completion locks. The current MVP does not have published lessons for all KCs or complete guided/reassessment coverage, especially for Big-O and Trees. It would be misleading to lock later stages based on unvalidated BKT thresholds or invented completion state. Actual stage unlocking must wait for:
- published lessons and a learner lesson/activity state model;
- adequate diagnostic, guided and reassessment coverage for each KC;
- validated evidence thresholds and a transparent exemption/diagnostic route for prior knowledge;
- explicit stage-gate tests, including how missing question-bank coverage behaves.

Until then the graph displays stages and true relationships but does not claim a learner has unlocked or mastered a stage.

## Validation

- [x] 10 KCs and 4 curriculum stages are loaded from validated canonical content.
- [x] Every KC belongs to exactly one stage.
- [x] Cross-cutting KCs cannot be connected by direct prerequisite edges.
- [x] 9 edges are represented as 5 required and 4 helpful relationships.
- [x] Big-O has no direct graph edges.
- [x] API response includes KC metadata, stage groups and edge rationale/type.
- [x] Selecting a concept updates the inspector without navigation or diagnosis.
- [x] Diagnosis is explicit and optional-path evidence cannot become a mandatory root.
- [x] Backend full suite: 172 passed.
- [x] Frontend TypeScript check and Vite production build passed.
- [x] Desktop authenticated browser view rendered after backend restart.
- [ ] Mobile visual QA and a physical pointer test of Graph/List, inspector and diagnosis actions remain to be completed.

## References

1. React Flow, Layouting nodes: https://reactflow.dev/learn/layouting/layouting
2. MIT 6.006, Introduction to Algorithms: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/
3. IIT Palakkad, Data Structures and Algorithms course materials: https://iitpkd.ac.in/
4. Susnjak, T., Ramaswami, G. S. & Mathrani, A. (2022). Learning analytics dashboard: a tool for providing actionable insights to learners. *International Journal of Educational Technology in Higher Education*, 19, 12. https://doi.org/10.1186/s41239-021-00313-7
