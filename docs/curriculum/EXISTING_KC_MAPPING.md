# Existing Day 1–8 KC Mapping Report

This report documents how the 10 existing knowledge components (KCs) from the Day 1–8 `backend/content/graph.json` were mapped into the canonical Day 9 DSA curriculum, and lists the full REUSE / EXPAND / ADD classification for all 61 knowledge components in the catalog.

## 1. Preservation rules

- **No legacy KC is removed, renamed or re-keyed.** Every one of the 10 legacy KCs keeps its exact `concept_key`, name, difficulty and estimated minutes.
- **Legacy objectives are preserved verbatim.** The legacy objective from `graph.json` is the first objective in the canonical KC's `objectives` list.
- **Legacy prerequisite edges are preserved verbatim.** All 9 edges from the legacy graph keep their source, target, edge type and rationale in the Day 9 graph.
- **Existing mastery evidence is untouched.** BKT state (`bkt_state`, keyed by `kc_id == concept_key`) is the single mastery system; no second mastery store is introduced and no probabilities or answer counts are rewritten.
- **Existing learner records are adopted in place by seeding.** If a pre-Day-9 database already has a legacy `Concept` row with the same `concept_key` (learner-scoped), seeding promotes that row to canonical (`is_canonical = true`) while preserving its row id, `student_id`, `mastery`, `status` and any unrelated legacy rows. No duplicate canonical row is created.
- **Legacy flows keep working.** `backend/content/graph.json` (10 KCs / 9 edges) and its question bank remain untouched because existing assessment/diagnosis flows and tests depend on them. The Day 9 catalog is the canonical curriculum for the new curriculum APIs and adaptive roadmap; the existing 10 KCs are the initial core KCs (with `DP` and `DIJK` as Interview Ready extensions).

**Summary:** 10 legacy KCs mapped as **REUSE: 8**, **EXPAND: 2**, **ADD: 51** new KCs → **61 total KCs**.

- **REUSE** — KC keeps its identity, objective and scope, and is placed into the new hierarchy.
- **EXPAND** — KC keeps its key, name and legacy objective, while its scope/placement is broadened with additional objectives or prerequisite context.
- **ADD** — New KC authored for the Day 9 curriculum.

## 2. Legacy 10-KC mapping details

| Key | Legacy name | Action | Day 9 placement (module / topic / subtopic) | Scopes & target depths | Hard prerequisites | Soft prerequisites |
|---|---|---|---|---|---|---|
| `ARR` | Arrays | **REUSE** | arrays-and-strings / array-fundamentals / indexing-and-traversal | Fundamentals L3 Implement · Interview Ready L4 Apply | — | — |
| `BIGO` | Big-O / Time Complexity | **REUSE** | programming-dsa-foundations / complexity-analysis / asymptotic-notation | Fundamentals L3 Implement · Interview Ready L5 Optimise | — | — |
| `REC` | Recursion | **EXPAND** | programming-dsa-foundations / complexity-analysis / recursive-analysis | Fundamentals L3 Implement · Interview Ready L5 Optimise | — | — |
| `STKQ` | Stack and Queue | **REUSE** | stacks-and-queues / stack-and-queue-fundamentals / lifo-and-fifo-operations | Fundamentals L3 Implement · Interview Ready L4 Apply | `ARR` | — |
| `TREE` | Trees | **REUSE** | trees-and-bsts / binary-trees / tree-traversals | Fundamentals L3 Implement · Interview Ready L4 Apply | `REC` | — |
| `HEAP` | Heaps | **REUSE** | heaps-and-priority-queues / heap-fundamentals / heap-structure-and-operations | Fundamentals L3 Implement · Interview Ready L4 Apply | `ARR` | `TREE` |
| `GRAPH` | Graphs / BFS and DFS | **REUSE** | graphs / graph-representation-and-traversal / representation-and-traversal | Fundamentals L3 Implement · Interview Ready L5 Optimise | `STKQ` | `HASH_MAP` |
| `MEMO` | Memoization | **EXPAND** | dynamic-programming / dp-foundations / overlapping-subproblems | Fundamentals L3 Implement · Interview Ready L5 Optimise | `REC` | `HASH_MAP` |
| `DP` | Dynamic Programming (coin change target) | **REUSE** | dynamic-programming / dp-foundations / dp-formulation | Interview Ready L5 Optimise | `ARR`, `MEMO` | `DP_1D` |
| `DIJK` | Dijkstra's Algorithm | **REUSE** | graphs / weighted-shortest-paths / dijkstra | Interview Ready L5 Optimise | `GRAPH`, `HEAP` | — |

### Legacy field preservation per KC

| Key | Legacy area | Difficulty (legacy → Day 9) | Minutes (legacy → Day 9) | Legacy objective preserved as first objective | Mapping notes |
|---|---|---|---|---|---|
| `ARR` | Linear Data Structures | 1 → 1 | 25 → 25 | Yes | Same key, name, difficulty, minutes and legacy objective; array patterns added as sibling KCs. |
| `BIGO` | Algorithm Analysis | 1 → 1 | 30 → 30 | Yes | Same key, name and objective; remains a root KC and now supports multiple dependents. |
| `REC` | Control Flow & Problem Decomposition | 2 → 2 | 35 → 35 | Yes | Legacy objective preserved; scope broadened to recursive decomposition for sorting, backtracking and divide-and-conquer. |
| `STKQ` | Linear Data Structures | 1 → 1 | 25 → 25 | Yes | Same key, name and objective; stack/queue patterns are separate KCs that depend on it. |
| `TREE` | Hierarchical Data Structures | 2 → 2 | 40 → 40 | Yes | Same key, name and objective; BST and tree-property KCs extend the module around it. |
| `HEAP` | Priority Data Structures | 2 → 2 | 35 → 35 | Yes | Same key, name and objective; legacy hard ARR and soft TREE prerequisites preserved. |
| `GRAPH` | Graph Algorithms | 2 → 2 | 45 → 45 | Yes | Same key, name and objective; legacy STKQ hard prerequisite preserved and soft hashing support added. |
| `MEMO` | Dynamic Programming Foundations | 2 → 2 | 35 → 35 | Yes | Legacy objective preserved; scope broadened as the bridge from recursion to both top-down and bottom-up DP. |
| `DP` | Dynamic Programming | 3 → 3 | 50 → 50 | Yes | Same key, name, objective and legacy hard MEMO/ARR prerequisites; an Interview Ready extension KC. |
| `DIJK` | Graph Algorithms | 3 → 3 | 45 → 45 | Yes | Same key, name, objective and legacy GRAPH/HEAP hard prerequisites; an Interview Ready extension KC. |

### Legacy fields and rationale (verbatim from `backend/content/graph.json`)

- **`ARR` — Arrays:** Index contiguous sequences safely, compute bounds, and iterate over fixed-size tables.
- **`BIGO` — Big-O / Time Complexity:** Determine asymptotic time and space complexity from loops, recurrence size, and state counts.
- **`REC` — Recursion:** Formulate base cases, recursive transitions, and call-stack execution traces without infinite recursion.
- **`STKQ` — Stack and Queue:** Select LIFO or FIFO buffering and trace push/pop or enqueue/dequeue operations.
- **`TREE` — Trees:** Traverse binary and general trees recursively and reason about height and subtree properties.
- **`HEAP` — Heaps:** Maintain heap-order invariants in an array-backed complete tree for extract-min and push operations.
- **`GRAPH` — Graphs / BFS and DFS:** Represent graphs with adjacency lists and execute BFS/DFS traversals with visited tracking.
- **`MEMO` — Memoization:** Identify overlapping recursive subproblems and cache results keyed by changing state parameters.
- **`DP` — Dynamic Programming (coin change target):** Define DP states, recurrence transitions, and base cases to solve optimization problems such as coin change.
- **`DIJK` — Dijkstra's Algorithm:** Compute single-source shortest paths on non-negative weighted graphs using priority-queue edge relaxation.

### Legacy prerequisite edges preserved in the Day 9 graph

| From | To | Type | Rationale |
|---|---|---|---|
| `REC` | `TREE` | hard | Standard tree traversals and structural queries rely on recursive subtree decomposition. |
| `REC` | `MEMO` | hard | Top-down memoization wraps an existing recursive formulation with a subproblem cache. |
| `MEMO` | `DP` | hard | Memoizing overlapping subproblems bridges recursive search and DP state transitions. |
| `ARR` | `DP` | hard | DP tables index and update subproblem values stored in 1D or 2D arrays. |
| `ARR` | `HEAP` | hard | Binary heaps store parent-child relationships using array index arithmetic. |
| `STKQ` | `GRAPH` | hard | BFS uses a queue frontier and iterative DFS uses an explicit stack. |
| `GRAPH` | `DIJK` | hard | Dijkstra's algorithm extends graph traversal over adjacency lists with edge relaxation. |
| `HEAP` | `DIJK` | hard | Efficient Dijkstra implementations extract the minimum-distance frontier vertex using a min-heap. |
| `TREE` | `HEAP` | soft | Conceptual familiarity with complete binary trees supports reasoning about heap structure. |

The legacy hard chain is intact (`REC -> MEMO -> DP`, `REC -> TREE`, `ARR -> HEAP`, `ARR -> DP`, `REC -> GRAPH`, `STKQ -> GRAPH`, `GRAPH -> DIJK`, `HEAP -> DIJK`) plus the legacy soft edge `TREE -> HEAP`. In the Day 9 graph these are joined by 90 additional explicit edges (total 99: 77 hard, 22 soft); duplicate pairs were removed before authoring new edges.

## 3. Full 61-KC REUSE / EXPAND / ADD classification

| # | KC key | Name | Module | Action | Scopes | Notes |
|---:|---|---|---|---|---|---|
| 1 | `BIGO` | Big-O / Time Complexity | `programming-dsa-foundations` | **REUSE** | fundamentals, interview_ready | Same key, name and objective; remains a root KC and now supports multiple dependents. |
| 2 | `COMP_AMORTIZED` | Amortized Analysis | `programming-dsa-foundations` | **ADD** | fundamentals, interview_ready | New knowledge component in module programming-dsa-foundations; authored for the Day 9 curriculum. |
| 3 | `REC` | Recursion | `programming-dsa-foundations` | **EXPAND** | fundamentals, interview_ready | Legacy objective preserved; scope broadened to recursive decomposition for sorting, backtracking and divide-and-conquer. |
| 4 | `FOUND_MEMORY` | Memory Layout & References | `programming-dsa-foundations` | **ADD** | fundamentals, interview_ready | New knowledge component in module programming-dsa-foundations; authored for the Day 9 curriculum. |
| 5 | `ARR` | Arrays | `arrays-and-strings` | **REUSE** | fundamentals, interview_ready | Same key, name, difficulty, minutes and legacy objective; array patterns added as sibling KCs. |
| 6 | `ARR_TWOPTR` | Two Pointers | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 7 | `ARR_PREFIX` | Prefix Sums | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 8 | `ARR_SLIDING` | Sliding Window | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 9 | `ARR_2D` | 2D Arrays & Matrices | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 10 | `STR_BASIC` | Strings & Character Arrays | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 11 | `STR_ANAGRAM` | Anagram & Palindrome Checks | `arrays-and-strings` | **ADD** | fundamentals, interview_ready | New knowledge component in module arrays-and-strings; authored for the Day 9 curriculum. |
| 12 | `SEARCH_BINARY` | Binary Search | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 13 | `SEARCH_BOUNDS` | Binary Search on Boundaries & Answer | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 14 | `SORT_ELEMENTARY` | Bubble, Selection & Insertion Sort | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 15 | `SORT_MERGE` | Merge Sort | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 16 | `SORT_QUICK` | Quick Sort & Partitioning | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 17 | `SORT_CUSTOM` | Comparator Sorting & Stability | `searching-and-sorting` | **ADD** | fundamentals, interview_ready | New knowledge component in module searching-and-sorting; authored for the Day 9 curriculum. |
| 18 | `HASH_COLLISION` | Hash Functions & Collision Resolution | `hashing` | **ADD** | fundamentals, interview_ready | New knowledge component in module hashing; authored for the Day 9 curriculum. |
| 19 | `HASH_MAP` | Hash Maps & Sets | `hashing` | **ADD** | fundamentals, interview_ready | New knowledge component in module hashing; authored for the Day 9 curriculum. |
| 20 | `HASH_FREQ` | Frequency Maps & Counting | `hashing` | **ADD** | fundamentals, interview_ready | New knowledge component in module hashing; authored for the Day 9 curriculum. |
| 21 | `HASH_GROUP` | Grouping & Deduplication | `hashing` | **ADD** | fundamentals, interview_ready | New knowledge component in module hashing; authored for the Day 9 curriculum. |
| 22 | `LL_BASIC` | Singly Linked Lists | `linked-lists` | **ADD** | fundamentals, interview_ready | New knowledge component in module linked-lists; authored for the Day 9 curriculum. |
| 23 | `LL_REVERSE` | Linked List Reversal | `linked-lists` | **ADD** | fundamentals, interview_ready | New knowledge component in module linked-lists; authored for the Day 9 curriculum. |
| 24 | `LL_POINTERS` | Fast & Slow Pointers | `linked-lists` | **ADD** | fundamentals, interview_ready | New knowledge component in module linked-lists; authored for the Day 9 curriculum. |
| 25 | `LL_CYCLE` | Cycle Detection | `linked-lists` | **ADD** | fundamentals, interview_ready | New knowledge component in module linked-lists; authored for the Day 9 curriculum. |
| 26 | `STKQ` | Stack and Queue | `stacks-and-queues` | **REUSE** | fundamentals, interview_ready | Same key, name and objective; stack/queue patterns are separate KCs that depend on it. |
| 27 | `STACK_EXPR` | Parentheses & Expression Evaluation | `stacks-and-queues` | **ADD** | fundamentals, interview_ready | New knowledge component in module stacks-and-queues; authored for the Day 9 curriculum. |
| 28 | `STACK_MONOTONIC` | Monotonic Stack | `stacks-and-queues` | **ADD** | fundamentals, interview_ready | New knowledge component in module stacks-and-queues; authored for the Day 9 curriculum. |
| 29 | `QUEUE_WINDOW` | Monotonic Queue & Sliding Window Maximum | `stacks-and-queues` | **ADD** | fundamentals, interview_ready | New knowledge component in module stacks-and-queues; authored for the Day 9 curriculum. |
| 30 | `TREE` | Trees | `trees-and-bsts` | **REUSE** | fundamentals, interview_ready | Same key, name and objective; BST and tree-property KCs extend the module around it. |
| 31 | `TREE_DEPTH` | Tree Depth, Height & Diameter | `trees-and-bsts` | **ADD** | fundamentals, interview_ready | New knowledge component in module trees-and-bsts; authored for the Day 9 curriculum. |
| 32 | `TREE_LCA` | Lowest Common Ancestor | `trees-and-bsts` | **ADD** | interview_ready | New knowledge component in module trees-and-bsts; authored for the Day 9 curriculum. |
| 33 | `BST_OPS` | Binary Search Tree Operations | `trees-and-bsts` | **ADD** | fundamentals, interview_ready | New knowledge component in module trees-and-bsts; authored for the Day 9 curriculum. |
| 34 | `BST_BALANCED` | Balanced Trees Overview | `trees-and-bsts` | **ADD** | fundamentals, interview_ready | New knowledge component in module trees-and-bsts; authored for the Day 9 curriculum. |
| 35 | `HEAP` | Heaps | `heaps-and-priority-queues` | **REUSE** | fundamentals, interview_ready | Same key, name and objective; legacy hard ARR and soft TREE prerequisites preserved. |
| 36 | `HEAP_SORT` | Heap Construction & Heap Sort | `heaps-and-priority-queues` | **ADD** | fundamentals, interview_ready | New knowledge component in module heaps-and-priority-queues; authored for the Day 9 curriculum. |
| 37 | `HEAP_TOPK` | Top-K & Streaming Selection | `heaps-and-priority-queues` | **ADD** | fundamentals, interview_ready | New knowledge component in module heaps-and-priority-queues; authored for the Day 9 curriculum. |
| 38 | `GRAPH` | Graphs / BFS and DFS | `graphs` | **REUSE** | fundamentals, interview_ready | Same key, name and objective; legacy STKQ hard prerequisite preserved and soft hashing support added. |
| 39 | `DIJK` | Dijkstra's Algorithm | `graphs` | **REUSE** | interview_ready | Same key, name, objective and legacy GRAPH/HEAP hard prerequisites; an Interview Ready extension KC. |
| 40 | `GRAPH_TOPO` | Topological Sort & DAG Scheduling | `graphs` | **ADD** | fundamentals, interview_ready | New knowledge component in module graphs; authored for the Day 9 curriculum. |
| 41 | `GRAPH_DSU` | Disjoint Set Union (Union-Find) | `graphs` | **ADD** | fundamentals, interview_ready | New knowledge component in module graphs; authored for the Day 9 curriculum. |
| 42 | `GRAPH_MST` | Minimum Spanning Trees (Kruskal & Prim) | `graphs` | **ADD** | interview_ready | New knowledge component in module graphs; authored for the Day 9 curriculum. |
| 43 | `GREEDY_BASIC` | Greedy Choice Property & Exchange Arguments | `greedy` | **ADD** | fundamentals, interview_ready | New knowledge component in module greedy; authored for the Day 9 curriculum. |
| 44 | `GREEDY_SCHEDULE` | Interval Scheduling & Activity Selection | `greedy` | **ADD** | fundamentals, interview_ready | New knowledge component in module greedy; authored for the Day 9 curriculum. |
| 45 | `GREEDY_COINS` | Greedy Coin Change & Counterexamples | `greedy` | **ADD** | fundamentals, interview_ready | New knowledge component in module greedy; authored for the Day 9 curriculum. |
| 46 | `GREEDY_REACH` | Jump Game & Reachability Greedy | `greedy` | **ADD** | fundamentals, interview_ready | New knowledge component in module greedy; authored for the Day 9 curriculum. |
| 47 | `BACKTRACK_BASIC` | Backtracking Decision Trees | `backtracking` | **ADD** | fundamentals, interview_ready | New knowledge component in module backtracking; authored for the Day 9 curriculum. |
| 48 | `BACKTRACK_PRUNE` | Constraint Propagation & Pruning | `backtracking` | **ADD** | fundamentals, interview_ready | New knowledge component in module backtracking; authored for the Day 9 curriculum. |
| 49 | `BACKTRACK_SUBSETS` | Subsets, Permutations & Combinations | `backtracking` | **ADD** | fundamentals, interview_ready | New knowledge component in module backtracking; authored for the Day 9 curriculum. |
| 50 | `BACKTRACK_GRID` | Grid Search & Word Paths | `backtracking` | **ADD** | fundamentals, interview_ready | New knowledge component in module backtracking; authored for the Day 9 curriculum. |
| 51 | `MEMO` | Memoization | `dynamic-programming` | **EXPAND** | fundamentals, interview_ready | Legacy objective preserved; scope broadened as the bridge from recursion to both top-down and bottom-up DP. |
| 52 | `DP_1D` | 1D Dynamic Programming | `dynamic-programming` | **ADD** | fundamentals, interview_ready | New knowledge component in module dynamic-programming; authored for the Day 9 curriculum. |
| 53 | `DP` | Dynamic Programming (coin change target) | `dynamic-programming` | **REUSE** | interview_ready | Same key, name, objective and legacy hard MEMO/ARR prerequisites; an Interview Ready extension KC. |
| 54 | `DP_2D` | 2D DP: Grids & Paths | `dynamic-programming` | **ADD** | fundamentals, interview_ready | New knowledge component in module dynamic-programming; authored for the Day 9 curriculum. |
| 55 | `DP_SEQUENCE` | Sequence DP: LCS & LIS | `dynamic-programming` | **ADD** | fundamentals, interview_ready | New knowledge component in module dynamic-programming; authored for the Day 9 curriculum. |
| 56 | `DP_KNAPSACK` | 0/1 & Unbounded Knapsack | `dynamic-programming` | **ADD** | fundamentals, interview_ready | New knowledge component in module dynamic-programming; authored for the Day 9 curriculum. |
| 57 | `ADV_BITS` | Bitwise Operations & Tricks | `advanced-problem-solving-patterns` | **ADD** | fundamentals, interview_ready | New knowledge component in module advanced-problem-solving-patterns; authored for the Day 9 curriculum. |
| 58 | `ADV_INTERVALS` | Interval Merging & Sweeping | `advanced-problem-solving-patterns` | **ADD** | fundamentals, interview_ready | New knowledge component in module advanced-problem-solving-patterns; authored for the Day 9 curriculum. |
| 59 | `ADV_DIFF` | Difference Arrays & Range Updates | `advanced-problem-solving-patterns` | **ADD** | fundamentals, interview_ready | New knowledge component in module advanced-problem-solving-patterns; authored for the Day 9 curriculum. |
| 60 | `ADV_DIVCONQ` | Divide-and-Conquer Decomposition | `advanced-problem-solving-patterns` | **ADD** | fundamentals, interview_ready | New knowledge component in module advanced-problem-solving-patterns; authored for the Day 9 curriculum. |
| 61 | `ADV_TRADEOFF` | Data Structure & Complexity Trade-offs | `advanced-problem-solving-patterns` | **ADD** | fundamentals, interview_ready | New knowledge component in module advanced-problem-solving-patterns; authored for the Day 9 curriculum. |

## 4. How the mapping is verified

- `backend/tests/test_curriculum_catalog.py::test_existing_ten_kcs_are_preserved_and_classified` checks keys, names, difficulty, estimated minutes, legacy objective preservation, action counts and the REUSE/EXPAND set.
- `backend/tests/test_curriculum_catalog.py::test_existing_kc_mapping_validation_rejects_missing_or_altered_entries` checks that validator rejects missing/altered mapping entries.
- `backend/tests/test_curriculum_catalog.py::test_legacy_nine_prerequisite_edges_are_preserved_verbatim` checks all 9 legacy edges retain type and rationale.
- `backend/tests/test_curriculum_seed.py::test_seeding_adopts_legacy_learner_concept_without_losing_id_or_mastery` simulates a pre-Day-9 database and verifies row id, `student_id`, `mastery`, `status` and unrelated legacy concepts are preserved while metadata is attached.
- `backend/tests/test_curriculum_seed.py::test_seeding_preserves_learners_assessment_history_bkt_and_preferences` verifies seeding and a full `init_db()` leave users, preferences, responses, `bkt_state` and `bkt_trace` byte-for-byte unchanged and leave progress output unchanged.
- `backend/tests/test_adaptive_service_canonical.py` verifies the legacy adaptive service uses canonical DSA rows instead of the former generic five-stage scaffold and never mutates canonical mastery.

