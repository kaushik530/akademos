---
trigger: glob
globs: "backend/**/*.py, backend/pyproject.toml, backend/requirements*.txt"
description: "Use when editing Python backend modules, FastAPI setup, SQLAlchemy configuration, or Python dependencies."
---

# Python Backend Rules

- Follow the Python version and dependency manager already declared by the repository. Do not create a second dependency manifest or lockfile.
- Keep modules small and single-purpose. Add type hints to public functions and use explicit names.
- Put configuration in one settings/configuration module; do not scatter database URLs or BKT constants.
- Keep BKT and graph-domain functions pure where practical. They must not import FastAPI, SQLAlchemy sessions, frontend code, or LLM clients.
- Raise clear, typed/domain-appropriate errors for invalid input. Do not silently coerce malformed content.
- Keep database session lifecycle and application startup wiring outside the domain algorithms.
- Write pytest tests for normal cases, boundaries, and invalid inputs. Prefer real functions and temporary test resources over mocks that bypass the behavior under test.
- Do not introduce async code unless the existing application or actual I/O requirement calls for it.
