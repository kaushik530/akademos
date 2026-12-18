---
name: fastapi-sqlite-foundation
description: Sets up or reviews a small Python FastAPI backend with SQLAlchemy and SQLite, application configuration, database session wiring, and startup smoke tests. Use for backend foundation tasks; do not use for frontend-only work or diagnosis algorithm design.
---

# FastAPI and SQLite Foundation Skill

## Workflow
1. Inspect the existing backend tree, Python version, dependency manager, app entry point, configuration, database wiring, and current tests.
2. Reuse existing structures. Do not replace a working backend skeleton merely to match a preferred folder tree.
3. If no backend exists, create the smallest structure needed for the active requirement. Keep app startup, settings, database setup, and domain logic in separate modules.
4. Read the configured database URL from one settings source. Use SQLite as the Day 1 default and make the path configurable without committing developer-specific paths.
5. Configure SQLite connection options only where needed by the actual app/test runtime.
6. Keep SQLAlchemy engine/session creation separate from route handlers. Do not add learner tables, authentication, or response persistence unless explicitly in scope.
7. Add or preserve a minimal FastAPI application and a health check only if needed to prove import/startup.

## Testing
- Ensure tests use a temporary database or isolated in-memory database. They must not write to a developer's normal local database.
- Test application import and a lightweight health endpoint if one is added.
- Run focused tests, then the full backend test suite.
- Report the exact commands and results.

## Guardrails
- Do not add Docker, PostgreSQL, Redis, Neo4j, migrations, or authentication for Day 1.
- Do not add duplicate package manifests or switch package managers.
- Do not put BKT, graph, or question validation logic inside FastAPI route files.
