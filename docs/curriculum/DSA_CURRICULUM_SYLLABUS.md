# Akademos DSA Curriculum Syllabus

**Curriculum key:** `dsa` · **Version:** `day9-v1` · **Source of truth:** `backend/app/curriculum/dsa_curriculum.py` and `backend/app/curriculum/dsa_prerequisites.py`

This document is the complete syllabus for the Day 9 Akademos DSA curriculum. It documents every module, topic, subtopic, knowledge component (KC), learning objective, proficiency target, scope assignment and prerequisite edge. A machine-readable export of the same catalog lives in [`dsa_curriculum.json`](dsa_curriculum.json); the export is generated from the canonical Python definitions, which remain the single source of truth and are re-validated whenever the catalog is loaded or seeded into PostgreSQL.

## 1. Scope definitions

Both scopes study the same 13-module curriculum. A scope changes which KCs are in scope and the instructional target depth for each KC; it never creates a second curriculum. Target depths are instructional goals on the five-level proficiency framework below and are deliberately separate from the BKT mastery probability computed from learner answers.

| Scope | Audience | KCs | Topics | Subtopics | Modules | Estimated minutes | Description |
|---|---|---:|---:|---:|---:|---:|---|
| **Fundamentals** (`fundamentals`) | beginner-intermediate | 57 | 30 | 53 | 13 | 1765 | All 13 modules at a beginner-to-intermediate depth, covering core definitions, tracing and implementation of foundational patterns. |
| **Interview Ready** (`interview_ready`) | intermediate-advanced | 61 | 31 | 56 | 13 | 1935 | Everything in Fundamentals plus deeper optimisation and application targets and selected interview extensions (for example Dijkstra, minimum spanning trees and Lowest Common Ancestor). |

**Target-depth rules enforced by the validator**

- `fundamentals` KCs target L1–L3 and must also have an Interview Ready target depth that is equal to or deeper than the Fundamentals depth. All 13 modules contain Fundamentals KCs.
- `interview_ready` KCs target L3–L5. Interview Ready contains every Fundamentals KC plus the selected interview extensions.
- The first-release interview-only extensions are `DIJK` (Dijkstra's Algorithm), `DP` (Dynamic Programming (coin change target)), `GRAPH_MST` (Minimum Spanning Trees) and `TREE_LCA` (Lowest Common Ancestor).

## 2. Proficiency framework

| Level | Key | Name | Description |
|---|---|---|---|
| L1 | `recognise` | **Recognise** | Identify the concept, terminology and when it applies. |
| L2 | `understand` | **Understand** | Explain how it works, its invariants and its trade-offs. |
| L3 | `implement` | **Implement** | Implement the standard algorithm or data structure correctly. |
| L4 | `apply` | **Apply** | Choose and adapt it to solve unfamiliar problems. |
| L5 | `optimise` | **Optimise** | Prove or improve complexity and combine it with other patterns. |

Each KC stores two independent targets: `fundamentals_depth` (L1–L3 or null) and `interview_ready_depth` (L3–L5 or null). A KC that belongs to both scopes has one entry in the shared hierarchy and two target depths. For example, `ARR` targets L3 Implement in Fundamentals and L4 Apply in Interview Ready.

## 3. Curriculum at a glance

| # | Module | Key | Topics | Subtopics | KCs | Fundamentals KCs | Interview KCs | Est. min |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Programming / DSA Foundations | `programming-dsa-foundations` | 2 | 3 | 4 | 4 | 4 | 115 |
| 2 | Arrays & Strings | `arrays-and-strings` | 3 | 6 | 7 | 7 | 7 | 195 |
| 3 | Searching & Sorting | `searching-and-sorting` | 2 | 5 | 6 | 6 | 6 | 185 |
| 4 | Hashing | `hashing` | 2 | 4 | 4 | 4 | 4 | 110 |
| 5 | Linked Lists | `linked-lists` | 2 | 4 | 4 | 4 | 4 | 110 |
| 6 | Stacks & Queues | `stacks-and-queues` | 3 | 4 | 4 | 4 | 4 | 120 |
| 7 | Trees & BSTs | `trees-and-bsts` | 2 | 5 | 5 | 4 | 5 | 165 |
| 8 | Heaps & Priority Queues | `heaps-and-priority-queues` | 2 | 3 | 3 | 3 | 3 | 95 |
| 9 | Graphs | `graphs` | 3 | 5 | 5 | 3 | 5 | 195 |
| 10 | Greedy | `greedy` | 2 | 3 | 4 | 4 | 4 | 120 |
| 11 | Backtracking | `backtracking` | 2 | 4 | 4 | 4 | 4 | 135 |
| 12 | Dynamic Programming | `dynamic-programming` | 2 | 5 | 6 | 5 | 6 | 235 |
| 13 | Advanced Problem-Solving Patterns | `advanced-problem-solving-patterns` | 4 | 5 | 5 | 5 | 5 | 155 |
| | **Total** | | **31** | **56** | **61** | **57** | **61** | **1935** |

Prerequisite graph: **99** directed edges (**77** hard, **22** soft), **4** roots (`BIGO`, `REC`, `FOUND_MEMORY`, `ARR`), no self edges, no duplicate pairs and no cycles. The legacy Day 1–8 graph's 9 edges are preserved verbatim. See [`PREREQUISITE_GRAPH.md`](PREREQUISITE_GRAPH.md).

## 4. Hierarchy and module syllabus

Hierarchy: **module → topic → subtopic → knowledge component (KC)**. Module, topic and subtopic keys are lowercase slugs; KC keys are uppercase stable identifiers. Declaration order is a valid topological order of the prerequisite DAG.

### Module 1 — Programming / DSA Foundations

`programming-dsa-foundations` · 2 topics · 3 subtopics · 4 KCs · 115 minutes

Complexity analysis, recursion and memory models that underpin every later data structure and algorithm.

#### 1.1 Complexity Analysis (`complexity-analysis`)

Reason about running time, space and recursive cost. · 2 subtopics · 3 KCs

##### Asymptotic Notation (`asymptotic-notation`)

Describe growth rates and amortised cost.

- **`BIGO` — Big-O / Time Complexity** · legacy mapping: **REUSE**
  - Express how running time and memory grow with input size.
  - **Objectives:**
    - Determine asymptotic time and space complexity from loops, recurrence size, and state counts.
    - Compare candidate solutions by their asymptotic growth before implementation.
  - **Metadata:** domain `dsa` · difficulty 1 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** none (root KC)
- **`COMP_AMORTIZED` — Amortized Analysis** · legacy mapping: **ADD**
  - Average the cost of a sequence of operations when occasional operations are expensive.
  - **Objectives:**
    - Explain why dynamic-array append and resizing are amortised O(1).
    - Use aggregate or potential reasoning to bound worst-case sequences of operations.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `BIGO` (hard)

##### Recursive Analysis (`recursive-analysis`)

Formulate and trace recursive solutions.

- **`REC` — Recursion** · legacy mapping: **EXPAND**
  - Break problems into smaller instances solved by the same function.
  - **Objectives:**
    - Formulate base cases, recursive transitions, and call-stack execution traces without infinite recursion.
    - Decompose sorting, tree, backtracking and divide-and-conquer algorithms into recursive subproblems.
  - **Metadata:** domain `dsa` · difficulty 2 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** none (root KC)

#### 1.2 Memory & Data Representation (`memory-and-representation`)

Understand how values, references and bits are stored. · 1 subtopics · 1 KCs

##### Memory Model (`memory-model`)

Relate contiguous storage, references and allocation.

- **`FOUND_MEMORY` — Memory Layout & References** · legacy mapping: **ADD**
  - Distinguish contiguous storage from pointer-linked structures.
  - **Objectives:**
    - Explain stack, heap and reference semantics for arrays and linked nodes.
    - Predict when copying or aliasing occurs during data-structure operations.
  - **Metadata:** domain `dsa` · difficulty 1 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L3 Implement
  - **Prerequisites:** none (root KC)

### Module 2 — Arrays & Strings

`arrays-and-strings` · 3 topics · 6 subtopics · 7 KCs · 195 minutes

Contiguous sequence fundamentals plus the two-pointer, prefix-sum, sliding-window, matrix and string patterns built on them.

#### 2.1 Array Fundamentals (`array-fundamentals`)

Traverse, update and reorganise contiguous sequences. · 3 subtopics · 4 KCs

##### Indexing & Traversal (`indexing-and-traversal`)

Use indices and bounds safely.

- **`ARR` — Arrays** · legacy mapping: **REUSE**
  - Store and manipulate contiguous sequences with constant-time indexing.
  - **Objectives:**
    - Index contiguous sequences safely, compute bounds, and iterate over fixed-size tables.
    - Choose arrays when random access or cache-friendly traversal matters.
  - **Metadata:** domain `dsa` · difficulty 1 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** none (root KC)

##### In-Place Techniques (`in-place-techniques`)

Coordinate indices and precomputed sums without extra passes.

- **`ARR_TWOPTR` — Two Pointers** · legacy mapping: **ADD**
  - Use two coordinated indices to scan, partition or pair elements in one pass.
  - **Objectives:**
    - Apply converging and same-direction two-pointer scans to sorted arrays and strings.
    - Recognise when two pointers reduce an O(n^2) pair search to O(n).
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard)
- **`ARR_PREFIX` — Prefix Sums** · legacy mapping: **ADD**
  - Precompute cumulative sums so range sums become constant-time lookups.
  - **Objectives:**
    - Build prefix sums and answer range-sum queries in O(1).
    - Choose prefix sums when a problem asks for repeated subarray aggregate queries.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard)

##### Window Techniques (`window-techniques`)

Maintain a moving contiguous window.

- **`ARR_SLIDING` — Sliding Window** · legacy mapping: **ADD**
  - Maintain a contiguous window whose bounds advance to reuse work.
  - **Objectives:**
    - Distinguish fixed-size and variable-size sliding windows.
    - Maintain window state incrementally instead of recomputing from scratch.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard); `ARR_TWOPTR` (soft)

#### 2.2 2D Arrays & Matrices (`two-dimensional-arrays`)

Represent and traverse grid-shaped data. · 1 subtopics · 1 KCs

##### Matrix Traversal (`matrix-traversal`)

Navigate rows, columns and diagonals.

- **`ARR_2D` — 2D Arrays & Matrices** · legacy mapping: **ADD**
  - Model grids as row-and-column indexed structures and traverse them systematically.
  - **Objectives:**
    - Traverse rows, columns and neighbours with correct boundary checks.
    - Rotate, transpose or search a matrix using index arithmetic.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard)

#### 2.3 String Fundamentals (`string-fundamentals`)

Manipulate text as character sequences. · 2 subtopics · 2 KCs

##### String Operations (`string-operations`)

Index, build and compare strings efficiently.

- **`STR_BASIC` — Strings & Character Arrays** · legacy mapping: **ADD**
  - Understand immutable strings, character arrays and efficient construction.
  - **Objectives:**
    - Convert between strings and mutable character arrays and reason about immutability costs.
    - Implement common traversal, reversal and normalisation operations.
  - **Metadata:** domain `dsa` · difficulty 1 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L3 Implement
  - **Prerequisites:** `ARR` (hard)

##### String Patterns (`string-patterns`)

Recognise frequency and symmetry patterns in text.

- **`STR_ANAGRAM` — Anagram & Palindrome Checks** · legacy mapping: **ADD**
  - Compare strings by character inventory or mirrored symmetry.
  - **Objectives:**
    - Decide whether two strings are anagrams using counting or sorting strategies.
    - Check palindromes with two pointers and explain trade-offs against extra storage.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `STR_BASIC` (hard); `ARR_TWOPTR` (soft)

### Module 3 — Searching & Sorting

`searching-and-sorting` · 2 topics · 5 subtopics · 6 KCs · 185 minutes

Binary search and its variants, elementary and divide-and-conquer sorts, and comparator-based sorting applications.

#### 3.1 Searching (`searching`)

Locate values and boundaries in ordered or monotone spaces. · 2 subtopics · 2 KCs

##### Linear & Binary Search (`linear-and-binary-search`)

Halve the search space with invariant-preserving midpoints.

- **`SEARCH_BINARY` — Binary Search** · legacy mapping: **ADD**
  - Find a target in a sorted sequence by discarding half the remaining range each step.
  - **Objectives:**
    - Implement binary search with correct midpoint and inclusive/exclusive bounds.
    - State the loop invariant and O(log n) complexity of binary search.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard); `BIGO` (soft)

##### Binary Search Variants (`binary-search-variants`)

Search boundaries and monotone predicate spaces.

- **`SEARCH_BOUNDS` — Binary Search on Boundaries & Answer** · legacy mapping: **ADD**
  - Adapt binary search to first/last occurrences and monotone feasibility checks.
  - **Objectives:**
    - Find lower and upper bounds without off-by-one errors.
    - Binary search a numeric answer space when feasibility is monotone.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `SEARCH_BINARY` (hard)

#### 3.2 Sorting Algorithms (`sorting-algorithms`)

Compare sorting strategies by invariants and complexity. · 3 subtopics · 4 KCs

##### Elementary Sorts (`elementary-sorts`)

Quadratic sorting algorithms for small or nearly sorted inputs.

- **`SORT_ELEMENTARY` — Bubble, Selection & Insertion Sort** · legacy mapping: **ADD**
  - Trace and compare the elementary O(n^2) sorting algorithms.
  - **Objectives:**
    - Trace each elementary sort on an example and state its best/worst time complexity.
    - Explain stability and when insertion sort is a good choice.
  - **Metadata:** domain `dsa` · difficulty 1 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L3 Implement
  - **Prerequisites:** `ARR` (hard); `BIGO` (soft)

##### Divide & Conquer Sorts (`divide-and-conquer-sorts`)

Recursive sorts that split, solve and combine.

- **`SORT_MERGE` — Merge Sort** · legacy mapping: **ADD**
  - Sort by recursively sorting halves and merging two ordered runs.
  - **Objectives:**
    - Implement merge sort and explain its O(n log n) time and O(n) auxiliary space.
    - Explain why merge sort is stable and how the merge step works.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard); `REC` (hard); `BIGO` (soft)
- **`SORT_QUICK` — Quick Sort & Partitioning** · legacy mapping: **ADD**
  - Sort in place by partitioning around a pivot and recursing.
  - **Objectives:**
    - Implement Lomuto or Hoare partitioning and trace a partition step.
    - Explain worst-case O(n^2) behaviour, pivot choice and expected O(n log n) time.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard); `REC` (hard); `SORT_ELEMENTARY` (soft)

##### Sorting Applications (`sorting-applications`)

Sort custom records and exploit ordering.

- **`SORT_CUSTOM` — Comparator Sorting & Stability** · legacy mapping: **ADD**
  - Order records with custom comparators and reason about stable ties.
  - **Objectives:**
    - Write a correct comparator for tuples or records and avoid invalid ordering relations.
    - Choose sorting as a preprocessing step for greedy and interval problems.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard); `SORT_ELEMENTARY` (soft)

### Module 4 — Hashing

`hashing` · 2 topics · 4 subtopics · 4 KCs · 110 minutes

Hash functions, collision handling, maps/sets and the frequency, grouping and deduplication patterns built on hash tables.

#### 4.1 Hash Tables (`hash-tables`)

Map keys to buckets with expected O(1) operations. · 2 subtopics · 2 KCs

##### Hash Functions & Collisions (`hash-functions-and-collisions`)

Distribute keys and resolve collisions.

- **`HASH_COLLISION` — Hash Functions & Collision Resolution** · legacy mapping: **ADD**
  - Explain how hash functions map keys to buckets and how collisions are handled.
  - **Objectives:**
    - Describe chaining and open addressing as collision-resolution strategies.
    - Explain load factor, resizing and expected versus worst-case complexity.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard)

##### Maps & Sets (`maps-and-sets`)

Use key-value and membership abstractions.

- **`HASH_MAP` — Hash Maps & Sets** · legacy mapping: **ADD**
  - Use hash maps and sets for expected O(1) lookup, insertion and membership.
  - **Objectives:**
    - Choose a hash map or set to replace linear scans for membership and counting.
    - Explain key choice, equality semantics and when hashing is inappropriate.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard); `HASH_COLLISION` (hard)

#### 4.2 Hashing Patterns (`hashing-patterns`)

Apply hash tables to counting and grouping. · 2 subtopics · 2 KCs

##### Frequency Counting (`frequency-counting`)

Count occurrences in one pass.

- **`HASH_FREQ` — Frequency Maps & Counting** · legacy mapping: **ADD**
  - Tally occurrences and compare inventories with a hash map.
  - **Objectives:**
    - Count frequencies in one pass and use counts to answer order-insensitive questions.
    - Recognise complementary lookups such as pair sums and anagram checks.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `HASH_MAP` (hard)

##### Grouping & Deduplication (`grouping-and-deduplication`)

Group equivalent keys and remove duplicates.

- **`HASH_GROUP` — Grouping & Deduplication** · legacy mapping: **ADD**
  - Group records by a derived key and deduplicate via sets or maps.
  - **Objectives:**
    - Group records in O(n) using canonical keys such as sorted strings or tuples.
    - Deduplicate and detect first-seen items while preserving deterministic order.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `HASH_MAP` (hard)

### Module 5 — Linked Lists

`linked-lists` · 2 topics · 4 subtopics · 4 KCs · 110 minutes

Pointer-linked nodes, traversal, reversal, fast/slow pointer patterns and cycle detection.

#### 5.1 Singly Linked Lists (`singly-linked-lists`)

Build and mutate node-based sequences. · 3 subtopics · 3 KCs

##### Nodes & Traversal (`nodes-and-traversal`)

Link nodes with references and walk the chain.

- **`LL_BASIC` — Singly Linked Lists** · legacy mapping: **ADD**
  - Represent sequences as linked nodes with next references.
  - **Objectives:**
    - Traverse, insert and delete nodes while handling head and tail edge cases.
    - Compare linked-list operations with array operations for time and memory.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `FOUND_MEMORY` (hard)

##### Mutation & Reversal (`mutation-and-reversal`)

Rewire pointers safely.

- **`LL_REVERSE` — Linked List Reversal** · legacy mapping: **ADD**
  - Reverse a linked list iteratively or recursively by rewiring next pointers.
  - **Objectives:**
    - Implement iterative reversal with prev/current/next pointers.
    - Identify and preserve pointers needed before overwriting a link.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `LL_BASIC` (hard)

##### Pointer Techniques (`pointer-techniques`)

Move multiple references at different speeds.

- **`LL_POINTERS` — Fast & Slow Pointers** · legacy mapping: **ADD**
  - Use two references moving at different rates to find middles, offsets or cycles.
  - **Objectives:**
    - Find the middle of a list and detect cycles with Floyd's algorithm.
    - Explain why fast and slow pointers meet inside a cycle and how to find its start.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `LL_BASIC` (hard)

#### 5.2 List Algorithms (`list-algorithms`)

Combine traversal with invariants and auxiliary structures. · 1 subtopics · 1 KCs

##### Cycle Detection & Variants (`cycle-detection`)

Handle cyclic lists and alternative structures.

- **`LL_CYCLE` — Cycle Detection** · legacy mapping: **ADD**
  - Detect and reason about cycles in linked structures.
  - **Objectives:**
    - Detect a cycle in O(1) extra space and locate the cycle entry.
    - Compare Floyd's algorithm with hash-set tracking for time and space trade-offs.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `LL_POINTERS` (hard); `HASH_MAP` (soft)

### Module 6 — Stacks & Queues

`stacks-and-queues` · 3 topics · 4 subtopics · 4 KCs · 120 minutes

LIFO and FIFO fundamentals, expression evaluation, monotonic stacks and monotonic queues for sliding windows.

#### 6.1 Stack & Queue Fundamentals (`stack-and-queue-fundamentals`)

Choose LIFO or FIFO buffering. · 1 subtopics · 1 KCs

##### LIFO & FIFO Operations (`lifo-and-fifo-operations`)

Trace push, pop, enqueue and dequeue operations.

- **`STKQ` — Stack and Queue** · legacy mapping: **REUSE**
  - Use stacks for last-in-first-out and queues for first-in-first-out processing.
  - **Objectives:**
    - Select LIFO or FIFO buffering and trace push/pop or enqueue/dequeue operations.
    - Implement stack and queue operations with arrays or linked structures and state their complexity.
  - **Metadata:** domain `dsa` · difficulty 1 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard)

#### 6.2 Stack Patterns (`stack-patterns`)

Use stacks to track structure and monotonic order. · 2 subtopics · 2 KCs

##### Expression & Parsing (`expression-evaluation`)

Match delimiters and evaluate structured expressions.

- **`STACK_EXPR` — Parentheses & Expression Evaluation** · legacy mapping: **ADD**
  - Use a stack to match delimiters and evaluate nested or postfix expressions.
  - **Objectives:**
    - Validate balanced brackets with a stack and handle all delimiter types.
    - Evaluate postfix or infix expressions using operand and operator stacks.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `STKQ` (hard); `STR_BASIC` (soft)

##### Monotonic Stack (`monotonic-stack`)

Maintain candidate indices in monotonic order.

- **`STACK_MONOTONIC` — Monotonic Stack** · legacy mapping: **ADD**
  - Maintain stack indices in monotonic value order to find next/previous greater or smaller elements.
  - **Objectives:**
    - Use a monotonic stack to find next greater element and daily temperatures in O(n).
    - Explain why each index is pushed and popped at most once.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `STKQ` (hard); `ARR` (hard)

#### 6.3 Queue Patterns (`queue-patterns`)

Track window maxima with a monotonic deque. · 1 subtopics · 1 KCs

##### Sliding Window Queues (`sliding-window-queues`)

Expire old elements while preserving the best candidate.

- **`QUEUE_WINDOW` — Monotonic Queue & Sliding Window Maximum** · legacy mapping: **ADD**
  - Use a deque of candidate indices to maintain the maximum of each moving window.
  - **Objectives:**
    - Compute sliding-window maxima in O(n) with a monotonic deque.
    - Explain when front elements expire and why dominated elements are removed.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `STKQ` (hard); `ARR_SLIDING` (hard)

### Module 7 — Trees & BSTs

`trees-and-bsts` · 2 topics · 5 subtopics · 5 KCs · 165 minutes

Binary tree traversals and properties, Lowest Common Ancestor as an Interview Ready extension, binary search tree operations and balanced tree trade-offs.

#### 7.1 Binary Trees (`binary-trees`)

Traverse and reason about hierarchical node structures. · 3 subtopics · 3 KCs

##### Tree Traversals (`tree-traversals`)

Visit every node in a well-defined order.

- **`TREE` — Trees** · legacy mapping: **REUSE**
  - Represent hierarchical data with nodes and child references.
  - **Objectives:**
    - Traverse binary and general trees recursively and reason about height and subtree properties.
    - Implement preorder, inorder, postorder and level-order traversals.
  - **Metadata:** domain `dsa` · difficulty 2 · 40 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `REC` (hard)

##### Tree Properties (`tree-properties`)

Compute structural metrics from subtree results.

- **`TREE_DEPTH` — Tree Depth, Height & Diameter** · legacy mapping: **ADD**
  - Compute depth, height, balanced checks and diameter from recursive subtree summaries.
  - **Objectives:**
    - Write recursive functions that return height or balance information bottom-up.
    - Compute tree diameter in one traversal and explain the recurrence.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `TREE` (hard)

##### Ancestor Queries (`ancestor-queries`)

Locate shared ancestors in a tree.

- **`TREE_LCA` — Lowest Common Ancestor** · legacy mapping: **ADD**
  - Find the deepest node that is an ancestor of two given tree nodes.
  - **Objectives:**
    - Implement Lowest Common Ancestor for a binary tree with recursion.
    - Explain ancestor paths and how parent pointers or binary lifting support repeated queries.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes interview_ready · target depths: Fundamentals —, Interview Ready L4 Apply
  - **Prerequisites:** `TREE` (hard)

#### 7.2 Binary Search Trees (`binary-search-trees`)

Maintain ordered trees and understand balancing. · 2 subtopics · 2 KCs

##### BST Operations (`bst-operations`)

Search, insert and delete using ordering invariants.

- **`BST_OPS` — Binary Search Tree Operations** · legacy mapping: **ADD**
  - Maintain the BST ordering invariant across search, insertion and deletion.
  - **Objectives:**
    - Search, insert and delete in a BST including the two-child deletion case.
    - Explain how tree height determines operation complexity.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `TREE` (hard); `SEARCH_BINARY` (hard)

##### Balanced Trees (`balanced-trees`)

Keep tree height logarithmic.

- **`BST_BALANCED` — Balanced Trees Overview** · legacy mapping: **ADD**
  - Explain how rotations and balance invariants keep search trees shallow.
  - **Objectives:**
    - Describe AVL and Red-Black tree balance invariants at a conceptual level.
    - Explain why balanced trees guarantee O(log n) search, insert and delete.
  - **Metadata:** domain `dsa` · difficulty 3 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L3 Implement
  - **Prerequisites:** `BST_OPS` (hard)

### Module 8 — Heaps & Priority Queues

`heaps-and-priority-queues` · 2 topics · 3 subtopics · 3 KCs · 95 minutes

Array-backed binary heaps, heap construction and sorting, and priority-queue applications such as top-K selection.

#### 8.1 Heap Fundamentals (`heap-fundamentals`)

Maintain heap order in a complete binary tree stored in an array. · 2 subtopics · 2 KCs

##### Heap Structure & Operations (`heap-structure-and-operations`)

Bubble values up and down while preserving heap order.

- **`HEAP` — Heaps** · legacy mapping: **REUSE**
  - Maintain heap-order invariants in an array-backed complete tree.
  - **Objectives:**
    - Maintain heap-order invariants in an array-backed complete tree for extract-min and push operations.
    - Use child/parent index arithmetic to sift up and sift down correctly.
  - **Metadata:** domain `dsa` · difficulty 2 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `ARR` (hard); `TREE` (soft)

##### Heap Construction & Sorting (`heap-construction-and-sorting`)

Build heaps in linear time and sort with them.

- **`HEAP_SORT` — Heap Construction & Heap Sort** · legacy mapping: **ADD**
  - Build a heap in O(n) and repeatedly extract the root to sort in place.
  - **Objectives:**
    - Implement bottom-up heapify and explain its O(n) bound.
    - Trace heap sort and state its time and auxiliary space complexity.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `HEAP` (hard); `SORT_ELEMENTARY` (soft)

#### 8.2 Priority Queue Applications (`priority-queue-applications`)

Use heaps to keep only the most relevant elements. · 1 subtopics · 1 KCs

##### Top-K & Streaming Selection (`top-k-and-streaming`)

Bound memory with a size-k heap.

- **`HEAP_TOPK` — Top-K & Streaming Selection** · legacy mapping: **ADD**
  - Maintain the k largest or smallest elements seen so far with a bounded heap.
  - **Objectives:**
    - Choose a min-heap or max-heap of size k to compute top-K in O(n log k).
    - Apply heap selection to streaming data without storing the full input.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `HEAP` (hard); `SORT_CUSTOM` (soft)

### Module 9 — Graphs

`graphs` · 3 topics · 5 subtopics · 5 KCs · 195 minutes

Graph representations and traversals, topological sorting, disjoint-set union, with Dijkstra's algorithm and minimum spanning trees as selected Interview Ready extensions.

#### 9.1 Graph Representation & Traversal (`graph-representation-and-traversal`)

Represent relationships and explore reachable vertices. · 1 subtopics · 1 KCs

##### Representation & Traversal (`representation-and-traversal`)

Choose adjacency lists or matrices and traverse with visited tracking.

- **`GRAPH` — Graphs / BFS and DFS** · legacy mapping: **REUSE**
  - Represent graphs and explore vertices and edges systematically.
  - **Objectives:**
    - Represent graphs with adjacency lists and execute BFS/DFS traversals with visited tracking.
    - Choose BFS or DFS for shortest unweighted paths, reachability and component questions.
  - **Metadata:** domain `dsa` · difficulty 2 · 45 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `STKQ` (hard); `HASH_MAP` (soft)

#### 9.2 Weighted Shortest Paths (`weighted-shortest-paths`)

Relax edge weights to compute shortest paths. · 1 subtopics · 1 KCs

##### Dijkstra's Algorithm (`dijkstra`)

Greedy shortest paths with a priority queue.

- **`DIJK` — Dijkstra's Algorithm** · legacy mapping: **REUSE**
  - Compute single-source shortest paths on non-negative weighted graphs.
  - **Objectives:**
    - Compute single-source shortest paths on non-negative weighted graphs using priority-queue edge relaxation.
    - Explain why negative edge weights break Dijkstra's greedy invariant.
  - **Metadata:** domain `dsa` · difficulty 3 · 45 min · scopes interview_ready · target depths: Fundamentals —, Interview Ready L5 Optimise
  - **Prerequisites:** `GRAPH` (hard); `HEAP` (hard)

#### 9.3 Directed Graphs & Connectivity (`directed-graphs-and-connectivity`)

Order dependencies, track components and build spanning forests. · 3 subtopics · 3 KCs

##### Topological Order (`topological-order`)

Linearise directed acyclic graphs.

- **`GRAPH_TOPO` — Topological Sort & DAG Scheduling** · legacy mapping: **ADD**
  - Order vertices of a DAG so every edge points forward.
  - **Objectives:**
    - Implement Kahn's algorithm and DFS-based topological sort while detecting cycles.
    - Apply topological ordering to dependency and course-scheduling problems.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `GRAPH` (hard); `STKQ` (soft)

##### Disjoint Sets (`disjoint-sets`)

Track and merge components efficiently.

- **`GRAPH_DSU` — Disjoint Set Union (Union-Find)** · legacy mapping: **ADD**
  - Maintain disjoint sets with union by rank and path compression.
  - **Objectives:**
    - Implement find with path compression and union by rank or size.
    - Use Union-Find to count components or detect cycles in undirected graphs.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `ARR` (hard); `TREE` (soft)

##### Minimum Spanning Trees (`minimum-spanning-trees`)

Connect all vertices with minimum total edge weight.

- **`GRAPH_MST` — Minimum Spanning Trees (Kruskal & Prim)** · legacy mapping: **ADD**
  - Construct a minimum-weight spanning tree using Kruskal's or Prim's algorithm.
  - **Objectives:**
    - Compare Kruskal's algorithm with Union-Find and Prim's heap-based algorithm.
    - Apply cut and cycle properties to justify greedy edge selection.
  - **Metadata:** domain `dsa` · difficulty 3 · 40 min · scopes interview_ready · target depths: Fundamentals —, Interview Ready L4 Apply
  - **Prerequisites:** `GRAPH` (hard); `GRAPH_DSU` (hard); `HEAP` (hard)

### Module 10 — Greedy

`greedy` · 2 topics · 3 subtopics · 4 KCs · 120 minutes

Greedy choice properties, exchange reasoning and classic greedy applications including interval scheduling, coin counterexamples and reachability.

#### 10.1 Greedy Foundations (`greedy-foundations`)

Justify locally optimal choices. · 1 subtopics · 1 KCs

##### Greedy Choice & Exchange (`greedy-choice-property`)

Prove a greedy choice can be part of an optimal solution.

- **`GREEDY_BASIC` — Greedy Choice Property & Exchange Arguments** · legacy mapping: **ADD**
  - Recognise when a locally optimal choice leads to a globally optimal solution.
  - **Objectives:**
    - State the greedy choice property and give exchange-argument sketches.
    - Distinguish problems where greedy succeeds from those needing dynamic programming.
  - **Metadata:** domain `dsa` · difficulty 2 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `SORT_CUSTOM` (hard); `BIGO` (soft)

#### 10.2 Greedy Applications (`greedy-applications`)

Apply greedy selection to scheduling and reachability. · 2 subtopics · 3 KCs

##### Interval Scheduling (`interval-scheduling`)

Order intervals to maximise compatible choices.

- **`GREEDY_SCHEDULE` — Interval Scheduling & Activity Selection** · legacy mapping: **ADD**
  - Select the maximum number of non-overlapping intervals by earliest finish time.
  - **Objectives:**
    - Sort by end time and greedily select compatible intervals.
    - Explain why earliest-finish ordering is optimal via an exchange argument.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `GREEDY_BASIC` (hard); `SORT_CUSTOM` (hard)

##### Coins & Reachability (`coins-and-reachability`)

Identify greedy successes and counterexamples.

- **`GREEDY_COINS` — Greedy Coin Change & Counterexamples** · legacy mapping: **ADD**
  - Apply greedy coin selection where the coin system permits it and identify counterexamples.
  - **Objectives:**
    - Explain why greedy coin change fails for arbitrary denominations such as 1, 3 and 4.
    - Recognise when a coin problem must be solved with dynamic programming instead.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `GREEDY_BASIC` (hard)
- **`GREEDY_REACH` — Jump Game & Reachability Greedy** · legacy mapping: **ADD**
  - Track the furthest reachable index to decide reachability in one pass.
  - **Objectives:**
    - Solve jump-game reachability by maintaining the farthest reachable index.
    - Explain the greedy invariant and why no backtracking is required.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `GREEDY_BASIC` (hard); `ARR` (hard)

### Module 11 — Backtracking

`backtracking` · 2 topics · 4 subtopics · 4 KCs · 135 minutes

Systematic decision-tree search with choose/explore/unchoose, pruning, combinatorial enumeration and grid/board search.

#### 11.1 Backtracking Foundations (`backtracking-foundations`)

Explore partial solutions and undo choices. · 2 subtopics · 2 KCs

##### Decision Trees (`decision-trees`)

Model choices as a recursion tree.

- **`BACKTRACK_BASIC` — Backtracking Decision Trees** · legacy mapping: **ADD**
  - Solve constraint problems by choosing, recursing, and undoing each choice.
  - **Objectives:**
    - Frame a backtracking solution as a decision tree with state and goals.
    - Implement the choose -> explore -> unchoose template with correct base cases.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `REC` (hard); `TREE` (hard)

##### Pruning & Constraints (`pruning-and-constraints`)

Cut off branches that cannot lead to a solution.

- **`BACKTRACK_PRUNE` — Constraint Propagation & Pruning** · legacy mapping: **ADD**
  - Reject invalid or hopeless partial states as early as possible.
  - **Objectives:**
    - Identify feasibility checks that prune branches before exploring them.
    - Reason about worst-case exponential complexity and how pruning improves practical search.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `BACKTRACK_BASIC` (hard)

#### 11.2 Backtracking Patterns (`backtracking-patterns`)

Reusable backtracking templates for common problem families. · 2 subtopics · 2 KCs

##### Combinatorial Enumeration (`combinatorial-enumeration`)

Generate subsets, permutations and combinations without duplicates.

- **`BACKTRACK_SUBSETS` — Subsets, Permutations & Combinations** · legacy mapping: **ADD**
  - Generate combinatorial objects in a canonical order without duplicates.
  - **Objectives:**
    - Implement subset, permutation and combination generation with start indices or used flags.
    - Avoid duplicate outputs when the input contains repeated values.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `BACKTRACK_BASIC` (hard); `REC` (hard)

##### Grid & Board Search (`grid-and-board-search`)

Search paths and placements on grids and boards.

- **`BACKTRACK_GRID` — Grid Search & Word Paths** · legacy mapping: **ADD**
  - Explore paths on a grid or board while marking and restoring visited cells.
  - **Objectives:**
    - Implement word search and path enumeration with in-place visited marking.
    - Use bounds and feasibility checks to prune grid search early.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `BACKTRACK_BASIC` (hard); `GRAPH` (soft)

### Module 12 — Dynamic Programming

`dynamic-programming` · 2 topics · 5 subtopics · 6 KCs · 235 minutes

Memoization and DP formulation, 1D and 2D state design, sequence DP and the knapsack family. The legacy coin-change target DP remains the Interview Ready extension.

#### 12.1 DP Foundations (`dp-foundations`)

Identify overlapping subproblems and define state transitions. · 2 subtopics · 3 KCs

##### Overlapping Subproblems (`overlapping-subproblems`)

Cache repeated recursive work.

- **`MEMO` — Memoization** · legacy mapping: **EXPAND**
  - Cache recursive results keyed by the state parameters that change.
  - **Objectives:**
    - Identify overlapping recursive subproblems and cache results keyed by changing state parameters.
    - Convert a top-down memoized solution into a bottom-up DP table where appropriate.
  - **Metadata:** domain `dsa` · difficulty 2 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `REC` (hard); `HASH_MAP` (soft)

##### DP Formulation (`dp-formulation`)

Define states, recurrences, base cases and evaluation order.

- **`DP_1D` — 1D Dynamic Programming** · legacy mapping: **ADD**
  - Define a one-dimensional state and fill it in dependency order.
  - **Objectives:**
    - Define the state meaning, transition, base cases and iteration order for 1D DP.
    - Solve problems such as climbing stairs, house robber and coin change minimum coins.
  - **Metadata:** domain `dsa` · difficulty 2 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `MEMO` (hard); `ARR` (hard)
- **`DP` — Dynamic Programming (coin change target)** · legacy mapping: **REUSE**
  - Formulate optimisation problems with explicit DP states and recurrences.
  - **Objectives:**
    - Define DP states, recurrence transitions, and base cases to solve optimization problems such as coin change.
    - Explain optimal substructure and choose between top-down and bottom-up formulations.
  - **Metadata:** domain `dsa` · difficulty 3 · 50 min · scopes interview_ready · target depths: Fundamentals —, Interview Ready L5 Optimise
  - **Prerequisites:** `MEMO` (hard); `ARR` (hard); `DP_1D` (soft)

#### 12.2 DP Patterns (`dp-patterns`)

Recurring state shapes across DP problem families. · 3 subtopics · 3 KCs

##### Grid & Matrix DP (`grid-and-matrix-dp`)

Fill tables over grid coordinates.

- **`DP_2D` — 2D DP: Grids & Paths** · legacy mapping: **ADD**
  - Model grid movement and two-parameter states with a 2D table.
  - **Objectives:**
    - Define row/column states for grid path counting and minimum path sum.
    - Optimise 2D DP space to one row when transitions only depend on the previous row.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `DP_1D` (hard); `ARR_2D` (hard)

##### Sequence DP (`sequence-dp`)

Compare prefixes or subsequences.

- **`DP_SEQUENCE` — Sequence DP: LCS & LIS** · legacy mapping: **ADD**
  - Solve subsequence problems with prefix or ending-index states.
  - **Objectives:**
    - Derive the Longest Common Subsequence recurrence from prefix states.
    - Solve Longest Increasing Subsequence and explain O(n^2) versus O(n log n) approaches.
  - **Metadata:** domain `dsa` · difficulty 3 · 40 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `DP_2D` (hard); `STR_BASIC` (soft)

##### Knapsack Family (`knapsack-family`)

Choose items under a capacity constraint.

- **`DP_KNAPSACK` — 0/1 & Unbounded Knapsack** · legacy mapping: **ADD**
  - Distinguish take-once and take-unlimited item DP transitions.
  - **Objectives:**
    - Implement 0/1 knapsack with descending capacity iteration and unbounded knapsack with ascending iteration.
    - Reduce subset-sum and partition problems to knapsack formulations.
  - **Metadata:** domain `dsa` · difficulty 3 · 40 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L5 Optimise
  - **Prerequisites:** `DP_1D` (hard); `DP_2D` (hard)

### Module 13 — Advanced Problem-Solving Patterns

`advanced-problem-solving-patterns` · 4 topics · 5 subtopics · 5 KCs · 155 minutes

Cross-cutting patterns: bitwise operations, interval sweeps and difference arrays, divide-and-conquer reasoning and complexity trade-offs.

#### 13.1 Bit Manipulation (`bit-manipulation`)

Work directly with binary representations. · 1 subtopics · 1 KCs

##### Bitwise Fundamentals (`bitwise-fundamentals`)

Apply bitwise operators and common bit tricks.

- **`ADV_BITS` — Bitwise Operations & Tricks** · legacy mapping: **ADD**
  - Use AND, OR, XOR, shifts and masks to inspect and modify bits.
  - **Objectives:**
    - Compute masks, shifts and low-bit extraction, and explain two's-complement arithmetic.
    - Use XOR and bit-counting tricks in problems such as single number and power-of-two checks.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L4 Apply
  - **Prerequisites:** `FOUND_MEMORY` (hard)

#### 13.2 Interval & Sweep Patterns (`interval-and-sweep-patterns`)

Process ranges and events efficiently. · 2 subtopics · 2 KCs

##### Interval Processing (`interval-processing`)

Sort and sweep intervals to merge or count overlaps.

- **`ADV_INTERVALS` — Interval Merging & Sweeping** · legacy mapping: **ADD**
  - Sort intervals and sweep endpoints to merge or analyse overlaps.
  - **Objectives:**
    - Merge overlapping intervals by sorting by start and tracking the current end.
    - Use line-sweep counting for meeting-room and overlap problems.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `SORT_CUSTOM` (hard); `ARR` (hard)

##### Difference Arrays (`difference-arrays`)

Apply many range updates and read the result in one pass.

- **`ADV_DIFF` — Difference Arrays & Range Updates** · legacy mapping: **ADD**
  - Use a difference array to apply range additions in O(1) each and materialise with prefix sums.
  - **Objectives:**
    - Translate inclusive range updates into difference endpoints and recover values with prefix sums.
    - Explain why difference arrays trade extra storage for faster batch updates.
  - **Metadata:** domain `dsa` · difficulty 2 · 25 min · scopes fundamentals, interview_ready · target depths: Fundamentals L2 Understand, Interview Ready L4 Apply
  - **Prerequisites:** `ARR_PREFIX` (hard)

#### 13.3 Divide & Conquer Reasoning (`divide-and-conquer-reasoning`)

Split problems into independent subproblems and combine results. · 1 subtopics · 1 KCs

##### Decomposition (`decomposition`)

Recognise divide-and-conquer structure beyond sorting.

- **`ADV_DIVCONQ` — Divide-and-Conquer Decomposition** · legacy mapping: **ADD**
  - Split a problem, solve subproblems recursively and combine their answers.
  - **Objectives:**
    - Identify divide, conquer and combine steps in problems such as maximum subarray or closest pair.
    - Set up recurrences and apply the master theorem to bound complexity.
  - **Metadata:** domain `dsa` · difficulty 3 · 35 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `REC` (hard); `SORT_MERGE` (hard); `BIGO` (soft)

#### 13.4 Problem-Solving Strategy (`problem-solving-strategy`)

Select data structures and patterns deliberately. · 1 subtopics · 1 KCs

##### Complexity Trade-offs (`complexity-tradeoffs`)

Balance time, space and implementation complexity.

- **`ADV_TRADEOFF` — Data Structure & Complexity Trade-offs** · legacy mapping: **ADD**
  - Choose among arrays, hash tables, trees and sorted structures from problem constraints.
  - **Objectives:**
    - Justify a data-structure choice from input size, required operations and memory limits.
    - Recognise when preprocessing, sorting or caching changes the achievable complexity.
  - **Metadata:** domain `dsa` · difficulty 3 · 30 min · scopes fundamentals, interview_ready · target depths: Fundamentals L3 Implement, Interview Ready L5 Optimise
  - **Prerequisites:** `BIGO` (hard); `HASH_MAP` (hard); `SORT_CUSTOM` (soft)

## 5. Existing Day 1–8 KC mapping

All ten existing KCs keep their stable key, name, difficulty, estimated minutes and legacy objective; learner mastery evidence keyed by these KCs is never reset or renamed. Eight KCs are **REUSE**, two (`REC`, `MEMO`) are **EXPAND** (identity and legacy objective preserved, with broader placement and additional objectives), and 51 KCs are **ADD**. No legacy KC is renamed or removed. See [`EXISTING_KC_MAPPING.md`](EXISTING_KC_MAPPING.md) for per-KC details and the full 61-KC classification.

## 6. Assessment content coverage

The curriculum defines 61 knowledge components. The validated question bank shipped through Day 8 contains 28 questions covering 8 KCs (`ARR`, `REC`, `STKQ`, `MEMO`, `DP`, `DIJK`, `GRAPH`, `HEAP`). Where no question exists yet for a KC, progress reports `no_evidence` / `not_started` rather than inventing mastery. The adaptive engine and progress API operate over the full 61-KC catalog, and new questions can be authored against any `concept_key` without changing the curriculum schema.

## 7. First-release boundaries and deferred topics

The first release covers all 13 modules at Fundamentals plus the selected Interview Ready extensions listed above. The schema and catalog are designed to be extended with further KCs and edges without schema changes. The following advanced topics are deliberately deferred from the first release:

- Segment trees and Fenwick trees (binary indexed trees)
- Heavy-light decomposition
- Network flow (maximum flow / minimum cut)
- Advanced computational geometry (convex hull, sweeping-line geometry)
- Suffix arrays, suffix automata and advanced string matching
- Persistent data structures
- Advanced number theory, FFT/NTT and convex hull trick
- System design and concurrency topics outside DSA

## 8. How to extend the curriculum

1. Add the KC to the appropriate subtopic in `backend/app/curriculum/dsa_curriculum.py` with a new stable uppercase key, description, objectives, difficulty, minutes and target depths.
2. Add explicit hard/soft prerequisite edges in `backend/app/curriculum/dsa_prerequisites.py` with a rationale. Do not chain every concept to the next one in order; add an edge only when the dependency is genuinely educational.
3. For a new module or hierarchy node, update the module/topic/subtopic definitions. The validator enforces stable key formats, unique keys, non-empty hierarchy nodes, valid scopes/depths, non-empty unique objectives, known edge endpoints, unique edge pairs and acyclicity.
4. Run `backend/.venv/bin/pytest -q backend/tests/test_curriculum_catalog.py`. The seed is idempotent and will insert/update new rows on the next startup; existing learner mastery and legacy KC rows are preserved.

## 9. Related documents

- [`dsa_curriculum.json`](dsa_curriculum.json) — machine-readable catalog, prerequisites, mapping and change classification.
- [`EXISTING_KC_MAPPING.md`](EXISTING_KC_MAPPING.md) — existing 10-KC mapping report and full REUSE/EXPAND/ADD table.
- [`PREREQUISITE_GRAPH.md`](PREREQUISITE_GRAPH.md) — prerequisite graph summary and full edge list.
- [`DATABASE_AND_MIGRATIONS.md`](DATABASE_AND_MIGRATIONS.md) — persistence schema, startup migrations and Alembic revision.
- [`CURRICULUM_API.md`](CURRICULUM_API.md) — the six curriculum API endpoints and response contracts.
- [`ADAPTIVE_INTEGRATION.md`](ADAPTIVE_INTEGRATION.md) — adaptive eligibility, prioritisation and roadmap integration.
- [`DAY9_IMPLEMENTATION_REPORT.md`](DAY9_IMPLEMENTATION_REPORT.md) — implementation report, test results and known limitations.
- [`../architecture/CONTENT_SCHEMAS.md`](../architecture/CONTENT_SCHEMAS.md) and [`../architecture/OVERVIEW.md`](../architecture/OVERVIEW.md) — architecture context.
