# Curriculum API

All six curriculum endpoints live under `/api/curriculum`, are mounted from `backend/app/api/curriculum.py`, validate responses with `backend/app/schemas/curriculum.py`, and require the same JWT bearer authentication as the rest of the active API (`Authorization: Bearer <access_token>`). The learner is always resolved from the verified JWT `sub`; the legacy `X-Student-ID` header is not accepted.

Shared conventions:

- **`scope` query parameter (optional on every endpoint):** `fundamentals` or `interview_ready`. Any other value is rejected with HTTP `422`.
- **Catalog endpoints (1–5)** return the same data for every authenticated learner, do not read learner progress, and perform no learner-state writes. If the database catalog is missing or incomplete, the service idempotently seeds it before reading; that write only touches canonical curriculum rows.
- **Unknown identifiers:** unknown module ids, unknown concept keys, or a concept/module that has no content in the requested scope return HTTP `404` with a descriptive `detail`.
- **Raw mastery probabilities are never returned** by any curriculum endpoint.

## Endpoint summary

| Method & path | Purpose | Auth | Notable errors |
|---|---|---|---|
| `GET /api/curriculum` | Curriculum overview, scopes, proficiency framework and module summaries | JWT | `401`, `422` invalid scope |
| `GET /api/curriculum/modules` | Module summaries with counts/minutes | JWT | `401`, `422` |
| `GET /api/curriculum/modules/{module_id}` | One module's full hierarchy with objectives and prerequisites | JWT | `401`, `404`, `422` |
| `GET /api/curriculum/concepts/{concept_key}` | One KC with metadata, objectives, prerequisites and dependents | JWT | `401`, `404`, `422` |
| `GET /api/curriculum/graph` | Nodes and typed prerequisite edges | JWT | `401`, `422` |
| `GET /api/curriculum/progress` | Canonical catalog combined with the learner's existing BKT evidence for a scope | JWT | `401`, `422` |

An optional `scope` query filter is supported on all six:

- `fundamentals` — 13 modules, 30 topics, 53 subtopics, 57 KCs, 90 in-scope edges, 1,765 estimated minutes.
- `interview_ready` — 13 modules, 31 topics, 56 subtopics, 61 KCs, 99 edges, 1,935 estimated minutes.
- omitted — full catalog (identical counts to `interview_ready`, with `scope: null` on overview/modules/module/concept/graph).

## 1. `GET /api/curriculum`

Returns `CurriculumOverviewResponse`:

- `curriculum_key` (`dsa`), `version` (`day9-v1`), `title`, `description`.
- `scope`: resolved query value or `null`.
- `module_count`, `topic_count`, `subtopic_count`, `concept_count`, `edge_count` (for the selected scope; all edges counted only when both endpoints are in scope).
- `scopes`: both scope definitions (`key`, `name`, `audience`, `description`, `concept_count`).
- `proficiency_levels`: the five-level framework (`level`, `key`, `name`, `description`): L1 Recognise, L2 Understand, L3 Implement, L4 Apply, L5 Optimise.
- `modules`: `ModuleSummaryResponse` list in curriculum order. Each item contains `key`, `name`, `description`, `order_index`, `topic_count`, `subtopic_count`, `concept_count`, `fundamentals_concept_count`, `interview_ready_concept_count`, `estimated_minutes` (for selected scope), and `scopes`.
- Modules with no concepts in the requested scope are omitted; all 13 modules have Fundamentals KCs so both scopes return 13 modules.

## 2. `GET /api/curriculum/modules`

Returns `ModuleListResponse`:

- `curriculum_key`, `version`, `scope`.
- `module_count`, `concept_count`.
- `modules`: same `ModuleSummaryResponse` items as the overview.

## 3. `GET /api/curriculum/modules/{module_id}`

Returns `ModuleDetailResponse` for the module key (for example `arrays-and-strings`):

- Module metadata: `key`, `name`, `description`, `order_index`, `domain` (`dsa`), `topic_count`, `subtopic_count`, `concept_count`, `estimated_minutes`, `scopes`.
- `topics`: ordered `TopicCatalogResponse` entries with `key`, `name`, `description`, `order_index`, and `subtopics`.
- Each subtopic has `key`, `name`, `description`, `order_index`, and `concepts`.
- Each concept (`ConceptCatalogItemResponse`) contains `key`, `name`, `description`, `objectives`, `domain`, `difficulty`, `estimated_minutes`, `fundamentals_depth`, `interview_ready_depth`, `fundamentals_target_label`, `interview_ready_target_label`, `scopes`, `module_key`, `topic_key`, `subtopic_key`, `order_index`, and `prerequisites` (incoming edges: `prerequisite_key`, `name`, `edge_type`, `rationale`, `module_key`, `module_name`, `order_index`).

When `scope` is supplied, concepts outside that scope are omitted, empty subtopics/topics are omitted, and counts/minutes reflect the filtered hierarchy. If the module key is unknown or has no concepts in the requested scope, the endpoint returns `404`.

## 4. `GET /api/curriculum/concepts/{concept_key}`

Returns `ConceptDetailResponse` for an exact, case-sensitive stable KC key (for example `ARR`):

- `key`, `name`, `description`, `objectives`, `domain`, `difficulty`, `estimated_minutes`.
- `fundamentals_depth`, `interview_ready_depth`, `fundamentals_target_label` (`"L3 Implement"` or `null`), `interview_ready_target_label`, `scopes`.
- Hierarchy context: `module_key`, `module_name`, `topic_key`, `topic_name`, `subtopic_key`, `subtopic_name`, `order_index`.
- `prerequisites`: incoming edge list with `prerequisite_key`, `name`, `edge_type` (`hard`/`soft`), `rationale`, `module_key`, `module_name`, `order_index` (hard edges first, then curriculum order).
- `dependents`: outgoing edge list with `concept_key`, `name`, `edge_type`, `rationale`, `module_key`, `module_name`, `order_index`.

Unknown keys and KCs outside a supplied scope return `404`. Target-depth labels are instructional; they are not mastery values.

## 5. `GET /api/curriculum/graph`

Returns `CurriculumGraphResponse`:

- `curriculum_key`, `version`, `scope`, `node_count`, `edge_count`.
- `nodes`: each includes `key`, `name`, `description`, `module_key`, `module_name`, `topic_key`, `subtopic_key`, `difficulty`, `estimated_minutes`, `scopes`, `fundamentals_depth`, `interview_ready_depth`, `order_index`.
- `edges`: each includes `from_key`, `to_key`, `edge_type` (`hard` or `soft`), `rationale`.

When `scope` is supplied, only nodes in scope are included and only edges whose two endpoints are both in scope are returned. Unfiltered graph: 61 nodes / 99 edges; Fundamentals: 57 nodes / 90 edges; Interview Ready: 61 nodes / 99 edges. Nodes are ordered by `order_index`, which is a valid topological order.

## 6. `GET /api/curriculum/progress`

Returns `CurriculumProgressResponse` for the authenticated learner. Read-only: it never writes responses, BKT state, preferences or curriculum rows.

### Scope resolution

| Precedence | Condition | `scope` | `scope_source` |
|---:|---|---|---|
| 1 | `scope` query parameter supplied | that scope | `query` |
| 2 | Saved `learner_preferences.desired_depth` is a valid scope | saved scope | `preferences` |
| 3 | No saved preference | `interview_ready` | `default` |

### Response fields

- `curriculum_key`, `curriculum_version`, `scope`, `scope_source`.
- `summary`: `total_concepts`, `mastered_count`, `learning_count`, `weak_count`, `not_started_count`, `locked_count`, `started_count`, `eligible_count`.
- `next_concept`: `NextConceptResponse` or `null` when no concept is eligible.
- `weak_concepts`: all weak concepts in scope in curriculum order (`key`, `name`, `module_key`, `target_depth`, `target_depth_label`, `mastery_label`, `evidence_count`).
- `modules`: only modules with in-scope concepts, each with:
  - `key`, `name`, `description`, `order_index`.
  - `summary`: same counters for the module.
  - `status`: `not_started` | `in_progress` | `completed` | `locked`. (`completed` when all module KCs are mastered; `locked` when all are locked; `in_progress` when any evidence exists; otherwise `not_started`.)
  - `has_next`: `true` for the module containing `next_concept`.
  - `topics` → `subtopics` → `concepts`, preserving only in-scope concepts and omitting empty branches.
- Each concept (`ConceptProgressResponse`):
  - Catalog metadata: `key`, `name`, `description`, `objectives`, `domain`, `difficulty`, `estimated_minutes`, `fundamentals_depth`, `interview_ready_depth`, `scopes`, `module_key`, `topic_key`, `subtopic_key`, `order_index`.
  - Scope target: `target_depth`, `target_depth_label` (for the resolved scope).
  - Evidence-derived status: `mastery_label`, `mastery_status`, `evidence_count`, `correct_answers`, `wrong_answers`.
  - Prerequisites: `prerequisites` (each with `prerequisite_key`, `name`, `module_key`, `edge_type`, `rationale`, `mastered`), `hard_prerequisites_met`, `soft_prerequisites_met`.
  - Eligibility: `locked`, `eligible`, `is_next`.
- `next_concept` extends the same concept fields with `module_name`, `reason` (`weak_mastery_ready` | `in_progress_ready` | `prerequisite_unlocked`), `reason_label`, and `unlocks_count` (number of in-scope hard dependents).

### Mastery labels and statuses

Mastery is derived exclusively from the learner's existing `bkt_state` rows; there is no second mastery store.

| Evidence | `mastery_label` | `mastery_status` |
|---|---|---|
| No recorded BKT state / zero answers | `no_evidence` | `not_started` |
| Existing label `looks_solid` | `looks_solid` | `mastered` |
| Existing label `needs_practice` | `needs_practice` | `weak` |
| Any other answer-backed label (for example `unclear`) | unchanged label | `learning` |

Labels are produced by the unchanged Day 1 `app.algorithms.labels.classify_kc_label` function against the learner's persisted BKT state. The API exposes counts (`evidence_count`, `correct_answers`, `wrong_answers`) and qualitative labels only. Raw `p_known` probabilities are used internally for ranking and are never serialized.

### Eligibility and selection

- `locked = (not hard_prerequisites_met) and mastery_status != "mastered"`.
- `eligible = hard_prerequisites_met and mastery_status != "mastered"`.
- Soft edges are shown in the prerequisite list and set `soft_prerequisites_met`, but never gate eligibility.
- The chosen `next_concept` has `is_next = true`; see [ADAPTIVE_INTEGRATION.md](ADAPTIVE_INTEGRATION.md) for the priority tiers.

## Error behavior

| Status | When |
|---|---|
| `401` | Missing, malformed, invalid, expired or tampered token (including requests that only send `X-Student-ID`) |
| `404` | Unknown module/concept key, or requested module/concept has no content in the requested scope |
| `422` | Invalid `scope` value or other request validation error (for example `scope=advanced`) |

Catalog endpoints are covered by `backend/tests/test_curriculum_api.py` for auth, error codes, cross-learner identity, scope filtering, graph edges, progress defaults/overrides, BKT-driven updates after assessment, weak prioritisation, locked prerequisites, and absence of raw probabilities or legacy numeric mastery fields.
