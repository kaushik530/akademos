# ADR-0001: MVP Technology Stack

- **Status:** Accepted for MVP
- **Decision:** React + TypeScript + Vite frontend; Python + FastAPI backend; Pydantic validation; SQLAlchemy ORM; SQLite database; standard-library DFS for prerequisite graph cycle detection (no NetworkX dependency); pytest for backend tests; Uvicorn server.

## Context
The project is a time-constrained student MVP. It needs a deterministic Python engine and a simple persistence layer that can be developed locally with low setup cost.

## Consequences
- SQLite is the MVP database; keep SQLAlchemy configuration isolated so a future database migration is possible.
- Do not introduce a second Node/Express backend.
- Do not introduce MongoDB, Neo4j, Redis/Upstash, vector databases, or Docker solely for architectural fashion.
- Reconsider the stack only when a concrete implementation limitation is demonstrated and recorded in a new ADR.
