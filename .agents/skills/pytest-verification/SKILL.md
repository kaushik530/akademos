---
name: pytest-verification
description: Designs and runs focused pytest checks for Akademos backend logic, JSON content loaders, graph constraints, BKT mathematics, and FastAPI startup. Use when adding behavior or verifying a milestone; do not use as a substitute for implementing missing behavior.
---

# Pytest Verification Skill

## Workflow
1. Read the active requirement and acceptance criteria before writing tests.
2. Convert each acceptance criterion into at least one deterministic test where practical.
3. Test public behavior through the real function/loader/API boundary. Do not mock away the algorithm being tested.
4. Use `tmp_path`, temporary SQLite databases, or isolated fixtures for file/database tests. Never depend on a developer's persistent database.
5. Cover successful behavior, boundary values, malformed inputs, and explicit failure cases.
6. Run the smallest relevant test file while iterating.
7. Run the full backend test suite after the implementation stabilizes.
8. Capture exact commands, pass/fail status, and any skipped tests in the completion report.

## Test integrity
- Never weaken expected values simply to make a failing implementation pass.
- Never remove a failing test without explaining why its requirement changed.
- Do not report a command as passed unless its exit status is successful.
- Distinguish unit tests, smoke tests, synthetic simulations, and real-user evaluation. They support different claims.
