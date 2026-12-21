# Akademos — Repository Instructions

## Project
Akademos is a learning-first adaptive DSA education platform. Its prerequisite knowledge graph, Bayesian Knowledge Tracing (BKT), assessments and diagnosis help learners decide what to study or practise next. It is not a code-execution platform or an automated job-readiness measure.

## Mandatory agent behavior
- Read and follow `docs/agent/CODING_AGENT_PRINCIPLES.md` at the start of every task in this repository.
- These principles govern all agent activity: interpreting requests, planning, tool and command use, file edits, tests, Git operations, and final reporting.
- Keep them active throughout the task; do not treat them as a one-time checklist.
- Also follow the relevant project requirements, architecture decisions, completion roadmap and scoped rules below.

## Source of truth
- Product definition and frozen scope: `docs/project/PRODUCT_BRIEF.md` and `docs/project/FROZEN_SCOPE.md`.
- Remaining milestones through project handoff: `docs/project/COMPLETION_ROADMAP.md`.
- Active task requirements: `docs/requirements/` (read the relevant day folder before coding).
- Architecture and decisions: `docs/architecture/`.
- BKT assumptions: `docs/research/BKT_ASSUMPTIONS.md`.
- Reusable workflows: `.agents/skills/`.
- Scoped coding rules: `.agents/rules/`.

If a task prompt conflicts with a durable architecture decision, identify the conflict and follow the latest explicit user decision. Do not silently reconcile incompatible requirements.

## Engineering rules
1. Inspect the repository, current branch, working-tree status, existing architecture, and test commands before editing.
2. Preserve existing work. Never run destructive Git commands, reset user changes, rewrite history, or switch branches unless the user explicitly requests it.
3. Make the smallest coherent change that satisfies the active requirements. Do not implement future-day features early.
4. Prefer existing dependencies, patterns, naming, and package manager. Add a dependency only when the requirement justifies it; explain the reason.
5. Keep domain logic independently testable. BKT, graph validation, diagnosis, and recommendation logic must not depend on FastAPI route handlers, database sessions, frontend code, or LLM providers.
6. Treat learner-facing mastery as labels, not raw probabilities. Raw probabilities are internal diagnostic evidence and may appear only in an explicitly designated inspector/debug view with the assumed-parameter caveat.
7. Never expose question answer keys through learner-facing API responses. Grade on the server.
8. Do not invent data, sources, peer reviews, test results, or completed work. Mark assumptions and unreviewed content honestly.
9. Add or update tests with behavior changes. Run focused tests first, then the relevant full suite and build checks.
10. Review the final diff for scope creep, accidental deletions, secrets, generated files, and unrelated refactors.

## Required work loop
**Explore → Plan → Implement → Verify → Report.**

Before substantial edits, produce a short plan listing the affected files and acceptance checks. Continue without asking for approval unless there is a destructive action, an unresolved requirement conflict, or a material security/data-loss risk.

A task is complete only when its acceptance criteria have been run and their actual results are reported. Never claim a test passed unless the command ran successfully.

## Git and safety
- Do not run `git reset`, `git clean`, force-push, or history-rewriting commands.
- Do not discard or overwrite pre-existing user changes.
- Do not commit unless the active task explicitly requests a commit or repository policy requires one.
- Never print, commit, or place secrets in source control. Use environment variables for secrets and local configuration.
- Do not add credentials, real learner personal data, or identifiable pilot data to fixtures or documentation.
