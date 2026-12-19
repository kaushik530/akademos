# Adaptive Engine and Curriculum Integration

The Day 9 adaptive engine combines the canonical curriculum with the learner's existing BKT mastery evidence. It adds no mastery model, changes no BKT parameters, and never writes mastery. All recommendation logic is pure Python in `backend/app/curriculum/adaptive.py`; the service layer (`backend/app/services/curriculum_service.py`) supplies the catalog and read-only `bkt_state` evidence.

## 1. Single source of mastery

- BKT remains the only mastery model (`app/algorithms/bkt.py` is unchanged; parameters, updates and traces are unchanged).
- Evidence is read from `bkt_state`, keyed by `kc_id == concept_key` for the authenticated learner.
- Mastery labels come from the existing `classify_kc_label` function (`app/algorithms/labels.py`), preserving the Day 1 negative-evidence rule and thresholds.
- `Concept.mastery` on canonical rows is never used by the curriculum APIs and is never written by the legacy grading path (`submit_assessment` filters `is_canonical.is_(False)`). No second mastery system or shadow progress table is introduced.
- Target proficiency depths (`fundamentals_depth`, `interview_ready_depth`) are instructional targets on the L1–L5 framework. They are independent of mastery labels and never imply mastery.

### Label and status mapping

For each in-scope KC, the engine normalizes evidence as `(p_known, total_answers, correct_answers, wrong_answers)`:

| Condition | `mastery_label` | `mastery_status` |
|---|---|---|
| `total_answers <= 0` (missing state or zero answers) | `no_evidence` | `not_started` |
| Label is `looks_solid` | `looks_solid` | `mastered` |
| Label is `needs_practice` | `needs_practice` | `weak` |
| Any other evidence-backed label (for example `unclear`) | that label | `learning` |

Evidence for KC keys outside the resolved scope is ignored, so out-of-scope interview extensions never pollute a Fundamentals plan.

## 2. Eligibility rules

Prerequisite eligibility depends only on **hard** edges:

- `hard_prerequisites_met = all(hard prerequisites are mastered)`.
- `soft_prerequisites_met = all(soft prerequisites are mastered)` — informational only; a missing soft prerequisite never locks a concept.
- `locked = (not hard_prerequisites_met) and mastery_status != "mastered"`.
- `eligible = hard_prerequisites_met and mastery_status != "mastered"`.

Consequences:

- A fresh learner has four eligible roots: `BIGO`, `REC`, `FOUND_MEMORY`, and `ARR`; every other KC stays locked until its hard prerequisites show `looks_solid` mastery.
- Multiple hard prerequisites must all be mastered (for example `DIJK` requires both `GRAPH` and `HEAP`).
- A weak or already-attempted KC with unmet hard prerequisites stays locked and is not recommended; it can still appear in `weak_concepts` because that list reports all weak evidence in scope, not eligibility.
- A weak eligible KC stays eligible and can be selected for practice.
- Mastered KCs are never eligible and never selected as next.
- A student who has mastered a concept (even via evidence) has it unlocked for dependents; the engine never auto-marks mastery for unattempted concepts.

## 3. Next-concept priority

Eligible KCs are ranked in three tiers:

| Tier | Condition | Sort inside tier | Reason code / label |
|---:|---|---|---|
| 0 | `mastery_status == "weak"` (needs practice and hard prerequisites met) | lower internal `p_known` first, then `order_index` | `weak_mastery_ready` — "Needs practice and its hard prerequisites are ready." |
| 1 | `mastery_status == "learning"` (attempted but not mastered, hard prerequisites met) | lower internal `p_known` first, then `order_index` | `in_progress_ready` — "Already started and its hard prerequisites are ready." |
| 2 | `mastery_status == "not_started"` and eligible | more in-scope hard dependents unlocked first, then `order_index` | `prerequisite_unlocked` — "Next hard-prerequisite-unlocked concept in your scope." |

The top-ranked candidate receives `is_next = true` and is also returned as `next_concept` with `module_name`, `reason`, `reason_label`, and `unlocks_count` (the number of in-scope hard dependents). All other candidates have `is_next = false` and `eligible` reflects eligibility. When no candidate exists (all mastered or all remaining locked), `next_concept` is `null`.

Fresh learner example: the four roots are eligible; `ARR` is recommended first because it has the most in-scope hard dependents (19 in Fundamentals, 20 in Interview Ready), not because of BKT probability. `BIGO`, `REC`, and `FOUND_MEMORY` remain eligible for future picks.

`p_known` is used only for ordering within attempted tiers and is never included in API payloads; `build_progress_payload` does not mutate its inputs.

## 4. Scope handling

### Curriculum APIs (`/api/curriculum/progress`)

Scope precedence is query override → saved `learner_preferences.desired_depth` → default `interview_ready`. Every response reports the resolved `scope` and `scope_source` (`query`, `preferences`, or `default`). Only modules, topics, subtopics, KCs and prerequisite flags for that scope are returned.

- **Fundamentals:** 57 KCs across all 13 modules, target depths L1–L3. Terminal interview-only extensions (`DIJK`, `DP`, `GRAPH_MST`, `TREE_LCA`) are absent and edges to them do not count as in-scope unlocks.
- **Interview Ready:** 61 KCs with deeper L3–L5 targets, including the four interview-only extensions.

### Legacy adaptive service integration

The legacy service module `backend/app/services/adaptive_service.py` is retained even though its router (`app.api.routes`) remains intentionally unmounted. Its relevant entry points were integrated with the canonical curriculum:

- `build_concepts` / `_student_concepts`: for DSA learners (`subject` in `dsa`, `data structures and algorithms`, or `data structures & algorithms`) with no uploaded resource topics, the canonical `Concept` rows for the learner's scope replace the former generic five-stage placeholder scaffold. No per-learner copies are created and canonical rows are never chained together. The scope is inferred from the legacy `Student.goal`: text containing `interview` selects `interview_ready`, otherwise `fundamentals`. Non-DSA subjects keep the generic scaffold, and uploaded-resource topic extraction continues to create learner-owned concept rows (without auto-chaining each topic to the previous one).
- `recompute_roadmap`: uses `_student_concepts`, orders canonical rows by `order_index`, uses canonical `estimated_minutes`, and resolves canonical prerequisites from the curriculum hard edges rather than legacy joins. Existing learner-owned concepts keep the legacy priority/blocking behaviour.
- `create_diagnostic`: draws its question concepts from `_student_concepts`, so a DSA learner sees canonical KCs instead of the placeholder scaffold; responses still use the legacy assessment schema.
- `submit_assessment`: grades only learner-owned (`is_canonical = false`) concepts, so the legacy diagnostic path can never mutate canonical `Concept.mastery` or `status`. A DSA learner's canonical rows remain byte-for-byte unchanged.
- `update_student_progress` / diagnostic/progress helpers: read canonical fallback rows without writing mastery or creating learner copies.

The legacy `backend/content/graph.json` (10 KCs / 9 edges) and the 28-question bank remain unchanged for the existing `/api/assessments` and `/api/diagnosis` flows and their regression tests.

## 5. Roadmap regeneration after assessment

For the curriculum APIs, progress is computed from current BKT state on every request, so no separate roadmap cache needs invalidation:

1. A learner submits an answer through `POST /api/assessments/submit`.
2. The existing assessment service grades it and updates `bkt_state`/`bkt_trace` with unchanged BKT logic.
3. The next `GET /api/curriculum/progress` request reads the updated state:
   - the answered KC's label/status may move to `learning`, `weak`, or `mastered`;
   - if it becomes `mastered`, hard dependents may become `eligible` and lose their `locked` flag;
   - `is_next`, `next_concept`, `has_next`, module statuses and summary counts are recomputed accordingly.

This is verified by `test_progress_uses_existing_bkt_state_and_regenerates_after_assessment` (API-level, using real assessment submission) and by unit tests that re-run `build_progress_payload` after mastering a root.

## 6. Read-only and payload guarantees

- `GET /api/curriculum/progress` performs no inserts/updates/deletes to learner or curriculum tables.
- Serialized progress objects contain only qualitative labels/statuses, evidence answer counts, prerequisite flags, target depth labels and curriculum metadata. Fields named `p_known`, `probability`, raw `mastery` floats, or legacy numeric mastery percentages are absent (asserted by tests).
- `build_progress_payload` normalizes and copies evidence; callers' input mappings are never mutated.
- Known content limitation: only 8 of the 61 canonical KCs have questions in the Day 8 bank, so the other KCs honestly remain `no_evidence` / `not_started` until questions are authored. The engine still serves and gates the full catalog.
