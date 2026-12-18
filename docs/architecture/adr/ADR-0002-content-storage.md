# ADR-0002: Version-Controlled Content for the MVP

- **Status:** Accepted for MVP
- **Decision:** Store the initial knowledge graph, question bank, reviewed lessons, and curated resource metadata as version-controlled content files. Persist learner-specific state in the database when learner workflows are implemented.

## Context
The content set is small and authored/reviewed by the project owner. A separate content database or vector search pipeline would add unnecessary infrastructure in the MVP.

## Consequences
- Validate content on load and in tests.
- Keep stable IDs and a single canonical source for each item.
- Do not scrape websites or copy copyrighted content into the repository.
- Record resource metadata and link externally; do not assume link availability or reuse rights without checking.
