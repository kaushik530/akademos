# Akademos — Repository Overview

Akademos is a Data Structures and Algorithms (DSA) concept-gap diagnosis prototype for CS students.

## Where Instructions, Documentation, and Decisions Live

| Path | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Concise, always-on repository instructions, engineering rules, and safety constraints. |
| `.agents/rules/` | Scoped coding rules loaded by glob pattern ([`backend-python.md`](.agents/rules/backend-python.md), [`content-and-assessment.md`](.agents/rules/content-and-assessment.md)). |
| `.agents/skills/` | Focused, single-purpose multi-step workflows (`fastapi-sqlite-foundation`, `prerequisite-graph-validation`, `bkt-learner-model`, `dsa-question-authoring`, `pytest-verification`). |
| `docs/project/` | Product definition ([`PRODUCT_BRIEF.md`](docs/project/PRODUCT_BRIEF.md)) and frozen 10-KC / 52-question / 20-day scope ([`FROZEN_SCOPE.md`](docs/project/FROZEN_SCOPE.md)). |
| `docs/requirements/` | Milestone-specific requirements, acceptance criteria, and out-of-scope lists ([`day-01/`](docs/requirements/day-01/requirements.md), [`day-02/`](docs/requirements/day-02/requirements.md)). |
| `docs/architecture/` | System overview ([`docs/architecture/OVERVIEW.md`](docs/architecture/OVERVIEW.md)), JSON content schemas ([`CONTENT_SCHEMAS.md`](docs/architecture/CONTENT_SCHEMAS.md)), and Architecture Decision Records (`adr/`, including [`ADR-0003`](docs/architecture/adr/ADR-0003-postgres-auth-assessment.md) for Day 2 PostgreSQL/auth/assessment decisions). |
| `docs/research/` | Research question ([`RESEARCH_QUESTION.md`](docs/research/RESEARCH_QUESTION.md)) and assumed BKT parameters ([`BKT_ASSUMPTIONS.md`](docs/research/BKT_ASSUMPTIONS.md)). |
| `docs/development/` | Dated session progress log ([`DAILY_LOG.md`](docs/development/DAILY_LOG.md)). |
| `docs/agent/` | Explanation of the Antigravity rules/skills/docs convention ([`AGENT_SETUP_CONVENTIONS.md`](docs/agent/AGENT_SETUP_CONVENTIONS.md)). |

## Actual Codebase Layout

```text
akademos/
├── AGENTS.md
├── OVERVIEW.md
├── README.md
├── .agents/
│   ├── rules/
│   └── skills/
├── docs/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, /health, startup table creation
│   │   ├── config.py                # Environment-backed settings (PostgreSQL URL, JWT config)
│   │   ├── database.py              # PostgreSQL engine, Base/SessionLocal, get_db, init_db
│   │   ├── algorithms/
│   │   │   ├── bkt.py               # Pure BKT parameters & posterior-then-learn update
│   │   │   ├── labels.py            # Pure qualitative learner mastery label mapping
│   │   │   ├── graph.py             # Pre-existing BFS utility
│   │   │   └── irt.py               # Pre-existing utility
│   │   ├── content/
│   │   │   ├── graph.py             # Graph JSON loader, Pydantic schema, stdlib DFS cycle validator
│   │   │   └── questions.py         # Question JSON loader & schema validator
│   │   ├── api/                     # Auth, assessment, and pre-existing routes
│   │   ├── models/                  # Users, responses, BKT state/trace, and pre-existing models
│   │   ├── schemas/                 # Pydantic request/response schemas incl. public assessment shapes
│   │   ├── roadmap/                 # Pre-existing helper (preserved; not part of Day 2 workflows)
│   │   └── services/                # Auth, assessment/BKT, and pre-existing services
│   ├── content/
│   │   ├── graph.json               # Canonical 10-KC, 9-edge DSA prerequisite graph
│   │   └── questions/
│   │       ├── recursion.json       # 5 REC items (2 diagnostic, 1 guided, 2 reassess)
│   │       ├── memoization.json     # 5 MEMO items (2 diagnostic, 1 guided, 2 reassess)
│   │       ├── arrays.json          # 5 ARR items (2 diagnostic, 1 guided, 2 reassess)
│   │       └── stack_queue.json     # 5 STKQ items (2 diagnostic, 1 guided, 2 reassess)
│   └── tests/                       # Day 1 unit + Day 2 PostgreSQL integration tests
└── frontend/                        # Existing React + TypeScript + Vite app (untouched on Day 1/2)
```
