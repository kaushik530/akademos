"""Canonical machine-readable Akademos DSA curriculum (Day 9).

This module is the single source of truth for the curriculum hierarchy:

    module -> topic -> subtopic -> knowledge component (KC)

The legacy Day 1-8 ``backend/content/graph.json`` remains untouched for the
existing 10-KC assessment and diagnosis flows (and their regression tests).
Every one of those 10 KCs is present here with the same stable key, name and
legacy objective; ``EXISTING_KC_MAPPING`` records how each was migrated.

Proficiency depths are instructional targets on the five-level framework
(L1 Recognise .. L5 Optimise). They are deliberately separate from the BKT
mastery probability computed from learner answers.
"""

from __future__ import annotations

from typing import Any

CURRICULUM_KEY = "dsa"
CURRICULUM_VERSION = "day9-v1"
CURRICULUM_TITLE = "Akademos DSA Curriculum"
CURRICULUM_DESCRIPTION = (
    "A 13-module Data Structures and Algorithms curriculum shared by the "
    "Fundamentals and Interview Ready scopes, organised into modules, topics, "
    "subtopics and knowledge components with explicit prerequisite edges."
)

SCOPES: tuple[str, ...] = ("fundamentals", "interview_ready")

SCOPE_METADATA: dict[str, dict[str, str]] = {
    "fundamentals": {
        "key": "fundamentals",
        "name": "Fundamentals",
        "audience": "beginner-intermediate",
        "description": (
            "All 13 modules at a beginner-to-intermediate depth, covering core "
            "definitions, tracing and implementation of foundational patterns."
        ),
    },
    "interview_ready": {
        "key": "interview_ready",
        "name": "Interview Ready",
        "audience": "intermediate-advanced",
        "description": (
            "Everything in Fundamentals plus deeper optimisation and application "
            "targets and selected interview extensions (for example Dijkstra, "
            "minimum spanning trees and Lowest Common Ancestor)."
        ),
    },
}

PROFICIENCY_LEVELS: tuple[dict[str, Any], ...] = (
    {
        "level": 1,
        "key": "recognise",
        "name": "Recognise",
        "description": "Identify the concept, terminology and when it applies.",
    },
    {
        "level": 2,
        "key": "understand",
        "name": "Understand",
        "description": "Explain how it works, its invariants and its trade-offs.",
    },
    {
        "level": 3,
        "key": "implement",
        "name": "Implement",
        "description": "Implement the standard algorithm or data structure correctly.",
    },
    {
        "level": 4,
        "key": "apply",
        "name": "Apply",
        "description": "Choose and adapt it to solve unfamiliar problems.",
    },
    {
        "level": 5,
        "key": "optimise",
        "name": "Optimise",
        "description": "Prove or improve complexity and combine it with other patterns.",
    },
)

PROFICIENCY_BY_LEVEL: dict[int, dict[str, Any]] = {
    item["level"]: item for item in PROFICIENCY_LEVELS
}

# Existing Day 1-8 KCs (preserved keys, names, legacy objectives). REUSE means
# the KC is placed into the hierarchy with its existing identity and scope.
# EXPAND means the KC keeps its identity while its objectives/prerequisite
# context are broadened. New KCs are ADD.
EXISTING_KC_MAPPING: dict[str, dict[str, str]] = {
    "ARR": {
        "action": "REUSE",
        "legacy_name": "Arrays",
        "placement": "arrays-and-strings / array-fundamentals / indexing-and-traversal",
        "notes": "Same key, name, difficulty, minutes and legacy objective; array patterns added as sibling KCs.",
    },
    "BIGO": {
        "action": "REUSE",
        "legacy_name": "Big-O / Time Complexity",
        "placement": "programming-dsa-foundations / complexity-analysis / asymptotic-notation",
        "notes": "Same key, name and objective; remains a root KC and now supports multiple dependents.",
    },
    "REC": {
        "action": "EXPAND",
        "legacy_name": "Recursion",
        "placement": "programming-dsa-foundations / complexity-analysis / recursive-analysis",
        "notes": "Legacy objective preserved; scope broadened to recursive decomposition for sorting, backtracking and divide-and-conquer.",
    },
    "STKQ": {
        "action": "REUSE",
        "legacy_name": "Stack and Queue",
        "placement": "stacks-and-queues / stack-and-queue-fundamentals / lifo-and-fifo-operations",
        "notes": "Same key, name and objective; stack/queue patterns are separate KCs that depend on it.",
    },
    "TREE": {
        "action": "REUSE",
        "legacy_name": "Trees",
        "placement": "trees-and-bsts / binary-trees / tree-traversals",
        "notes": "Same key, name and objective; BST and tree-property KCs extend the module around it.",
    },
    "HEAP": {
        "action": "REUSE",
        "legacy_name": "Heaps",
        "placement": "heaps-and-priority-queues / heap-fundamentals / heap-structure-and-operations",
        "notes": "Same key, name and objective; legacy hard ARR and soft TREE prerequisites preserved.",
    },
    "GRAPH": {
        "action": "REUSE",
        "legacy_name": "Graphs / BFS and DFS",
        "placement": "graphs / graph-representation-and-traversal / representation-and-traversal",
        "notes": "Same key, name and objective; legacy STKQ hard prerequisite preserved and soft hashing support added.",
    },
    "MEMO": {
        "action": "EXPAND",
        "legacy_name": "Memoization",
        "placement": "dynamic-programming / dp-foundations / overlapping-subproblems",
        "notes": "Legacy objective preserved; scope broadened as the bridge from recursion to both top-down and bottom-up DP.",
    },
    "DP": {
        "action": "REUSE",
        "legacy_name": "Dynamic Programming (coin change target)",
        "placement": "dynamic-programming / dp-foundations / dp-formulation",
        "notes": "Same key, name, objective and legacy hard MEMO/ARR prerequisites; an Interview Ready extension KC.",
    },
    "DIJK": {
        "action": "REUSE",
        "legacy_name": "Dijkstra's Algorithm",
        "placement": "graphs / weighted-shortest-paths / dijkstra",
        "notes": "Same key, name, objective and legacy GRAPH/HEAP hard prerequisites; an Interview Ready extension KC.",
    },
}


def _kc(
    key: str,
    name: str,
    description: str,
    objectives: tuple[str, ...],
    *,
    difficulty: int,
    minutes: int,
    fundamentals_depth: int | None,
    interview_ready_depth: int | None,
) -> dict[str, Any]:
    """Construct one canonical KC record (internal helper)."""
    return {
        "key": key,
        "name": name,
        "description": description,
        "objectives": list(objectives),
        "domain": "dsa",
        "difficulty": difficulty,
        "estimated_minutes": minutes,
        "fundamentals_depth": fundamentals_depth,
        "interview_ready_depth": interview_ready_depth,
    }


MODULES: tuple[dict[str, Any], ...] = (
    {
        "key": "programming-dsa-foundations",
        "name": "Programming / DSA Foundations",
        "description": (
            "Complexity analysis, recursion and memory models that underpin every "
            "later data structure and algorithm."
        ),
        "topics": (
            {
                "key": "complexity-analysis",
                "name": "Complexity Analysis",
                "description": "Reason about running time, space and recursive cost.",
                "subtopics": (
                    {
                        "key": "asymptotic-notation",
                        "name": "Asymptotic Notation",
                        "description": "Describe growth rates and amortised cost.",
                        "concepts": (
                            _kc(
                                "BIGO",
                                "Big-O / Time Complexity",
                                "Express how running time and memory grow with input size.",
                                (
                                    "Determine asymptotic time and space complexity from loops, recurrence size, and state counts.",
                                    "Compare candidate solutions by their asymptotic growth before implementation.",
                                ),
                                difficulty=1,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                            _kc(
                                "COMP_AMORTIZED",
                                "Amortized Analysis",
                                "Average the cost of a sequence of operations when occasional operations are expensive.",
                                (
                                    "Explain why dynamic-array append and resizing are amortised O(1).",
                                    "Use aggregate or potential reasoning to bound worst-case sequences of operations.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "recursive-analysis",
                        "name": "Recursive Analysis",
                        "description": "Formulate and trace recursive solutions.",
                        "concepts": (
                            _kc(
                                "REC",
                                "Recursion",
                                "Break problems into smaller instances solved by the same function.",
                                (
                                    "Formulate base cases, recursive transitions, and call-stack execution traces without infinite recursion.",
                                    "Decompose sorting, tree, backtracking and divide-and-conquer algorithms into recursive subproblems.",
                                ),
                                difficulty=2,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "memory-and-representation",
                "name": "Memory & Data Representation",
                "description": "Understand how values, references and bits are stored.",
                "subtopics": (
                    {
                        "key": "memory-model",
                        "name": "Memory Model",
                        "description": "Relate contiguous storage, references and allocation.",
                        "concepts": (
                            _kc(
                                "FOUND_MEMORY",
                                "Memory Layout & References",
                                "Distinguish contiguous storage from pointer-linked structures.",
                                (
                                    "Explain stack, heap and reference semantics for arrays and linked nodes.",
                                    "Predict when copying or aliasing occurs during data-structure operations.",
                                ),
                                difficulty=1,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=3,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "arrays-and-strings",
        "name": "Arrays & Strings",
        "description": (
            "Contiguous sequence fundamentals plus the two-pointer, prefix-sum, "
            "sliding-window, matrix and string patterns built on them."
        ),
        "topics": (
            {
                "key": "array-fundamentals",
                "name": "Array Fundamentals",
                "description": "Traverse, update and reorganise contiguous sequences.",
                "subtopics": (
                    {
                        "key": "indexing-and-traversal",
                        "name": "Indexing & Traversal",
                        "description": "Use indices and bounds safely.",
                        "concepts": (
                            _kc(
                                "ARR",
                                "Arrays",
                                "Store and manipulate contiguous sequences with constant-time indexing.",
                                (
                                    "Index contiguous sequences safely, compute bounds, and iterate over fixed-size tables.",
                                    "Choose arrays when random access or cache-friendly traversal matters.",
                                ),
                                difficulty=1,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "in-place-techniques",
                        "name": "In-Place Techniques",
                        "description": "Coordinate indices and precomputed sums without extra passes.",
                        "concepts": (
                            _kc(
                                "ARR_TWOPTR",
                                "Two Pointers",
                                "Use two coordinated indices to scan, partition or pair elements in one pass.",
                                (
                                    "Apply converging and same-direction two-pointer scans to sorted arrays and strings.",
                                    "Recognise when two pointers reduce an O(n^2) pair search to O(n).",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                            _kc(
                                "ARR_PREFIX",
                                "Prefix Sums",
                                "Precompute cumulative sums so range sums become constant-time lookups.",
                                (
                                    "Build prefix sums and answer range-sum queries in O(1).",
                                    "Choose prefix sums when a problem asks for repeated subarray aggregate queries.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "window-techniques",
                        "name": "Window Techniques",
                        "description": "Maintain a moving contiguous window.",
                        "concepts": (
                            _kc(
                                "ARR_SLIDING",
                                "Sliding Window",
                                "Maintain a contiguous window whose bounds advance to reuse work.",
                                (
                                    "Distinguish fixed-size and variable-size sliding windows.",
                                    "Maintain window state incrementally instead of recomputing from scratch.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "two-dimensional-arrays",
                "name": "2D Arrays & Matrices",
                "description": "Represent and traverse grid-shaped data.",
                "subtopics": (
                    {
                        "key": "matrix-traversal",
                        "name": "Matrix Traversal",
                        "description": "Navigate rows, columns and diagonals.",
                        "concepts": (
                            _kc(
                                "ARR_2D",
                                "2D Arrays & Matrices",
                                "Model grids as row-and-column indexed structures and traverse them systematically.",
                                (
                                    "Traverse rows, columns and neighbours with correct boundary checks.",
                                    "Rotate, transpose or search a matrix using index arithmetic.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "string-fundamentals",
                "name": "String Fundamentals",
                "description": "Manipulate text as character sequences.",
                "subtopics": (
                    {
                        "key": "string-operations",
                        "name": "String Operations",
                        "description": "Index, build and compare strings efficiently.",
                        "concepts": (
                            _kc(
                                "STR_BASIC",
                                "Strings & Character Arrays",
                                "Understand immutable strings, character arrays and efficient construction.",
                                (
                                    "Convert between strings and mutable character arrays and reason about immutability costs.",
                                    "Implement common traversal, reversal and normalisation operations.",
                                ),
                                difficulty=1,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=3,
                            ),
                        ),
                    },
                    {
                        "key": "string-patterns",
                        "name": "String Patterns",
                        "description": "Recognise frequency and symmetry patterns in text.",
                        "concepts": (
                            _kc(
                                "STR_ANAGRAM",
                                "Anagram & Palindrome Checks",
                                "Compare strings by character inventory or mirrored symmetry.",
                                (
                                    "Decide whether two strings are anagrams using counting or sorting strategies.",
                                    "Check palindromes with two pointers and explain trade-offs against extra storage.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "searching-and-sorting",
        "name": "Searching & Sorting",
        "description": (
            "Binary search and its variants, elementary and divide-and-conquer "
            "sorts, and comparator-based sorting applications."
        ),
        "topics": (
            {
                "key": "searching",
                "name": "Searching",
                "description": "Locate values and boundaries in ordered or monotone spaces.",
                "subtopics": (
                    {
                        "key": "linear-and-binary-search",
                        "name": "Linear & Binary Search",
                        "description": "Halve the search space with invariant-preserving midpoints.",
                        "concepts": (
                            _kc(
                                "SEARCH_BINARY",
                                "Binary Search",
                                "Find a target in a sorted sequence by discarding half the remaining range each step.",
                                (
                                    "Implement binary search with correct midpoint and inclusive/exclusive bounds.",
                                    "State the loop invariant and O(log n) complexity of binary search.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "binary-search-variants",
                        "name": "Binary Search Variants",
                        "description": "Search boundaries and monotone predicate spaces.",
                        "concepts": (
                            _kc(
                                "SEARCH_BOUNDS",
                                "Binary Search on Boundaries & Answer",
                                "Adapt binary search to first/last occurrences and monotone feasibility checks.",
                                (
                                    "Find lower and upper bounds without off-by-one errors.",
                                    "Binary search a numeric answer space when feasibility is monotone.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "sorting-algorithms",
                "name": "Sorting Algorithms",
                "description": "Compare sorting strategies by invariants and complexity.",
                "subtopics": (
                    {
                        "key": "elementary-sorts",
                        "name": "Elementary Sorts",
                        "description": "Quadratic sorting algorithms for small or nearly sorted inputs.",
                        "concepts": (
                            _kc(
                                "SORT_ELEMENTARY",
                                "Bubble, Selection & Insertion Sort",
                                "Trace and compare the elementary O(n^2) sorting algorithms.",
                                (
                                    "Trace each elementary sort on an example and state its best/worst time complexity.",
                                    "Explain stability and when insertion sort is a good choice.",
                                ),
                                difficulty=1,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=3,
                            ),
                        ),
                    },
                    {
                        "key": "divide-and-conquer-sorts",
                        "name": "Divide & Conquer Sorts",
                        "description": "Recursive sorts that split, solve and combine.",
                        "concepts": (
                            _kc(
                                "SORT_MERGE",
                                "Merge Sort",
                                "Sort by recursively sorting halves and merging two ordered runs.",
                                (
                                    "Implement merge sort and explain its O(n log n) time and O(n) auxiliary space.",
                                    "Explain why merge sort is stable and how the merge step works.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                            _kc(
                                "SORT_QUICK",
                                "Quick Sort & Partitioning",
                                "Sort in place by partitioning around a pivot and recursing.",
                                (
                                    "Implement Lomuto or Hoare partitioning and trace a partition step.",
                                    "Explain worst-case O(n^2) behaviour, pivot choice and expected O(n log n) time.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "sorting-applications",
                        "name": "Sorting Applications",
                        "description": "Sort custom records and exploit ordering.",
                        "concepts": (
                            _kc(
                                "SORT_CUSTOM",
                                "Comparator Sorting & Stability",
                                "Order records with custom comparators and reason about stable ties.",
                                (
                                    "Write a correct comparator for tuples or records and avoid invalid ordering relations.",
                                    "Choose sorting as a preprocessing step for greedy and interval problems.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "hashing",
        "name": "Hashing",
        "description": (
            "Hash functions, collision handling, maps/sets and the frequency, "
            "grouping and deduplication patterns built on hash tables."
        ),
        "topics": (
            {
                "key": "hash-tables",
                "name": "Hash Tables",
                "description": "Map keys to buckets with expected O(1) operations.",
                "subtopics": (
                    {
                        "key": "hash-functions-and-collisions",
                        "name": "Hash Functions & Collisions",
                        "description": "Distribute keys and resolve collisions.",
                        "concepts": (
                            _kc(
                                "HASH_COLLISION",
                                "Hash Functions & Collision Resolution",
                                "Explain how hash functions map keys to buckets and how collisions are handled.",
                                (
                                    "Describe chaining and open addressing as collision-resolution strategies.",
                                    "Explain load factor, resizing and expected versus worst-case complexity.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "maps-and-sets",
                        "name": "Maps & Sets",
                        "description": "Use key-value and membership abstractions.",
                        "concepts": (
                            _kc(
                                "HASH_MAP",
                                "Hash Maps & Sets",
                                "Use hash maps and sets for expected O(1) lookup, insertion and membership.",
                                (
                                    "Choose a hash map or set to replace linear scans for membership and counting.",
                                    "Explain key choice, equality semantics and when hashing is inappropriate.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "hashing-patterns",
                "name": "Hashing Patterns",
                "description": "Apply hash tables to counting and grouping.",
                "subtopics": (
                    {
                        "key": "frequency-counting",
                        "name": "Frequency Counting",
                        "description": "Count occurrences in one pass.",
                        "concepts": (
                            _kc(
                                "HASH_FREQ",
                                "Frequency Maps & Counting",
                                "Tally occurrences and compare inventories with a hash map.",
                                (
                                    "Count frequencies in one pass and use counts to answer order-insensitive questions.",
                                    "Recognise complementary lookups such as pair sums and anagram checks.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "grouping-and-deduplication",
                        "name": "Grouping & Deduplication",
                        "description": "Group equivalent keys and remove duplicates.",
                        "concepts": (
                            _kc(
                                "HASH_GROUP",
                                "Grouping & Deduplication",
                                "Group records by a derived key and deduplicate via sets or maps.",
                                (
                                    "Group records in O(n) using canonical keys such as sorted strings or tuples.",
                                    "Deduplicate and detect first-seen items while preserving deterministic order.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "linked-lists",
        "name": "Linked Lists",
        "description": (
            "Pointer-linked nodes, traversal, reversal, fast/slow pointer patterns "
            "and cycle detection."
        ),
        "topics": (
            {
                "key": "singly-linked-lists",
                "name": "Singly Linked Lists",
                "description": "Build and mutate node-based sequences.",
                "subtopics": (
                    {
                        "key": "nodes-and-traversal",
                        "name": "Nodes & Traversal",
                        "description": "Link nodes with references and walk the chain.",
                        "concepts": (
                            _kc(
                                "LL_BASIC",
                                "Singly Linked Lists",
                                "Represent sequences as linked nodes with next references.",
                                (
                                    "Traverse, insert and delete nodes while handling head and tail edge cases.",
                                    "Compare linked-list operations with array operations for time and memory.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "mutation-and-reversal",
                        "name": "Mutation & Reversal",
                        "description": "Rewire pointers safely.",
                        "concepts": (
                            _kc(
                                "LL_REVERSE",
                                "Linked List Reversal",
                                "Reverse a linked list iteratively or recursively by rewiring next pointers.",
                                (
                                    "Implement iterative reversal with prev/current/next pointers.",
                                    "Identify and preserve pointers needed before overwriting a link.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "pointer-techniques",
                        "name": "Pointer Techniques",
                        "description": "Move multiple references at different speeds.",
                        "concepts": (
                            _kc(
                                "LL_POINTERS",
                                "Fast & Slow Pointers",
                                "Use two references moving at different rates to find middles, offsets or cycles.",
                                (
                                    "Find the middle of a list and detect cycles with Floyd's algorithm.",
                                    "Explain why fast and slow pointers meet inside a cycle and how to find its start.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "list-algorithms",
                "name": "List Algorithms",
                "description": "Combine traversal with invariants and auxiliary structures.",
                "subtopics": (
                    {
                        "key": "cycle-detection",
                        "name": "Cycle Detection & Variants",
                        "description": "Handle cyclic lists and alternative structures.",
                        "concepts": (
                            _kc(
                                "LL_CYCLE",
                                "Cycle Detection",
                                "Detect and reason about cycles in linked structures.",
                                (
                                    "Detect a cycle in O(1) extra space and locate the cycle entry.",
                                    "Compare Floyd's algorithm with hash-set tracking for time and space trade-offs.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "stacks-and-queues",
        "name": "Stacks & Queues",
        "description": (
            "LIFO and FIFO fundamentals, expression evaluation, monotonic stacks "
            "and monotonic queues for sliding windows."
        ),
        "topics": (
            {
                "key": "stack-and-queue-fundamentals",
                "name": "Stack & Queue Fundamentals",
                "description": "Choose LIFO or FIFO buffering.",
                "subtopics": (
                    {
                        "key": "lifo-and-fifo-operations",
                        "name": "LIFO & FIFO Operations",
                        "description": "Trace push, pop, enqueue and dequeue operations.",
                        "concepts": (
                            _kc(
                                "STKQ",
                                "Stack and Queue",
                                "Use stacks for last-in-first-out and queues for first-in-first-out processing.",
                                (
                                    "Select LIFO or FIFO buffering and trace push/pop or enqueue/dequeue operations.",
                                    "Implement stack and queue operations with arrays or linked structures and state their complexity.",
                                ),
                                difficulty=1,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "stack-patterns",
                "name": "Stack Patterns",
                "description": "Use stacks to track structure and monotonic order.",
                "subtopics": (
                    {
                        "key": "expression-evaluation",
                        "name": "Expression & Parsing",
                        "description": "Match delimiters and evaluate structured expressions.",
                        "concepts": (
                            _kc(
                                "STACK_EXPR",
                                "Parentheses & Expression Evaluation",
                                "Use a stack to match delimiters and evaluate nested or postfix expressions.",
                                (
                                    "Validate balanced brackets with a stack and handle all delimiter types.",
                                    "Evaluate postfix or infix expressions using operand and operator stacks.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "monotonic-stack",
                        "name": "Monotonic Stack",
                        "description": "Maintain candidate indices in monotonic order.",
                        "concepts": (
                            _kc(
                                "STACK_MONOTONIC",
                                "Monotonic Stack",
                                "Maintain stack indices in monotonic value order to find next/previous greater or smaller elements.",
                                (
                                    "Use a monotonic stack to find next greater element and daily temperatures in O(n).",
                                    "Explain why each index is pushed and popped at most once.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "queue-patterns",
                "name": "Queue Patterns",
                "description": "Track window maxima with a monotonic deque.",
                "subtopics": (
                    {
                        "key": "sliding-window-queues",
                        "name": "Sliding Window Queues",
                        "description": "Expire old elements while preserving the best candidate.",
                        "concepts": (
                            _kc(
                                "QUEUE_WINDOW",
                                "Monotonic Queue & Sliding Window Maximum",
                                "Use a deque of candidate indices to maintain the maximum of each moving window.",
                                (
                                    "Compute sliding-window maxima in O(n) with a monotonic deque.",
                                    "Explain when front elements expire and why dominated elements are removed.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "trees-and-bsts",
        "name": "Trees & BSTs",
        "description": (
            "Binary tree traversals and properties, Lowest Common Ancestor as an "
            "Interview Ready extension, binary search tree operations and balanced "
            "tree trade-offs."
        ),
        "topics": (
            {
                "key": "binary-trees",
                "name": "Binary Trees",
                "description": "Traverse and reason about hierarchical node structures.",
                "subtopics": (
                    {
                        "key": "tree-traversals",
                        "name": "Tree Traversals",
                        "description": "Visit every node in a well-defined order.",
                        "concepts": (
                            _kc(
                                "TREE",
                                "Trees",
                                "Represent hierarchical data with nodes and child references.",
                                (
                                    "Traverse binary and general trees recursively and reason about height and subtree properties.",
                                    "Implement preorder, inorder, postorder and level-order traversals.",
                                ),
                                difficulty=2,
                                minutes=40,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "tree-properties",
                        "name": "Tree Properties",
                        "description": "Compute structural metrics from subtree results.",
                        "concepts": (
                            _kc(
                                "TREE_DEPTH",
                                "Tree Depth, Height & Diameter",
                                "Compute depth, height, balanced checks and diameter from recursive subtree summaries.",
                                (
                                    "Write recursive functions that return height or balance information bottom-up.",
                                    "Compute tree diameter in one traversal and explain the recurrence.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "ancestor-queries",
                        "name": "Ancestor Queries",
                        "description": "Locate shared ancestors in a tree.",
                        "concepts": (
                            _kc(
                                "TREE_LCA",
                                "Lowest Common Ancestor",
                                "Find the deepest node that is an ancestor of two given tree nodes.",
                                (
                                    "Implement Lowest Common Ancestor for a binary tree with recursion.",
                                    "Explain ancestor paths and how parent pointers or binary lifting support repeated queries.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=None,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "binary-search-trees",
                "name": "Binary Search Trees",
                "description": "Maintain ordered trees and understand balancing.",
                "subtopics": (
                    {
                        "key": "bst-operations",
                        "name": "BST Operations",
                        "description": "Search, insert and delete using ordering invariants.",
                        "concepts": (
                            _kc(
                                "BST_OPS",
                                "Binary Search Tree Operations",
                                "Maintain the BST ordering invariant across search, insertion and deletion.",
                                (
                                    "Search, insert and delete in a BST including the two-child deletion case.",
                                    "Explain how tree height determines operation complexity.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "balanced-trees",
                        "name": "Balanced Trees",
                        "description": "Keep tree height logarithmic.",
                        "concepts": (
                            _kc(
                                "BST_BALANCED",
                                "Balanced Trees Overview",
                                "Explain how rotations and balance invariants keep search trees shallow.",
                                (
                                    "Describe AVL and Red-Black tree balance invariants at a conceptual level.",
                                    "Explain why balanced trees guarantee O(log n) search, insert and delete.",
                                ),
                                difficulty=3,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=3,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "heaps-and-priority-queues",
        "name": "Heaps & Priority Queues",
        "description": (
            "Array-backed binary heaps, heap construction and sorting, and priority-"
            "queue applications such as top-K selection."
        ),
        "topics": (
            {
                "key": "heap-fundamentals",
                "name": "Heap Fundamentals",
                "description": "Maintain heap order in a complete binary tree stored in an array.",
                "subtopics": (
                    {
                        "key": "heap-structure-and-operations",
                        "name": "Heap Structure & Operations",
                        "description": "Bubble values up and down while preserving heap order.",
                        "concepts": (
                            _kc(
                                "HEAP",
                                "Heaps",
                                "Maintain heap-order invariants in an array-backed complete tree.",
                                (
                                    "Maintain heap-order invariants in an array-backed complete tree for extract-min and push operations.",
                                    "Use child/parent index arithmetic to sift up and sift down correctly.",
                                ),
                                difficulty=2,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "heap-construction-and-sorting",
                        "name": "Heap Construction & Sorting",
                        "description": "Build heaps in linear time and sort with them.",
                        "concepts": (
                            _kc(
                                "HEAP_SORT",
                                "Heap Construction & Heap Sort",
                                "Build a heap in O(n) and repeatedly extract the root to sort in place.",
                                (
                                    "Implement bottom-up heapify and explain its O(n) bound.",
                                    "Trace heap sort and state its time and auxiliary space complexity.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "priority-queue-applications",
                "name": "Priority Queue Applications",
                "description": "Use heaps to keep only the most relevant elements.",
                "subtopics": (
                    {
                        "key": "top-k-and-streaming",
                        "name": "Top-K & Streaming Selection",
                        "description": "Bound memory with a size-k heap.",
                        "concepts": (
                            _kc(
                                "HEAP_TOPK",
                                "Top-K & Streaming Selection",
                                "Maintain the k largest or smallest elements seen so far with a bounded heap.",
                                (
                                    "Choose a min-heap or max-heap of size k to compute top-K in O(n log k).",
                                    "Apply heap selection to streaming data without storing the full input.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "graphs",
        "name": "Graphs",
        "description": (
            "Graph representations and traversals, topological sorting, disjoint-set "
            "union, with Dijkstra's algorithm and minimum spanning trees as selected "
            "Interview Ready extensions."
        ),
        "topics": (
            {
                "key": "graph-representation-and-traversal",
                "name": "Graph Representation & Traversal",
                "description": "Represent relationships and explore reachable vertices.",
                "subtopics": (
                    {
                        "key": "representation-and-traversal",
                        "name": "Representation & Traversal",
                        "description": "Choose adjacency lists or matrices and traverse with visited tracking.",
                        "concepts": (
                            _kc(
                                "GRAPH",
                                "Graphs / BFS and DFS",
                                "Represent graphs and explore vertices and edges systematically.",
                                (
                                    "Represent graphs with adjacency lists and execute BFS/DFS traversals with visited tracking.",
                                    "Choose BFS or DFS for shortest unweighted paths, reachability and component questions.",
                                ),
                                difficulty=2,
                                minutes=45,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "weighted-shortest-paths",
                "name": "Weighted Shortest Paths",
                "description": "Relax edge weights to compute shortest paths.",
                "subtopics": (
                    {
                        "key": "dijkstra",
                        "name": "Dijkstra's Algorithm",
                        "description": "Greedy shortest paths with a priority queue.",
                        "concepts": (
                            _kc(
                                "DIJK",
                                "Dijkstra's Algorithm",
                                "Compute single-source shortest paths on non-negative weighted graphs.",
                                (
                                    "Compute single-source shortest paths on non-negative weighted graphs using priority-queue edge relaxation.",
                                    "Explain why negative edge weights break Dijkstra's greedy invariant.",
                                ),
                                difficulty=3,
                                minutes=45,
                                fundamentals_depth=None,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "directed-graphs-and-connectivity",
                "name": "Directed Graphs & Connectivity",
                "description": "Order dependencies, track components and build spanning forests.",
                "subtopics": (
                    {
                        "key": "topological-order",
                        "name": "Topological Order",
                        "description": "Linearise directed acyclic graphs.",
                        "concepts": (
                            _kc(
                                "GRAPH_TOPO",
                                "Topological Sort & DAG Scheduling",
                                "Order vertices of a DAG so every edge points forward.",
                                (
                                    "Implement Kahn's algorithm and DFS-based topological sort while detecting cycles.",
                                    "Apply topological ordering to dependency and course-scheduling problems.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "disjoint-sets",
                        "name": "Disjoint Sets",
                        "description": "Track and merge components efficiently.",
                        "concepts": (
                            _kc(
                                "GRAPH_DSU",
                                "Disjoint Set Union (Union-Find)",
                                "Maintain disjoint sets with union by rank and path compression.",
                                (
                                    "Implement find with path compression and union by rank or size.",
                                    "Use Union-Find to count components or detect cycles in undirected graphs.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "minimum-spanning-trees",
                        "name": "Minimum Spanning Trees",
                        "description": "Connect all vertices with minimum total edge weight.",
                        "concepts": (
                            _kc(
                                "GRAPH_MST",
                                "Minimum Spanning Trees (Kruskal & Prim)",
                                "Construct a minimum-weight spanning tree using Kruskal's or Prim's algorithm.",
                                (
                                    "Compare Kruskal's algorithm with Union-Find and Prim's heap-based algorithm.",
                                    "Apply cut and cycle properties to justify greedy edge selection.",
                                ),
                                difficulty=3,
                                minutes=40,
                                fundamentals_depth=None,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "greedy",
        "name": "Greedy",
        "description": (
            "Greedy choice properties, exchange reasoning and classic greedy "
            "applications including interval scheduling, coin counterexamples and "
            "reachability."
        ),
        "topics": (
            {
                "key": "greedy-foundations",
                "name": "Greedy Foundations",
                "description": "Justify locally optimal choices.",
                "subtopics": (
                    {
                        "key": "greedy-choice-property",
                        "name": "Greedy Choice & Exchange",
                        "description": "Prove a greedy choice can be part of an optimal solution.",
                        "concepts": (
                            _kc(
                                "GREEDY_BASIC",
                                "Greedy Choice Property & Exchange Arguments",
                                "Recognise when a locally optimal choice leads to a globally optimal solution.",
                                (
                                    "State the greedy choice property and give exchange-argument sketches.",
                                    "Distinguish problems where greedy succeeds from those needing dynamic programming.",
                                ),
                                difficulty=2,
                                minutes=30,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "greedy-applications",
                "name": "Greedy Applications",
                "description": "Apply greedy selection to scheduling and reachability.",
                "subtopics": (
                    {
                        "key": "interval-scheduling",
                        "name": "Interval Scheduling",
                        "description": "Order intervals to maximise compatible choices.",
                        "concepts": (
                            _kc(
                                "GREEDY_SCHEDULE",
                                "Interval Scheduling & Activity Selection",
                                "Select the maximum number of non-overlapping intervals by earliest finish time.",
                                (
                                    "Sort by end time and greedily select compatible intervals.",
                                    "Explain why earliest-finish ordering is optimal via an exchange argument.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "coins-and-reachability",
                        "name": "Coins & Reachability",
                        "description": "Identify greedy successes and counterexamples.",
                        "concepts": (
                            _kc(
                                "GREEDY_COINS",
                                "Greedy Coin Change & Counterexamples",
                                "Apply greedy coin selection where the coin system permits it and identify counterexamples.",
                                (
                                    "Explain why greedy coin change fails for arbitrary denominations such as 1, 3 and 4.",
                                    "Recognise when a coin problem must be solved with dynamic programming instead.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                            _kc(
                                "GREEDY_REACH",
                                "Jump Game & Reachability Greedy",
                                "Track the furthest reachable index to decide reachability in one pass.",
                                (
                                    "Solve jump-game reachability by maintaining the farthest reachable index.",
                                    "Explain the greedy invariant and why no backtracking is required.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "backtracking",
        "name": "Backtracking",
        "description": (
            "Systematic decision-tree search with choose/explore/unchoose, pruning, "
            "combinatorial enumeration and grid/board search."
        ),
        "topics": (
            {
                "key": "backtracking-foundations",
                "name": "Backtracking Foundations",
                "description": "Explore partial solutions and undo choices.",
                "subtopics": (
                    {
                        "key": "decision-trees",
                        "name": "Decision Trees",
                        "description": "Model choices as a recursion tree.",
                        "concepts": (
                            _kc(
                                "BACKTRACK_BASIC",
                                "Backtracking Decision Trees",
                                "Solve constraint problems by choosing, recursing, and undoing each choice.",
                                (
                                    "Frame a backtracking solution as a decision tree with state and goals.",
                                    "Implement the choose -> explore -> unchoose template with correct base cases.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                    {
                        "key": "pruning-and-constraints",
                        "name": "Pruning & Constraints",
                        "description": "Cut off branches that cannot lead to a solution.",
                        "concepts": (
                            _kc(
                                "BACKTRACK_PRUNE",
                                "Constraint Propagation & Pruning",
                                "Reject invalid or hopeless partial states as early as possible.",
                                (
                                    "Identify feasibility checks that prune branches before exploring them.",
                                    "Reason about worst-case exponential complexity and how pruning improves practical search.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "backtracking-patterns",
                "name": "Backtracking Patterns",
                "description": "Reusable backtracking templates for common problem families.",
                "subtopics": (
                    {
                        "key": "combinatorial-enumeration",
                        "name": "Combinatorial Enumeration",
                        "description": "Generate subsets, permutations and combinations without duplicates.",
                        "concepts": (
                            _kc(
                                "BACKTRACK_SUBSETS",
                                "Subsets, Permutations & Combinations",
                                "Generate combinatorial objects in a canonical order without duplicates.",
                                (
                                    "Implement subset, permutation and combination generation with start indices or used flags.",
                                    "Avoid duplicate outputs when the input contains repeated values.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "grid-and-board-search",
                        "name": "Grid & Board Search",
                        "description": "Search paths and placements on grids and boards.",
                        "concepts": (
                            _kc(
                                "BACKTRACK_GRID",
                                "Grid Search & Word Paths",
                                "Explore paths on a grid or board while marking and restoring visited cells.",
                                (
                                    "Implement word search and path enumeration with in-place visited marking.",
                                    "Use bounds and feasibility checks to prune grid search early.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "dynamic-programming",
        "name": "Dynamic Programming",
        "description": (
            "Memoization and DP formulation, 1D and 2D state design, sequence DP and "
            "the knapsack family. The legacy coin-change target DP remains the "
            "Interview Ready extension."
        ),
        "topics": (
            {
                "key": "dp-foundations",
                "name": "DP Foundations",
                "description": "Identify overlapping subproblems and define state transitions.",
                "subtopics": (
                    {
                        "key": "overlapping-subproblems",
                        "name": "Overlapping Subproblems",
                        "description": "Cache repeated recursive work.",
                        "concepts": (
                            _kc(
                                "MEMO",
                                "Memoization",
                                "Cache recursive results keyed by the state parameters that change.",
                                (
                                    "Identify overlapping recursive subproblems and cache results keyed by changing state parameters.",
                                    "Convert a top-down memoized solution into a bottom-up DP table where appropriate.",
                                ),
                                difficulty=2,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "dp-formulation",
                        "name": "DP Formulation",
                        "description": "Define states, recurrences, base cases and evaluation order.",
                        "concepts": (
                            _kc(
                                "DP_1D",
                                "1D Dynamic Programming",
                                "Define a one-dimensional state and fill it in dependency order.",
                                (
                                    "Define the state meaning, transition, base cases and iteration order for 1D DP.",
                                    "Solve problems such as climbing stairs, house robber and coin change minimum coins.",
                                ),
                                difficulty=2,
                                minutes=35,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                            _kc(
                                "DP",
                                "Dynamic Programming (coin change target)",
                                "Formulate optimisation problems with explicit DP states and recurrences.",
                                (
                                    "Define DP states, recurrence transitions, and base cases to solve optimization problems such as coin change.",
                                    "Explain optimal substructure and choose between top-down and bottom-up formulations.",
                                ),
                                difficulty=3,
                                minutes=50,
                                fundamentals_depth=None,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "dp-patterns",
                "name": "DP Patterns",
                "description": "Recurring state shapes across DP problem families.",
                "subtopics": (
                    {
                        "key": "grid-and-matrix-dp",
                        "name": "Grid & Matrix DP",
                        "description": "Fill tables over grid coordinates.",
                        "concepts": (
                            _kc(
                                "DP_2D",
                                "2D DP: Grids & Paths",
                                "Model grid movement and two-parameter states with a 2D table.",
                                (
                                    "Define row/column states for grid path counting and minimum path sum.",
                                    "Optimise 2D DP space to one row when transitions only depend on the previous row.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "sequence-dp",
                        "name": "Sequence DP",
                        "description": "Compare prefixes or subsequences.",
                        "concepts": (
                            _kc(
                                "DP_SEQUENCE",
                                "Sequence DP: LCS & LIS",
                                "Solve subsequence problems with prefix or ending-index states.",
                                (
                                    "Derive the Longest Common Subsequence recurrence from prefix states.",
                                    "Solve Longest Increasing Subsequence and explain O(n^2) versus O(n log n) approaches.",
                                ),
                                difficulty=3,
                                minutes=40,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "knapsack-family",
                        "name": "Knapsack Family",
                        "description": "Choose items under a capacity constraint.",
                        "concepts": (
                            _kc(
                                "DP_KNAPSACK",
                                "0/1 & Unbounded Knapsack",
                                "Distinguish take-once and take-unlimited item DP transitions.",
                                (
                                    "Implement 0/1 knapsack with descending capacity iteration and unbounded knapsack with ascending iteration.",
                                    "Reduce subset-sum and partition problems to knapsack formulations.",
                                ),
                                difficulty=3,
                                minutes=40,
                                fundamentals_depth=2,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
    {
        "key": "advanced-problem-solving-patterns",
        "name": "Advanced Problem-Solving Patterns",
        "description": (
            "Cross-cutting patterns: bitwise operations, interval sweeps and "
            "difference arrays, divide-and-conquer reasoning and complexity trade-offs."
        ),
        "topics": (
            {
                "key": "bit-manipulation",
                "name": "Bit Manipulation",
                "description": "Work directly with binary representations.",
                "subtopics": (
                    {
                        "key": "bitwise-fundamentals",
                        "name": "Bitwise Fundamentals",
                        "description": "Apply bitwise operators and common bit tricks.",
                        "concepts": (
                            _kc(
                                "ADV_BITS",
                                "Bitwise Operations & Tricks",
                                "Use AND, OR, XOR, shifts and masks to inspect and modify bits.",
                                (
                                    "Compute masks, shifts and low-bit extraction, and explain two's-complement arithmetic.",
                                    "Use XOR and bit-counting tricks in problems such as single number and power-of-two checks.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "interval-and-sweep-patterns",
                "name": "Interval & Sweep Patterns",
                "description": "Process ranges and events efficiently.",
                "subtopics": (
                    {
                        "key": "interval-processing",
                        "name": "Interval Processing",
                        "description": "Sort and sweep intervals to merge or count overlaps.",
                        "concepts": (
                            _kc(
                                "ADV_INTERVALS",
                                "Interval Merging & Sweeping",
                                "Sort intervals and sweep endpoints to merge or analyse overlaps.",
                                (
                                    "Merge overlapping intervals by sorting by start and tracking the current end.",
                                    "Use line-sweep counting for meeting-room and overlap problems.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                    {
                        "key": "difference-arrays",
                        "name": "Difference Arrays",
                        "description": "Apply many range updates and read the result in one pass.",
                        "concepts": (
                            _kc(
                                "ADV_DIFF",
                                "Difference Arrays & Range Updates",
                                "Use a difference array to apply range additions in O(1) each and materialise with prefix sums.",
                                (
                                    "Translate inclusive range updates into difference endpoints and recover values with prefix sums.",
                                    "Explain why difference arrays trade extra storage for faster batch updates.",
                                ),
                                difficulty=2,
                                minutes=25,
                                fundamentals_depth=2,
                                interview_ready_depth=4,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "divide-and-conquer-reasoning",
                "name": "Divide & Conquer Reasoning",
                "description": "Split problems into independent subproblems and combine results.",
                "subtopics": (
                    {
                        "key": "decomposition",
                        "name": "Decomposition",
                        "description": "Recognise divide-and-conquer structure beyond sorting.",
                        "concepts": (
                            _kc(
                                "ADV_DIVCONQ",
                                "Divide-and-Conquer Decomposition",
                                "Split a problem, solve subproblems recursively and combine their answers.",
                                (
                                    "Identify divide, conquer and combine steps in problems such as maximum subarray or closest pair.",
                                    "Set up recurrences and apply the master theorem to bound complexity.",
                                ),
                                difficulty=3,
                                minutes=35,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
            {
                "key": "problem-solving-strategy",
                "name": "Problem-Solving Strategy",
                "description": "Select data structures and patterns deliberately.",
                "subtopics": (
                    {
                        "key": "complexity-tradeoffs",
                        "name": "Complexity Trade-offs",
                        "description": "Balance time, space and implementation complexity.",
                        "concepts": (
                            _kc(
                                "ADV_TRADEOFF",
                                "Data Structure & Complexity Trade-offs",
                                "Choose among arrays, hash tables, trees and sorted structures from problem constraints.",
                                (
                                    "Justify a data-structure choice from input size, required operations and memory limits.",
                                    "Recognise when preprocessing, sorting or caching changes the achievable complexity.",
                                ),
                                difficulty=3,
                                minutes=30,
                                fundamentals_depth=3,
                                interview_ready_depth=5,
                            ),
                        ),
                    },
                ),
            },
        ),
    },
)
