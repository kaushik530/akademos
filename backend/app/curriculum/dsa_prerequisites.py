"""Explicit prerequisite edges for the canonical Day 9 DSA curriculum.

Each edge is ``prerequisite -> dependent``. ``hard`` edges gate eligibility in
the adaptive engine; ``soft`` edges express useful supporting knowledge that
does not lock the dependent concept. The nine legacy Day 1-8 edges are
preserved verbatim (same endpoints, types and rationale) from
``backend/content/graph.json``.

Edges deliberately form a DAG of real educational dependencies with multiple
root KCs and multi-prerequisite KCs. There are no artificial next-concept
chains.
"""

from __future__ import annotations

from typing import Any


def _edge(
    prerequisite: str,
    dependent: str,
    edge_type: str,
    rationale: str,
) -> dict[str, Any]:
    return {
        "from_key": prerequisite,
        "to_key": dependent,
        "edge_type": edge_type,
        "rationale": rationale,
    }


LEGACY_PREREQUISITES: tuple[dict[str, Any], ...] = (
    _edge(
        "REC",
        "TREE",
        "hard",
        "Standard tree traversals and structural queries rely on recursive subtree decomposition.",
    ),
    _edge(
        "REC",
        "MEMO",
        "hard",
        "Top-down memoization wraps an existing recursive formulation with a subproblem cache.",
    ),
    _edge(
        "MEMO",
        "DP",
        "hard",
        "Memoizing overlapping subproblems bridges recursive search and DP state transitions.",
    ),
    _edge(
        "ARR",
        "DP",
        "hard",
        "DP tables index and update subproblem values stored in 1D or 2D arrays.",
    ),
    _edge(
        "ARR",
        "HEAP",
        "hard",
        "Binary heaps store parent-child relationships using array index arithmetic.",
    ),
    _edge(
        "STKQ",
        "GRAPH",
        "hard",
        "BFS uses a queue frontier and iterative DFS uses an explicit stack.",
    ),
    _edge(
        "GRAPH",
        "DIJK",
        "hard",
        "Dijkstra's algorithm extends graph traversal over adjacency lists with edge relaxation.",
    ),
    _edge(
        "HEAP",
        "DIJK",
        "hard",
        "Efficient Dijkstra implementations extract the minimum-distance frontier vertex using a min-heap.",
    ),
    _edge(
        "TREE",
        "HEAP",
        "soft",
        "Conceptual familiarity with complete binary trees supports reasoning about heap structure.",
    ),
)

NEW_PREREQUISITES: tuple[dict[str, Any], ...] = (
    # Module 1 - complexity, recursion, memory
    _edge("BIGO", "COMP_AMORTIZED", "hard", "Amortised analysis averages asymptotic costs across sequences of operations."),
    # Module 2 - arrays and strings
    _edge("ARR", "ARR_TWOPTR", "hard", "Two pointers coordinate indices over an array."),
    _edge("ARR", "ARR_PREFIX", "hard", "Prefix sums store cumulative values computed in array order."),
    _edge("ARR", "ARR_SLIDING", "hard", "Sliding windows maintain a contiguous range of an array."),
    _edge("ARR_TWOPTR", "ARR_SLIDING", "soft", "Two-pointer bounds movement generalises to window boundary updates."),
    _edge("ARR", "ARR_2D", "hard", "Two-dimensional arrays extend one-dimensional row indexing."),
    _edge("ARR", "STR_BASIC", "hard", "Strings are indexed and traversed as character arrays."),
    _edge("STR_BASIC", "STR_ANAGRAM", "hard", "Anagram and palindrome checks operate on character sequences."),
    _edge("ARR_TWOPTR", "STR_ANAGRAM", "soft", "Two-pointer symmetry checks support palindrome detection."),
    # Module 3 - searching and sorting
    _edge("ARR", "SEARCH_BINARY", "hard", "Binary search indexes into a sorted array range."),
    _edge("BIGO", "SEARCH_BINARY", "soft", "Binary search is justified by asymptotic halving of the search space."),
    _edge("SEARCH_BINARY", "SEARCH_BOUNDS", "hard", "Boundary and answer-space search adapt the binary-search invariant."),
    _edge("ARR", "SORT_ELEMENTARY", "hard", "Elementary sorts reorder elements stored in an array."),
    _edge("BIGO", "SORT_ELEMENTARY", "soft", "Sorting comparison motivates quadratic versus better complexity bounds."),
    _edge("ARR", "SORT_MERGE", "hard", "Merge sort stores and merges ordered runs in arrays."),
    _edge("REC", "SORT_MERGE", "hard", "Merge sort recursively splits and sorts subarrays."),
    _edge("BIGO", "SORT_MERGE", "soft", "The O(n log n) divide-and-conquer recurrence is analysed asymptotically."),
    _edge("ARR", "SORT_QUICK", "hard", "Quick sort partitions an array in place around a pivot."),
    _edge("REC", "SORT_QUICK", "hard", "Quick sort recurses on partitions smaller than the original range."),
    _edge("SORT_ELEMENTARY", "SORT_QUICK", "soft", "In-place partitioning builds on elementary swap-and-scan mechanics."),
    _edge("ARR", "SORT_CUSTOM", "hard", "Comparator sorting orders records held in collections."),
    _edge("SORT_ELEMENTARY", "SORT_CUSTOM", "soft", "Stability and comparison ideas are introduced with elementary sorts."),
    # Module 4 - hashing
    _edge("ARR", "HASH_COLLISION", "hard", "Separate chaining and open addressing store bucket entries in arrays."),
    _edge("ARR", "HASH_MAP", "hard", "Hash map implementations bucket keys into array-backed storage."),
    _edge("HASH_COLLISION", "HASH_MAP", "hard", "Hash map behaviour depends on collision resolution and load factor."),
    _edge("HASH_MAP", "HASH_FREQ", "hard", "Frequency counting stores per-key counts in a hash map."),
    _edge("HASH_MAP", "HASH_GROUP", "hard", "Grouping records uses a hash map keyed by a canonical value."),
    # Module 5 - linked lists
    _edge("FOUND_MEMORY", "LL_BASIC", "hard", "Linked lists manipulate node references instead of contiguous storage."),
    _edge("LL_BASIC", "LL_REVERSE", "hard", "Reversal rewires the next references of linked nodes."),
    _edge("LL_BASIC", "LL_POINTERS", "hard", "Fast and slow pointers traverse linked-list nodes at different rates."),
    _edge("LL_POINTERS", "LL_CYCLE", "hard", "Cycle detection relies on pointers moving at two speeds."),
    _edge("HASH_MAP", "LL_CYCLE", "soft", "Visited-node sets are an alternative cycle-detection strategy."),
    # Module 6 - stacks and queues
    _edge("ARR", "STKQ", "hard", "Stacks and queues are commonly implemented over array storage."),
    _edge("STKQ", "STACK_EXPR", "hard", "Delimiter matching and expression evaluation use a LIFO stack."),
    _edge("STR_BASIC", "STACK_EXPR", "soft", "Expression parsing scans characters from an input string."),
    _edge("STKQ", "STACK_MONOTONIC", "hard", "A monotonic stack is a stack with an ordered invariant."),
    _edge("ARR", "STACK_MONOTONIC", "hard", "Monotonic stacks usually store array indices of candidate elements."),
    _edge("STKQ", "QUEUE_WINDOW", "hard", "A monotonic queue is a double-ended queue used as a sliding window."),
    _edge("ARR_SLIDING", "QUEUE_WINDOW", "hard", "Sliding-window maxima maintain the state of a moving window."),
    # Module 7 - trees and BSTs
    _edge("TREE", "TREE_DEPTH", "hard", "Height, balance and diameter are computed from tree traversals."),
    _edge("TREE", "TREE_LCA", "hard", "Lowest Common Ancestor reasons over paths in a rooted tree."),
    _edge("TREE", "BST_OPS", "hard", "BST operations traverse and mutate a binary tree structure."),
    _edge("SEARCH_BINARY", "BST_OPS", "hard", "BST search applies the same ordered halving principle as binary search."),
    _edge("BST_OPS", "BST_BALANCED", "hard", "Balanced trees maintain the BST invariant while controlling height."),
    # Module 8 - heaps
    _edge("HEAP", "HEAP_SORT", "hard", "Heap sort builds a heap and repeatedly extracts its root."),
    _edge("SORT_ELEMENTARY", "HEAP_SORT", "soft", "Heap sort is compared with selection sort as an in-place selection method."),
    _edge("HEAP", "HEAP_TOPK", "hard", "Top-K selection maintains a bounded heap of candidates."),
    _edge("SORT_CUSTOM", "HEAP_TOPK", "soft", "Custom ordering determines which elements a top-K heap keeps."),
    # Module 9 - graphs
    _edge("HASH_MAP", "GRAPH", "soft", "Adjacency sets and visited maps are commonly keyed in hash tables."),
    _edge("GRAPH", "GRAPH_TOPO", "hard", "Topological ordering traverses a directed graph while respecting edges."),
    _edge("STKQ", "GRAPH_TOPO", "soft", "Kahn's algorithm uses a queue to process zero-indegree vertices."),
    _edge("ARR", "GRAPH_DSU", "hard", "Union-Find stores parent and rank arrays."),
    _edge("TREE", "GRAPH_DSU", "soft", "Disjoint-set forests represent components as rooted trees."),
    _edge("GRAPH", "GRAPH_MST", "hard", "Minimum spanning trees are built over undirected weighted graphs."),
    _edge("GRAPH_DSU", "GRAPH_MST", "hard", "Kruskal's algorithm uses Union-Find to avoid forming cycles."),
    _edge("HEAP", "GRAPH_MST", "hard", "Prim's algorithm selects the next minimum-weight edge with a priority queue."),
    # Module 10 - greedy
    _edge("SORT_CUSTOM", "GREEDY_BASIC", "hard", "Greedy selection commonly sorts candidates by a locally optimal key."),
    _edge("BIGO", "GREEDY_BASIC", "soft", "Greedy algorithms are evaluated by the cost of sorting and selection together."),
    _edge("GREEDY_BASIC", "GREEDY_SCHEDULE", "hard", "Interval scheduling is an application of the greedy choice property."),
    _edge("SORT_CUSTOM", "GREEDY_SCHEDULE", "hard", "Earliest-finish scheduling requires sorting intervals by end time."),
    _edge("GREEDY_BASIC", "GREEDY_COINS", "hard", "Coin change tests when a greedy choice does or does not hold."),
    _edge("GREEDY_BASIC", "GREEDY_REACH", "hard", "Jump game applies a greedy farthest-reach invariant."),
    _edge("ARR", "GREEDY_REACH", "hard", "Jump game scans an array of reach lengths in one pass."),
    # Module 11 - backtracking
    _edge("REC", "BACKTRACK_BASIC", "hard", "Backtracking explores choices recursively with undo steps."),
    _edge("TREE", "BACKTRACK_BASIC", "hard", "Backtracking search is interpreted as a decision tree of partial states."),
    _edge("BACKTRACK_BASIC", "BACKTRACK_PRUNE", "hard", "Pruning removes branches from the backtracking decision tree."),
    _edge("BACKTRACK_BASIC", "BACKTRACK_SUBSETS", "hard", "Combinatorial enumeration uses the choose/explore/unchoose template."),
    _edge("REC", "BACKTRACK_SUBSETS", "hard", "Subsets and permutations are generated by recursive index decisions."),
    _edge("BACKTRACK_BASIC", "BACKTRACK_GRID", "hard", "Grid path search backtracks over neighbouring cell choices."),
    _edge("GRAPH", "BACKTRACK_GRID", "soft", "Grid traversal reuses visited tracking and neighbour exploration."),
    # Module 12 - dynamic programming
    _edge("HASH_MAP", "MEMO", "soft", "Memo caches commonly map state tuples to computed results."),
    _edge("MEMO", "DP_1D", "hard", "Bottom-up 1D DP is derived from overlapping subproblems."),
    _edge("ARR", "DP_1D", "hard", "1D DP stores subproblem answers in an indexed array."),
    _edge("DP_1D", "DP", "soft", "1D DP formulation experience supports defining coin-change states."),
    _edge("DP_1D", "DP_2D", "hard", "2D DP extends row-and-column state transitions over a table."),
    _edge("ARR_2D", "DP_2D", "hard", "Grid DP traverses a 2D array while filling a table."),
    _edge("DP_2D", "DP_SEQUENCE", "hard", "Sequence DP compares prefixes in a two-dimensional table."),
    _edge("STR_BASIC", "DP_SEQUENCE", "soft", "LCS operates on character sequences of two strings."),
    _edge("DP_1D", "DP_KNAPSACK", "hard", "Knapsack reduces to capacity-indexed state transitions."),
    _edge("DP_2D", "DP_KNAPSACK", "hard", "0/1 knapsack is formulated as an item-by-capacity table."),
    # Module 13 - advanced problem-solving patterns
    _edge("FOUND_MEMORY", "ADV_BITS", "hard", "Bitwise manipulation reasons about binary values stored in memory."),
    _edge("SORT_CUSTOM", "ADV_INTERVALS", "hard", "Interval merging sorts intervals before sweeping their endpoints."),
    _edge("ARR", "ADV_INTERVALS", "hard", "Intervals are represented as pairs in an array."),
    _edge("ARR_PREFIX", "ADV_DIFF", "hard", "Difference arrays recover updated values by prefix-summing."),
    _edge("REC", "ADV_DIVCONQ", "hard", "Divide-and-conquer recurses on smaller independent subproblems."),
    _edge("SORT_MERGE", "ADV_DIVCONQ", "hard", "Merge sort is the canonical divide, conquer and combine pattern."),
    _edge("BIGO", "ADV_DIVCONQ", "soft", "Divide-and-conquer recurrences are bounded with asymptotic analysis."),
    _edge("BIGO", "ADV_TRADEOFF", "hard", "Trade-off decisions compare asymptotic time and space bounds."),
    _edge("HASH_MAP", "ADV_TRADEOFF", "hard", "Hash maps offer expected O(1) lookup at the cost of memory and ordering."),
    _edge("SORT_CUSTOM", "ADV_TRADEOFF", "soft", "Sorted structures trade preprocessing time for ordered queries."),
)

DSA_PREREQUISITES: tuple[dict[str, Any], ...] = (
    LEGACY_PREREQUISITES + NEW_PREREQUISITES
)
