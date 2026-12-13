# Akademos — Frozen Project Scope

## Current plan
- Full scope: 10 KCs and 52 questions.
- Target tasks: Dynamic Programming (coin change) and Dijkstra's Algorithm.
- Current development horizon: 20 days.
- Day 1: backend foundation, 10-KC graph, BKT and labels, first 10 question records for Recursion and Memoization, and their tests.

## Stack
- Frontend: React + TypeScript + Vite (existing frontend; no frontend changes on Day 1).
- Backend: Python + FastAPI.
- Validation: Pydantic where appropriate.
- ORM/database: SQLAlchemy + SQLite for the MVP.
- Graph processing: NetworkX where it adds value and fits the existing dependency setup.
- Testing: pytest.
- Server: Uvicorn.

## Deliberately excluded from the MVP
- MongoDB, Neo4j, Redis/Upstash, vector database, and a second Node/Express backend.
- Docker Compose unless a later concrete deployment need justifies it.
- Live LLM involvement in scoring, diagnosis, BKT, or recommendation ranking.
- Uploading arbitrary learner material and building a graph from uploads.
- Executing learner-submitted code.
- Other subject domains.

## Scope control
Do not implement future milestone features early. Day 1 does not include authentication, learner progress persistence, assessment endpoints, diagnosis sessions, recommendation scheduling, resource events, or frontend integration.
