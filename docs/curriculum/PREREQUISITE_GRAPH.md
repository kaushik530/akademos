# Prerequisite Graph

The Day 9 prerequisite graph is a directed acyclic graph (DAG) over the 61 canonical knowledge components. It is defined in `backend/app/curriculum/dsa_prerequisites.py` and stored in PostgreSQL in `curriculum_prerequisites`. The same validated edges are exposed by `GET /api/curriculum/graph` and used by the adaptive engine for eligibility.

## 1. Summary

| Property | Value |
|---|---|
| Nodes (knowledge components) | 61 |
| Total directed edges | 99 |
| Hard edges | 77 |
| Soft edges | 22 |
| Legacy Day 1–8 edges preserved verbatim | 9 |
| New Day 9 edges | 90 |
| Root KCs (no prerequisites) | `BIGO`, `REC`, `FOUND_MEMORY`, `ARR` |
| Terminal leaf KCs (no dependents) | 33 |
| KCs with two or more hard prerequisites | 19 |
| KCs with two or more total dependents | 20 |
| Edges between adjacent declaration positions | 19 of 99 |

**Hard vs soft edges**

- **Hard (`hard`)** — a genuine educational prerequisite. The adaptive engine does not unlock the dependent KC until every in-scope hard prerequisite has reached `looks_solid` mastery. A weak, attempted KC with unmet hard prerequisites stays locked and is never recommended as "next".
- **Soft (`soft`)** — a recommended conceptual connection. Soft edges are shown in the graph and on concept pages but never gate eligibility or unlock logic.
- Multiple hard prerequisites are normal (for example `DIJK` requires both `GRAPH` and `HEAP`). Hard prerequisites are not inferred from catalog order, and there is no rule making every KC a prerequisite of the next one: only 19 of 99 edges connect adjacent declaration positions, the graph has 4 roots and multiple terminal leaves, and modules branch into independent sub-branches.

## 2. Validation and graph utilities

- `backend/app/algorithms/graph.py` provides `bfs`, deterministic `top_kahn_order(nodes, edges, priority=...)` and `find_cycle`. `top_kahn_order` raises `ValueError` including cycle detail when no complete topological order exists; the validator converts that into `CurriculumValidationError`.
- `backend/app/curriculum/curriculum_validator.py` rejects cycles, unknown endpoints, self edges, duplicate pairs, unsupported edge types, missing rationale and missing/unknown edge fields. It also verifies that the catalog declaration order is a valid topological order.
- `backend/app/models/curriculum.py` enforces unique `(from_concept_key, to_concept_key)` pairs, `from_concept_key <> to_concept_key` and `edge_type IN ('hard', 'soft')` at the database level.
- Catalog KC declaration order is validated as a valid topological order of the prerequisite DAG; `CurriculumCatalog.topological_order()` re-derives it with `top_kahn_order` using curriculum order as the deterministic priority.

## 3. Roots, branching and unlock potential

| KC | Module | Hard dependents | All dependents |
|---|---|---:|---:|
| `BIGO` — Big-O / Time Complexity | `programming-dsa-foundations` | 2 | 7 |
| `COMP_AMORTIZED` — Amortized Analysis | `programming-dsa-foundations` | 0 | 0 |
| `REC` — Recursion | `programming-dsa-foundations` | 7 | 7 |
| `FOUND_MEMORY` — Memory Layout & References | `programming-dsa-foundations` | 2 | 2 |
| `ARR` — Arrays | `arrays-and-strings` | 20 | 20 |
| `ARR_TWOPTR` — Two Pointers | `arrays-and-strings` | 0 | 2 |
| `ARR_PREFIX` — Prefix Sums | `arrays-and-strings` | 1 | 1 |
| `ARR_SLIDING` — Sliding Window | `arrays-and-strings` | 1 | 1 |
| `ARR_2D` — 2D Arrays & Matrices | `arrays-and-strings` | 1 | 1 |
| `STR_BASIC` — Strings & Character Arrays | `arrays-and-strings` | 1 | 3 |
| `STR_ANAGRAM` — Anagram & Palindrome Checks | `arrays-and-strings` | 0 | 0 |
| `SEARCH_BINARY` — Binary Search | `searching-and-sorting` | 2 | 2 |
| `SEARCH_BOUNDS` — Binary Search on Boundaries & Answer | `searching-and-sorting` | 0 | 0 |
| `SORT_ELEMENTARY` — Bubble, Selection & Insertion Sort | `searching-and-sorting` | 0 | 3 |
| `SORT_MERGE` — Merge Sort | `searching-and-sorting` | 1 | 1 |
| `SORT_QUICK` — Quick Sort & Partitioning | `searching-and-sorting` | 0 | 0 |
| `SORT_CUSTOM` — Comparator Sorting & Stability | `searching-and-sorting` | 3 | 5 |
| `HASH_COLLISION` — Hash Functions & Collision Resolution | `hashing` | 1 | 1 |
| `HASH_MAP` — Hash Maps & Sets | `hashing` | 3 | 6 |
| `HASH_FREQ` — Frequency Maps & Counting | `hashing` | 0 | 0 |
| `HASH_GROUP` — Grouping & Deduplication | `hashing` | 0 | 0 |
| `LL_BASIC` — Singly Linked Lists | `linked-lists` | 2 | 2 |
| `LL_REVERSE` — Linked List Reversal | `linked-lists` | 0 | 0 |
| `LL_POINTERS` — Fast & Slow Pointers | `linked-lists` | 1 | 1 |
| `LL_CYCLE` — Cycle Detection | `linked-lists` | 0 | 0 |
| `STKQ` — Stack and Queue | `stacks-and-queues` | 4 | 5 |
| `STACK_EXPR` — Parentheses & Expression Evaluation | `stacks-and-queues` | 0 | 0 |
| `STACK_MONOTONIC` — Monotonic Stack | `stacks-and-queues` | 0 | 0 |
| `QUEUE_WINDOW` — Monotonic Queue & Sliding Window Maximum | `stacks-and-queues` | 0 | 0 |
| `TREE` — Trees | `trees-and-bsts` | 4 | 6 |
| `TREE_DEPTH` — Tree Depth, Height & Diameter | `trees-and-bsts` | 0 | 0 |
| `TREE_LCA` — Lowest Common Ancestor | `trees-and-bsts` | 0 | 0 |
| `BST_OPS` — Binary Search Tree Operations | `trees-and-bsts` | 1 | 1 |
| `BST_BALANCED` — Balanced Trees Overview | `trees-and-bsts` | 0 | 0 |
| `HEAP` — Heaps | `heaps-and-priority-queues` | 4 | 4 |
| `HEAP_SORT` — Heap Construction & Heap Sort | `heaps-and-priority-queues` | 0 | 0 |
| `HEAP_TOPK` — Top-K & Streaming Selection | `heaps-and-priority-queues` | 0 | 0 |
| `GRAPH` — Graphs / BFS and DFS | `graphs` | 3 | 4 |
| `DIJK` — Dijkstra's Algorithm | `graphs` | 0 | 0 |
| `GRAPH_TOPO` — Topological Sort & DAG Scheduling | `graphs` | 0 | 0 |
| `GRAPH_DSU` — Disjoint Set Union (Union-Find) | `graphs` | 1 | 1 |
| `GRAPH_MST` — Minimum Spanning Trees (Kruskal & Prim) | `graphs` | 0 | 0 |
| `GREEDY_BASIC` — Greedy Choice Property & Exchange Arguments | `greedy` | 3 | 3 |
| `GREEDY_SCHEDULE` — Interval Scheduling & Activity Selection | `greedy` | 0 | 0 |
| `GREEDY_COINS` — Greedy Coin Change & Counterexamples | `greedy` | 0 | 0 |
| `GREEDY_REACH` — Jump Game & Reachability Greedy | `greedy` | 0 | 0 |
| `BACKTRACK_BASIC` — Backtracking Decision Trees | `backtracking` | 3 | 3 |
| `BACKTRACK_PRUNE` — Constraint Propagation & Pruning | `backtracking` | 0 | 0 |
| `BACKTRACK_SUBSETS` — Subsets, Permutations & Combinations | `backtracking` | 0 | 0 |
| `BACKTRACK_GRID` — Grid Search & Word Paths | `backtracking` | 0 | 0 |
| `MEMO` — Memoization | `dynamic-programming` | 2 | 2 |
| `DP_1D` — 1D Dynamic Programming | `dynamic-programming` | 2 | 3 |
| `DP` — Dynamic Programming (coin change target) | `dynamic-programming` | 0 | 0 |
| `DP_2D` — 2D DP: Grids & Paths | `dynamic-programming` | 2 | 2 |
| `DP_SEQUENCE` — Sequence DP: LCS & LIS | `dynamic-programming` | 0 | 0 |
| `DP_KNAPSACK` — 0/1 & Unbounded Knapsack | `dynamic-programming` | 0 | 0 |
| `ADV_BITS` — Bitwise Operations & Tricks | `advanced-problem-solving-patterns` | 0 | 0 |
| `ADV_INTERVALS` — Interval Merging & Sweeping | `advanced-problem-solving-patterns` | 0 | 0 |
| `ADV_DIFF` — Difference Arrays & Range Updates | `advanced-problem-solving-patterns` | 0 | 0 |
| `ADV_DIVCONQ` — Divide-and-Conquer Decomposition | `advanced-problem-solving-patterns` | 0 | 0 |
| `ADV_TRADEOFF` — Data Structure & Complexity Trade-offs | `advanced-problem-solving-patterns` | 0 | 0 |

The four root KCs (`BIGO`, `REC`, `FOUND_MEMORY`, `ARR`) start eligible for a fresh learner in both scopes. With no assessment evidence, `ARR` is recommended next because it has the most in-scope hard dependents (19 in Fundamentals, 20 in Interview Ready).

## 4. Prerequisite summary by knowledge component

| KC | Hard prerequisites | Soft prerequisites |
|---|---|---|
| `BIGO` — Big-O / Time Complexity | — | — |
| `COMP_AMORTIZED` — Amortized Analysis | `BIGO` | — |
| `REC` — Recursion | — | — |
| `FOUND_MEMORY` — Memory Layout & References | — | — |
| `ARR` — Arrays | — | — |
| `ARR_TWOPTR` — Two Pointers | `ARR` | — |
| `ARR_PREFIX` — Prefix Sums | `ARR` | — |
| `ARR_SLIDING` — Sliding Window | `ARR` | `ARR_TWOPTR` |
| `ARR_2D` — 2D Arrays & Matrices | `ARR` | — |
| `STR_BASIC` — Strings & Character Arrays | `ARR` | — |
| `STR_ANAGRAM` — Anagram & Palindrome Checks | `STR_BASIC` | `ARR_TWOPTR` |
| `SEARCH_BINARY` — Binary Search | `ARR` | `BIGO` |
| `SEARCH_BOUNDS` — Binary Search on Boundaries & Answer | `SEARCH_BINARY` | — |
| `SORT_ELEMENTARY` — Bubble, Selection & Insertion Sort | `ARR` | `BIGO` |
| `SORT_MERGE` — Merge Sort | `ARR`, `REC` | `BIGO` |
| `SORT_QUICK` — Quick Sort & Partitioning | `ARR`, `REC` | `SORT_ELEMENTARY` |
| `SORT_CUSTOM` — Comparator Sorting & Stability | `ARR` | `SORT_ELEMENTARY` |
| `HASH_COLLISION` — Hash Functions & Collision Resolution | `ARR` | — |
| `HASH_MAP` — Hash Maps & Sets | `ARR`, `HASH_COLLISION` | — |
| `HASH_FREQ` — Frequency Maps & Counting | `HASH_MAP` | — |
| `HASH_GROUP` — Grouping & Deduplication | `HASH_MAP` | — |
| `LL_BASIC` — Singly Linked Lists | `FOUND_MEMORY` | — |
| `LL_REVERSE` — Linked List Reversal | `LL_BASIC` | — |
| `LL_POINTERS` — Fast & Slow Pointers | `LL_BASIC` | — |
| `LL_CYCLE` — Cycle Detection | `LL_POINTERS` | `HASH_MAP` |
| `STKQ` — Stack and Queue | `ARR` | — |
| `STACK_EXPR` — Parentheses & Expression Evaluation | `STKQ` | `STR_BASIC` |
| `STACK_MONOTONIC` — Monotonic Stack | `ARR`, `STKQ` | — |
| `QUEUE_WINDOW` — Monotonic Queue & Sliding Window Maximum | `ARR_SLIDING`, `STKQ` | — |
| `TREE` — Trees | `REC` | — |
| `TREE_DEPTH` — Tree Depth, Height & Diameter | `TREE` | — |
| `TREE_LCA` — Lowest Common Ancestor | `TREE` | — |
| `BST_OPS` — Binary Search Tree Operations | `SEARCH_BINARY`, `TREE` | — |
| `BST_BALANCED` — Balanced Trees Overview | `BST_OPS` | — |
| `HEAP` — Heaps | `ARR` | `TREE` |
| `HEAP_SORT` — Heap Construction & Heap Sort | `HEAP` | `SORT_ELEMENTARY` |
| `HEAP_TOPK` — Top-K & Streaming Selection | `HEAP` | `SORT_CUSTOM` |
| `GRAPH` — Graphs / BFS and DFS | `STKQ` | `HASH_MAP` |
| `DIJK` — Dijkstra's Algorithm | `GRAPH`, `HEAP` | — |
| `GRAPH_TOPO` — Topological Sort & DAG Scheduling | `GRAPH` | `STKQ` |
| `GRAPH_DSU` — Disjoint Set Union (Union-Find) | `ARR` | `TREE` |
| `GRAPH_MST` — Minimum Spanning Trees (Kruskal & Prim) | `GRAPH`, `GRAPH_DSU`, `HEAP` | — |
| `GREEDY_BASIC` — Greedy Choice Property & Exchange Arguments | `SORT_CUSTOM` | `BIGO` |
| `GREEDY_SCHEDULE` — Interval Scheduling & Activity Selection | `GREEDY_BASIC`, `SORT_CUSTOM` | — |
| `GREEDY_COINS` — Greedy Coin Change & Counterexamples | `GREEDY_BASIC` | — |
| `GREEDY_REACH` — Jump Game & Reachability Greedy | `ARR`, `GREEDY_BASIC` | — |
| `BACKTRACK_BASIC` — Backtracking Decision Trees | `REC`, `TREE` | — |
| `BACKTRACK_PRUNE` — Constraint Propagation & Pruning | `BACKTRACK_BASIC` | — |
| `BACKTRACK_SUBSETS` — Subsets, Permutations & Combinations | `BACKTRACK_BASIC`, `REC` | — |
| `BACKTRACK_GRID` — Grid Search & Word Paths | `BACKTRACK_BASIC` | `GRAPH` |
| `MEMO` — Memoization | `REC` | `HASH_MAP` |
| `DP_1D` — 1D Dynamic Programming | `ARR`, `MEMO` | — |
| `DP` — Dynamic Programming (coin change target) | `ARR`, `MEMO` | `DP_1D` |
| `DP_2D` — 2D DP: Grids & Paths | `ARR_2D`, `DP_1D` | — |
| `DP_SEQUENCE` — Sequence DP: LCS & LIS | `DP_2D` | `STR_BASIC` |
| `DP_KNAPSACK` — 0/1 & Unbounded Knapsack | `DP_1D`, `DP_2D` | — |
| `ADV_BITS` — Bitwise Operations & Tricks | `FOUND_MEMORY` | — |
| `ADV_INTERVALS` — Interval Merging & Sweeping | `ARR`, `SORT_CUSTOM` | — |
| `ADV_DIFF` — Difference Arrays & Range Updates | `ARR_PREFIX` | — |
| `ADV_DIVCONQ` — Divide-and-Conquer Decomposition | `REC`, `SORT_MERGE` | `BIGO` |
| `ADV_TRADEOFF` — Data Structure & Complexity Trade-offs | `BIGO`, `HASH_MAP` | `SORT_CUSTOM` |

## 5. Full edge list

| # | From | To | Type | Legacy edge | Rationale |
|---:|---|---|---|---|---|
| 1 | `REC` | `TREE` | hard | Yes | Standard tree traversals and structural queries rely on recursive subtree decomposition. |
| 2 | `REC` | `MEMO` | hard | Yes | Top-down memoization wraps an existing recursive formulation with a subproblem cache. |
| 3 | `MEMO` | `DP` | hard | Yes | Memoizing overlapping subproblems bridges recursive search and DP state transitions. |
| 4 | `ARR` | `DP` | hard | Yes | DP tables index and update subproblem values stored in 1D or 2D arrays. |
| 5 | `ARR` | `HEAP` | hard | Yes | Binary heaps store parent-child relationships using array index arithmetic. |
| 6 | `STKQ` | `GRAPH` | hard | Yes | BFS uses a queue frontier and iterative DFS uses an explicit stack. |
| 7 | `GRAPH` | `DIJK` | hard | Yes | Dijkstra's algorithm extends graph traversal over adjacency lists with edge relaxation. |
| 8 | `HEAP` | `DIJK` | hard | Yes | Efficient Dijkstra implementations extract the minimum-distance frontier vertex using a min-heap. |
| 9 | `TREE` | `HEAP` | soft | Yes | Conceptual familiarity with complete binary trees supports reasoning about heap structure. |
| 10 | `BIGO` | `COMP_AMORTIZED` | hard | No | Amortised analysis averages asymptotic costs across sequences of operations. |
| 11 | `ARR` | `ARR_TWOPTR` | hard | No | Two pointers coordinate indices over an array. |
| 12 | `ARR` | `ARR_PREFIX` | hard | No | Prefix sums store cumulative values computed in array order. |
| 13 | `ARR` | `ARR_SLIDING` | hard | No | Sliding windows maintain a contiguous range of an array. |
| 14 | `ARR_TWOPTR` | `ARR_SLIDING` | soft | No | Two-pointer bounds movement generalises to window boundary updates. |
| 15 | `ARR` | `ARR_2D` | hard | No | Two-dimensional arrays extend one-dimensional row indexing. |
| 16 | `ARR` | `STR_BASIC` | hard | No | Strings are indexed and traversed as character arrays. |
| 17 | `STR_BASIC` | `STR_ANAGRAM` | hard | No | Anagram and palindrome checks operate on character sequences. |
| 18 | `ARR_TWOPTR` | `STR_ANAGRAM` | soft | No | Two-pointer symmetry checks support palindrome detection. |
| 19 | `ARR` | `SEARCH_BINARY` | hard | No | Binary search indexes into a sorted array range. |
| 20 | `BIGO` | `SEARCH_BINARY` | soft | No | Binary search is justified by asymptotic halving of the search space. |
| 21 | `SEARCH_BINARY` | `SEARCH_BOUNDS` | hard | No | Boundary and answer-space search adapt the binary-search invariant. |
| 22 | `ARR` | `SORT_ELEMENTARY` | hard | No | Elementary sorts reorder elements stored in an array. |
| 23 | `BIGO` | `SORT_ELEMENTARY` | soft | No | Sorting comparison motivates quadratic versus better complexity bounds. |
| 24 | `ARR` | `SORT_MERGE` | hard | No | Merge sort stores and merges ordered runs in arrays. |
| 25 | `REC` | `SORT_MERGE` | hard | No | Merge sort recursively splits and sorts subarrays. |
| 26 | `BIGO` | `SORT_MERGE` | soft | No | The O(n log n) divide-and-conquer recurrence is analysed asymptotically. |
| 27 | `ARR` | `SORT_QUICK` | hard | No | Quick sort partitions an array in place around a pivot. |
| 28 | `REC` | `SORT_QUICK` | hard | No | Quick sort recurses on partitions smaller than the original range. |
| 29 | `SORT_ELEMENTARY` | `SORT_QUICK` | soft | No | In-place partitioning builds on elementary swap-and-scan mechanics. |
| 30 | `ARR` | `SORT_CUSTOM` | hard | No | Comparator sorting orders records held in collections. |
| 31 | `SORT_ELEMENTARY` | `SORT_CUSTOM` | soft | No | Stability and comparison ideas are introduced with elementary sorts. |
| 32 | `ARR` | `HASH_COLLISION` | hard | No | Separate chaining and open addressing store bucket entries in arrays. |
| 33 | `ARR` | `HASH_MAP` | hard | No | Hash map implementations bucket keys into array-backed storage. |
| 34 | `HASH_COLLISION` | `HASH_MAP` | hard | No | Hash map behaviour depends on collision resolution and load factor. |
| 35 | `HASH_MAP` | `HASH_FREQ` | hard | No | Frequency counting stores per-key counts in a hash map. |
| 36 | `HASH_MAP` | `HASH_GROUP` | hard | No | Grouping records uses a hash map keyed by a canonical value. |
| 37 | `FOUND_MEMORY` | `LL_BASIC` | hard | No | Linked lists manipulate node references instead of contiguous storage. |
| 38 | `LL_BASIC` | `LL_REVERSE` | hard | No | Reversal rewires the next references of linked nodes. |
| 39 | `LL_BASIC` | `LL_POINTERS` | hard | No | Fast and slow pointers traverse linked-list nodes at different rates. |
| 40 | `LL_POINTERS` | `LL_CYCLE` | hard | No | Cycle detection relies on pointers moving at two speeds. |
| 41 | `HASH_MAP` | `LL_CYCLE` | soft | No | Visited-node sets are an alternative cycle-detection strategy. |
| 42 | `ARR` | `STKQ` | hard | No | Stacks and queues are commonly implemented over array storage. |
| 43 | `STKQ` | `STACK_EXPR` | hard | No | Delimiter matching and expression evaluation use a LIFO stack. |
| 44 | `STR_BASIC` | `STACK_EXPR` | soft | No | Expression parsing scans characters from an input string. |
| 45 | `STKQ` | `STACK_MONOTONIC` | hard | No | A monotonic stack is a stack with an ordered invariant. |
| 46 | `ARR` | `STACK_MONOTONIC` | hard | No | Monotonic stacks usually store array indices of candidate elements. |
| 47 | `STKQ` | `QUEUE_WINDOW` | hard | No | A monotonic queue is a double-ended queue used as a sliding window. |
| 48 | `ARR_SLIDING` | `QUEUE_WINDOW` | hard | No | Sliding-window maxima maintain the state of a moving window. |
| 49 | `TREE` | `TREE_DEPTH` | hard | No | Height, balance and diameter are computed from tree traversals. |
| 50 | `TREE` | `TREE_LCA` | hard | No | Lowest Common Ancestor reasons over paths in a rooted tree. |
| 51 | `TREE` | `BST_OPS` | hard | No | BST operations traverse and mutate a binary tree structure. |
| 52 | `SEARCH_BINARY` | `BST_OPS` | hard | No | BST search applies the same ordered halving principle as binary search. |
| 53 | `BST_OPS` | `BST_BALANCED` | hard | No | Balanced trees maintain the BST invariant while controlling height. |
| 54 | `HEAP` | `HEAP_SORT` | hard | No | Heap sort builds a heap and repeatedly extracts its root. |
| 55 | `SORT_ELEMENTARY` | `HEAP_SORT` | soft | No | Heap sort is compared with selection sort as an in-place selection method. |
| 56 | `HEAP` | `HEAP_TOPK` | hard | No | Top-K selection maintains a bounded heap of candidates. |
| 57 | `SORT_CUSTOM` | `HEAP_TOPK` | soft | No | Custom ordering determines which elements a top-K heap keeps. |
| 58 | `HASH_MAP` | `GRAPH` | soft | No | Adjacency sets and visited maps are commonly keyed in hash tables. |
| 59 | `GRAPH` | `GRAPH_TOPO` | hard | No | Topological ordering traverses a directed graph while respecting edges. |
| 60 | `STKQ` | `GRAPH_TOPO` | soft | No | Kahn's algorithm uses a queue to process zero-indegree vertices. |
| 61 | `ARR` | `GRAPH_DSU` | hard | No | Union-Find stores parent and rank arrays. |
| 62 | `TREE` | `GRAPH_DSU` | soft | No | Disjoint-set forests represent components as rooted trees. |
| 63 | `GRAPH` | `GRAPH_MST` | hard | No | Minimum spanning trees are built over undirected weighted graphs. |
| 64 | `GRAPH_DSU` | `GRAPH_MST` | hard | No | Kruskal's algorithm uses Union-Find to avoid forming cycles. |
| 65 | `HEAP` | `GRAPH_MST` | hard | No | Prim's algorithm selects the next minimum-weight edge with a priority queue. |
| 66 | `SORT_CUSTOM` | `GREEDY_BASIC` | hard | No | Greedy selection commonly sorts candidates by a locally optimal key. |
| 67 | `BIGO` | `GREEDY_BASIC` | soft | No | Greedy algorithms are evaluated by the cost of sorting and selection together. |
| 68 | `GREEDY_BASIC` | `GREEDY_SCHEDULE` | hard | No | Interval scheduling is an application of the greedy choice property. |
| 69 | `SORT_CUSTOM` | `GREEDY_SCHEDULE` | hard | No | Earliest-finish scheduling requires sorting intervals by end time. |
| 70 | `GREEDY_BASIC` | `GREEDY_COINS` | hard | No | Coin change tests when a greedy choice does or does not hold. |
| 71 | `GREEDY_BASIC` | `GREEDY_REACH` | hard | No | Jump game applies a greedy farthest-reach invariant. |
| 72 | `ARR` | `GREEDY_REACH` | hard | No | Jump game scans an array of reach lengths in one pass. |
| 73 | `REC` | `BACKTRACK_BASIC` | hard | No | Backtracking explores choices recursively with undo steps. |
| 74 | `TREE` | `BACKTRACK_BASIC` | hard | No | Backtracking search is interpreted as a decision tree of partial states. |
| 75 | `BACKTRACK_BASIC` | `BACKTRACK_PRUNE` | hard | No | Pruning removes branches from the backtracking decision tree. |
| 76 | `BACKTRACK_BASIC` | `BACKTRACK_SUBSETS` | hard | No | Combinatorial enumeration uses the choose/explore/unchoose template. |
| 77 | `REC` | `BACKTRACK_SUBSETS` | hard | No | Subsets and permutations are generated by recursive index decisions. |
| 78 | `BACKTRACK_BASIC` | `BACKTRACK_GRID` | hard | No | Grid path search backtracks over neighbouring cell choices. |
| 79 | `GRAPH` | `BACKTRACK_GRID` | soft | No | Grid traversal reuses visited tracking and neighbour exploration. |
| 80 | `HASH_MAP` | `MEMO` | soft | No | Memo caches commonly map state tuples to computed results. |
| 81 | `MEMO` | `DP_1D` | hard | No | Bottom-up 1D DP is derived from overlapping subproblems. |
| 82 | `ARR` | `DP_1D` | hard | No | 1D DP stores subproblem answers in an indexed array. |
| 83 | `DP_1D` | `DP` | soft | No | 1D DP formulation experience supports defining coin-change states. |
| 84 | `DP_1D` | `DP_2D` | hard | No | 2D DP extends row-and-column state transitions over a table. |
| 85 | `ARR_2D` | `DP_2D` | hard | No | Grid DP traverses a 2D array while filling a table. |
| 86 | `DP_2D` | `DP_SEQUENCE` | hard | No | Sequence DP compares prefixes in a two-dimensional table. |
| 87 | `STR_BASIC` | `DP_SEQUENCE` | soft | No | LCS operates on character sequences of two strings. |
| 88 | `DP_1D` | `DP_KNAPSACK` | hard | No | Knapsack reduces to capacity-indexed state transitions. |
| 89 | `DP_2D` | `DP_KNAPSACK` | hard | No | 0/1 knapsack is formulated as an item-by-capacity table. |
| 90 | `FOUND_MEMORY` | `ADV_BITS` | hard | No | Bitwise manipulation reasons about binary values stored in memory. |
| 91 | `SORT_CUSTOM` | `ADV_INTERVALS` | hard | No | Interval merging sorts intervals before sweeping their endpoints. |
| 92 | `ARR` | `ADV_INTERVALS` | hard | No | Intervals are represented as pairs in an array. |
| 93 | `ARR_PREFIX` | `ADV_DIFF` | hard | No | Difference arrays recover updated values by prefix-summing. |
| 94 | `REC` | `ADV_DIVCONQ` | hard | No | Divide-and-conquer recurses on smaller independent subproblems. |
| 95 | `SORT_MERGE` | `ADV_DIVCONQ` | hard | No | Merge sort is the canonical divide, conquer and combine pattern. |
| 96 | `BIGO` | `ADV_DIVCONQ` | soft | No | Divide-and-conquer recurrences are bounded with asymptotic analysis. |
| 97 | `BIGO` | `ADV_TRADEOFF` | hard | No | Trade-off decisions compare asymptotic time and space bounds. |
| 98 | `HASH_MAP` | `ADV_TRADEOFF` | hard | No | Hash maps offer expected O(1) lookup at the cost of memory and ordering. |
| 99 | `SORT_CUSTOM` | `ADV_TRADEOFF` | soft | No | Sorted structures trade preprocessing time for ordered queries. |

A machine-readable copy of the edges, including the `legacy_day1_day8_edge` flag, is in [`dsa_curriculum.json`](dsa_curriculum.json) under `prerequisites`.

