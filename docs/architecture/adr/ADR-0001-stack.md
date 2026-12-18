# ADR-0001: MVP Technology Stack

- **Status:** Partially superseded by ADR-0003 (Day 2 database is PostgreSQL 16, not SQLite)
- **Decision:** React + TypeScript + Vite frontend; Python + FastAPI backend; Pydantic validation; SQLAlchemy ORM; SQLite database; standard-library DFS for prerequisite graph cycle detection (no NetworkX dependency); pytest for backend tests; Uvicorn server.

> **Superseded decision (Day 2):** SQLite was the Day 1 default only. Day 2
> requires PostgreSQL 16 via Psycopg 3, authentication, and persisted assessment
> evidence. The original Day 1 decision and rationale are retained below rather
> than rewritten. See `ADR-0003-postgres-auth-assessment.md`.


## Context
The project is a time-constrained student MVP. It needs a deterministic Python engine and a simple persistence layer that can be developed locally with low setup cost.

## Consequences
- SQLite was the Day 1 database; keep SQLAlchemy configuration isolated so the
  Day 2 PostgreSQL move (and future database changes) remain explicit. The
  application no longer falls back to SQLite.
- Do not introduce a second Node/Express backend.
- Do not introduce MongoDB, Neo4j, Redis/Upstash, vector databases, or Docker solely for architectural fashion.
- Reconsider the stack only when a concrete implementation limitation is demonstrated and recorded in a new ADR.
