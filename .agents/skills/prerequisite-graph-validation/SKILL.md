---
name: prerequisite-graph-validation
description: Creates, loads, and validates the Akademos DSA prerequisite graph, including stable KC IDs, hard and soft prerequisite edges, and directed-cycle detection. Use for graph JSON, graph loaders, and graph validation tests; do not use for BKT parameter updates.
---

# Prerequisite Graph Validation Skill

## Workflow
1. Read `docs/requirements/day-01/requirements.md` and `docs/architecture/CONTENT_SCHEMAS.md` before editing graph content.
2. Treat `A -> B` as “A is a prerequisite of B”. Keep edge direction consistent everywhere.
3. Preserve the exact approved Day 1 KC IDs and edge list. Do not invent edges to make the graph look more complete.
4. Give each KC a stable ID, name, concept/area, author-estimated difficulty, estimated minutes, and measurable learning objective.
5. Give each edge a type (`hard` or `soft`), rationale, source, and review state. Team-authored relationships must be labelled as author decisions and pending external review, not externally validated facts.
6. Validate duplicate/missing IDs, unknown endpoints, unsupported edge types, self-edges, duplicate edges, and cycles.
7. Reject a cycle across the prerequisite graph with a useful error that identifies the offending path or edge where practical.
8. Test the valid graph and deliberately invalid fixtures using the real loader/validator.

## Guardrails
- Do not infer a prerequisite edge solely because two concepts are related.
- Do not propagate mastery through graph edges.
- Keep graph confidence/review metadata separate from learner BKT state.
- If the repository already has a graph representation, map the agreed JSON schema onto it rather than maintaining two competing sources of truth.
