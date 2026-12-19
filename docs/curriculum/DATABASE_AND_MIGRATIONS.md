# Database Changes, Seeding and Migrations

This document describes the Day 9 persistence layer for the canonical DSA curriculum: the additive schema changes, the reviewed Alembic revision, the idempotent startup path, and the data-safety guarantees for existing learner state.

## 1. Sources of truth

| Concern | Source |
|---|---|
| Curriculum catalog and prerequisite edges (validated definitions) | `backend/app/curriculum/dsa_curriculum.py`, `backend/app/curriculum/dsa_prerequisites.py` |
| Validation, graph checks and change classification | `backend/app/curriculum/curriculum_validator.py` |
| Seed / upsert logic | `backend/app/curriculum/curriculum_seed.py` |
| Additive startup migration | `backend/app/migrations.py` |
| ORM models | `backend/app/models/concept.py`, `backend/app/models/curriculum.py` |
| Deployment migration | `backend/alembic/versions/20261218_day09_curriculum.py` |
| Read APIs over persisted rows | `backend/app/services/curriculum_service.py` |

The Python catalog is validated in memory and seeded into PostgreSQL. The curriculum APIs load the persisted rows, reconstruct the catalog, and re-run the same validator before serving responses, so the database cannot drift into an invalid state unnoticed.

## 2. New tables

Four tables store the module → topic → subtopic hierarchy and typed prerequisite edges. They are created by both `Base.metadata.create_all` (startup path) and the Alembic revision.

### `curriculum_modules`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | `BIGINT` | Primary key |
| `key` | `VARCHAR(80)` | Not null, unique (`curriculum_modules_key_key`), indexed |
| `name` | `VARCHAR(255)` | Not null |
| `description` | `TEXT` | Not null |
| `order_index` | `INTEGER` | Not null |
| `domain` | `VARCHAR(80)` | Not null, default `dsa` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Not null, server default `now()` |

### `curriculum_topics`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | `BIGINT` | Primary key |
| `key` | `VARCHAR(80)` | Not null, unique (`curriculum_topics_key_key`), indexed |
| `name`, `description`, `order_index` | — | Not null |
| `module_key` | `VARCHAR(80)` | Not null, FK → `curriculum_modules.key` (`ON DELETE CASCADE`), indexed |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Not null |

### `curriculum_subtopics`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | `BIGINT` | Primary key |
| `key` | `VARCHAR(80)` | Not null, unique (`curriculum_subtopics_key_key`), indexed |
| `name`, `description`, `order_index` | — | Not null |
| `module_key` | `VARCHAR(80)` | Not null, indexed (denormalised module reference) |
| `topic_key` | `VARCHAR(80)` | Not null, FK → `curriculum_topics.key` (`ON DELETE CASCADE`), indexed |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Not null |

### `curriculum_prerequisites`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | `BIGINT` | Primary key |
| `from_concept_key` | `VARCHAR(64)` | Not null, indexed (prerequisite) |
| `to_concept_key` | `VARCHAR(64)` | Not null, indexed (dependent) |
| `edge_type` | `VARCHAR(8)` | Not null; check `edge_type IN ('hard', 'soft')` |
| `rationale` | `TEXT` | Not null |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Not null |

Additional constraints:

- Unique `(from_concept_key, to_concept_key)` (`curriculum_prerequisites_pair_key`).
- Check `from_concept_key <> to_concept_key` (`ck_curriculum_prerequisites_no_self_edge`).
- Check `edge_type IN ('hard', 'soft')` (`ck_curriculum_prerequisites_edge_type`).

The validator also enforces that edge endpoints exist in the catalog, that the graph is acyclic, and that no duplicate pair exists. Acyclicity is not expressible as a simple table check, so it is validated before every seed and on every catalog load from the database.

## 3. Additive changes to the existing `concepts` table

The Knowledge Components themselves live in the existing `concepts` table. Canonical catalog rows are marked with `is_canonical = true`; their `student_id` is normally `NULL`. Legacy learner-scoped rows are untouched except that an existing row whose `concept_key` matches a canonical KC is promoted in place (see §5).

| Column | Type | Nullable / default | Purpose |
|---|---|---|---|
| `is_canonical` | `BOOLEAN` | Not null, default `false` | Marks the canonical catalog row (or an adopted legacy row) |
| `module_key` | `VARCHAR(80)` | Nullable | Owning module key |
| `topic_key` | `VARCHAR(80)` | Nullable | Owning topic key |
| `subtopic_key` | `VARCHAR(80)` | Nullable | Owning subtopic key |
| `domain` | `VARCHAR(80)` | Nullable | `dsa` for canonical KCs |
| `objectives` | `JSONB` | Nullable | Ordered list of learning objectives |
| `estimated_minutes` | `INTEGER` | Nullable | Estimated study time |
| `fundamentals_depth` | `INTEGER` | Nullable | L1–L3 target depth or `NULL` |
| `interview_ready_depth` | `INTEGER` | Nullable | L3–L5 target depth or `NULL` |
| `scopes` | `JSONB` | Nullable | Scope list computed from target depths |
| `order_index` | `INTEGER` | Nullable | Global curriculum order (valid topological order) |

New indexes: `ix_concepts_module_key`, `ix_concepts_topic_key`, `ix_concepts_subtopic_key`, and `ix_concepts_canonical_order (is_canonical, order_index)`.

Existing columns (`id`, `student_id`, `concept_key`, `name`, `mastery`, `status`, `difficulty`, `x`, `y`, `description`, timestamps) are unchanged in type and nullability. The legacy `concept_prerequisites` join table remains for legacy learner-owned concept graphs; canonical typed edges live in `curriculum_prerequisites`.

## 4. Alembic revision `20261218_day09_curriculum`

File: `backend/alembic/versions/20261218_day09_curriculum.py`

- **Revises:** `20261003_scope_concepts_to_learners`
- **Upgrade:** creates `curriculum_modules`, `curriculum_topics`, `curriculum_subtopics`, `curriculum_prerequisites` (with constraints and indexes), adds the 11 additive columns to `concepts`, and creates the four `concepts` indexes.
- **Downgrade:** drops the four `concepts` indexes, the 11 added columns, and the four curriculum tables in reverse dependency order. It does not touch any other table, row or learner data.

### Alembic environment fix

`backend/alembic/env.py` now:

1. Imports every model module (including `curriculum`, `response`, `bkt`, and `learner_preferences`) so `target_metadata` is complete.
2. Reads `DATABASE_URL` from the environment for online/offline migrations.
3. Pre-creates `alembic_version` with `version_num VARCHAR(64)` only when the table does not already exist. The pre-existing revision id `20261003_scope_concepts_to_learners` is 33 characters, which exceeds Alembic's default `VARCHAR(32)`; without this, a fresh `alembic upgrade head` failed before reaching Day 9. Existing version tables are left untouched.

### Verified migration cycle

Verified against a disposable fresh database (`akademos_alembic_check`) on the local PostgreSQL instance:

1. `alembic upgrade head` ran all four revisions and reached `20261218_day09_curriculum (head)`.
2. Confirmed the four `curriculum_*` tables and the `concepts` columns (`is_canonical`, `module_key`, `objectives`, `order_index`, …) exist.
3. `alembic downgrade -1` returned to `20261003_scope_concepts_to_learners` and removed the Day 9 tables, columns and indexes.
4. `alembic upgrade head` succeeded again on the downgraded database.
5. The disposable database was dropped afterwards.

The Alembic revision was also checked for a cycle-free chain (`down_revision` points at the Day 4 revision) by `test_startup_migration_helper_is_idempotent_and_alembic_head_includes_day9`.

## 5. Startup path and idempotent seeding

FastAPI's lifespan calls `app.database.init_db()`:

1. Import all ORM models so they register on `Base.metadata`.
2. `Base.metadata.create_all(bind=engine)` creates any missing tables.
3. `apply_startup_migrations(engine)` in `app/migrations.py` applies additive, idempotent DDL for databases created by earlier milestones:
   - Day 4 preferences updates (unchanged).
   - Day 9 `ALTER TABLE concepts ADD COLUMN ...` for each missing curriculum column and `CREATE INDEX IF NOT EXISTS` for the four indexes.
4. `ensure_curriculum_seeded(db)` loads the validated catalog, checks whether the full catalog is present (`curriculum_is_current`), and if not calls `seed_curriculum(db, catalog)`.

### Seeding behavior

- **Idempotent upsert.** Modules, topics, subtopics, canonical KCs and prerequisite edges are matched by stable natural keys (`key`, `concept_key`, `(from_concept_key, to_concept_key)`). Existing row IDs are preserved on re-seed; only changed metadata is written. Stale prerequisite edges absent from the catalog are removed. The seed commits atomically.
- **No learner-table writes.** Seeding never touches `users`, `learner_preferences`, `responses`, `bkt_state` or `bkt_trace`.
- **Legacy KC adoption.** If a pre-Day-9 database already has a legacy `Concept` row with the same `concept_key` (for example a learner-scoped `ARR` row), seeding reuses that row in place: it sets `is_canonical = true` and fills curriculum metadata while preserving the row `id`, `student_id`, `mastery`, `status`, `created_at` and any legacy relationships. No duplicate canonical row is created. Unrelated legacy concepts remain untouched. Because `Concept.concept_key` is globally unique, learner-owned concepts created later by the legacy resource path are namespaced (`learner-<id>-<slug>`) when their slug would collide with a canonical key.
- **Lazy safety net.** `load_catalog_from_db` also checks `curriculum_is_current` and seeds if canonical tables were wiped or the database was created directly (for example in tests that use `db_session` without the FastAPI lifespan).
- **Counts seeded:** 13 modules, 31 topics, 56 subtopics, 61 canonical KCs, 99 prerequisite edges. Legacy `backend/content/graph.json` is not modified; it remains the Day 1–8 assessment/diagnosis graph.

## 6. Read path and validation

`app.services.curriculum_service.load_catalog_from_db()` reconstructs the nested catalog from the persisted tables, converts rows into the same raw shape used by the in-memory definitions, and calls `validate_curriculum` again. Any missing canonical row, broken hierarchy, unknown edge endpoint, duplicate edge or cycle raises `CurriculumValidationError` instead of serving invalid data. Catalog endpoints and progress both read canonical rows from this validated catalog; progress joins read-only `bkt_state` evidence keyed by `kc_id == concept_key`.

## 7. Operational notes

- Local development/test setup can continue to rely on startup `init_db()`.
- Deployments can apply `alembic upgrade head` against a configured `DATABASE_URL`; the startup helper is designed to remain compatible if it runs afterward.
- `Base.metadata.create_all` never alters existing tables, which is why the additive helper exists alongside the Alembic revision.
- Never commit `backend/.env` or database credentials.
- Known limitation: the legacy `Concept.mastery`/`status` columns are still used by unmounted legacy service functions for legacy learner-owned rows; canonical curriculum mastery is read only from `bkt_state` in the curriculum APIs and never written to canonical rows by the legacy grading path.
