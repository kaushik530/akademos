# ADR-0004: Learner Preferences as Self-Reported Onboarding Inputs

- **Status:** Accepted for Day 4; amended by the Day 4 redesign below
- **Date:** 2026-12-14
- **Related:** ADR-0003 (PostgreSQL persistence and authentication)

## Context

Day 4 needs persistent onboarding data. This information is self-reported. It is
not assessment evidence and must not be allowed to influence Bayesian Knowledge
Tracing (BKT) probabilities, mastery labels or recommendations before those
engines are designed.

The existing authenticated `users` table and JWT dependency are the only learner
identity system. The legacy `X-Student-ID` router and legacy onboarding endpoint
remain unmounted.

## Decisions (original)

### Storage

- Add a separate `learner_preferences` table with a `user_id` foreign key to
  `users` and a unique `user_id` constraint (one record per learner).
- Use PostgreSQL `JSONB` for ordered list columns, with check constraints for
  array shape and length. Scalar canonical values and the 10–480 minute range
  are enforced by PostgreSQL check constraints in addition to Pydantic
  validation.
- Create the table through the existing FastAPI startup
  `Base.metadata.create_all` mechanism (ADR-0003). Do not add an Alembic revision
  or drop/alter existing tables for this milestone.

### Ownership and API

- `GET /api/onboarding` and `PUT /api/onboarding` require the shared
  `get_current_user` dependency. The learner is derived only from the verified
  JWT `sub` claim.
- Request schemas use `extra="forbid"`; a body containing `user_id` or any
  unknown field returns HTTP 422 rather than being silently ignored.
- `GET` returns `200 {"completed": false, "preferences": null}` when the learner
  has not saved onboarding. A saved record returns `completed: true`. `PUT`
  returns the same envelope after an upsert.
- The upsert selects by `user_id` and updates the existing row. The unique
  constraint remains the authority under concurrent first saves.

### Learner-model separation

- The onboarding model, service and router do not import BKT, label, grading or
  assessment-response code.
- Future engines may read these preferences, but Day 4 does not implement those
  engines or pass preferences into BKT.

## Amendment: Day 4 onboarding redesign (2026-12-14)

The original field set (subject selection, primary/additional goals, global
current proficiency, desired depth) is superseded as follows.

### Curriculum scope replaces goals and proficiency

- Primary goal, additional goals and current proficiency are removed from the
  active API and UI. They provide little reliable signal: the supported goals
  were only the two target KCs, and one global proficiency label cannot
  represent per-KC knowledge. Assessment evidence establishes knowledge.
- The user-facing **Learning Track / Curriculum Scope** determines curriculum
  scope. The database column retains the name `desired_depth` temporarily;
  its semantics are scope, not pure depth.
  - `fundamentals` — the 8 foundational KCs.
  - `interview_ready` — all 10 KCs, including DP and DIJK.
  - `advanced` — deeper treatment of the same 10 KCs; **Coming soon**. The API
    rejects it while detailed advanced content is unavailable. The stored
    check constraint still permits the value for a future enablement.
- Interview-ready is selectable but must state that content coverage is in
  progress. Only ARR, REC, STKQ and MEMO have primary-KC questions today, so
  ten-KC completion is not yet measurable. Proposed completion rules are
  documented in `docs/requirements/day-04/requirements.md`; no completion
  engine is implemented.
- `subject = "dsa"` is a server-controlled value, never accepted from the
  request body. Other subjects may be shown disabled as Coming soon.

### Target date

- Add optional `target_date DATE` (nullable), ISO `YYYY-MM-DD` in the API.
- Past dates are rejected; today is accepted. Omitting it or sending `null`
  on `PUT` clears a previously saved value.
- It is an aspirational target for a future scheduling engine, not a
  guaranteed completion date. No scheduler is implemented.

### Migration

- `create_all` never alters an existing table, so `app/migrations.py` applies
  an idempotent startup update after `create_all`: add `target_date DATE` and
  drop `NOT NULL` from the deprecated `primary_goal`, `additional_goals` and
  `current_proficiency` columns.
- Existing rows and deprecated values are preserved; nothing is dropped or
  recreated. New rows leave deprecated columns `NULL`; the active API neither
  reads nor writes them.
- The migration runs as the application role (`akademos_app`), verified as
  the table owner. No Alembic revision is introduced for this single additive
  change; a multi-environment deployment milestone should adopt reviewed
  migrations.

## Consequences

- Self-report lives in `learner_preferences`; evidence lives in `responses`,
  `bkt_state` and `bkt_trace`.
- The 10–480 minute range and the two selectable tracks are product choices
  that can be revised without touching BKT.
- Deprecated columns remain until a future cleanup milestone backfills or
  drops them deliberately; restoring `NOT NULL` would require inventing
  values for rows created after the redesign and is not automated.
- Like Day 2, schema creation is startup-driven rather than a reviewed
  migration history; that limitation is unchanged.
