# Day 4 Acceptance Criteria

## Branch and scope

- [x] Day 3 branch remains unchanged at `eb8693f`.
- [x] Day 4 work exists on `feat/day04-onboarding`, based on that commit.
- [x] Legacy `X-Student-ID` router and legacy `POST /api/onboarding` remain
      unmounted.
- [x] No diagnosis, completion, scheduling, recommendation or roadmap engine
      was added.
- [x] BKT, assessment responses, question content and the knowledge graph are
      untouched.

## Onboarding data (redesigned)

- [x] DSA is the fixed active domain; other subjects appear only as disabled
      "Coming soon" options and cannot be submitted.
- [x] No primary goal or additional goal selection exists in the API or UI.
- [x] No global current-proficiency selection exists in the API or UI.
- [x] Learning Track / Curriculum Scope accepts `fundamentals` (8 foundational
      KCs) and `interview_ready` (all 10 KCs including DP and DIJK).
- [x] Advanced is disabled as Coming soon in the UI and rejected with 422 by
      the API.
- [x] Interview-ready copy states that content coverage is still in progress
      and does not claim ten-KC completion is currently measurable.
- [x] Daily study time is integer minutes, validated to 10–480.
- [x] Available days are canonical lowercase weekdays, non-empty, duplicates
      rejected, persisted Monday-first.
- [x] `target_date` is optional, stored as PostgreSQL `DATE`, returned as ISO
      `YYYY-MM-DD`, and blank/null clears a previously saved value.
- [x] Past and malformed target dates are rejected; today is accepted.
- [x] The UI explains the target date is a target, not a guarantee.

## Persistence and migration

- [x] `learner_preferences` keeps one record per user (`UNIQUE(user_id)`, FK
      cascade delete).
- [x] `target_date DATE NULL` exists after migration.
- [x] Deprecated `primary_goal`, `additional_goals`, `current_proficiency`
      columns are nullable and their existing development values are unchanged
      (row id 8 verified field-by-field after migration).
- [x] New records are created with deprecated columns `NULL`.
- [x] Startup migration is idempotent (run twice) and runs as the application
      role `akademos_app`, the table owner; no superuser was used.
- [x] No existing tables, rows or records were dropped or recreated.

## API

- [x] `GET /api/onboarding` returns `200 {"completed": false, "preferences": null}`
      when nothing is saved.
- [x] `GET` returns the authenticated learner's saved record with `subject`,
      `desired_depth`, `daily_study_minutes`, `available_days`, `target_date`.
- [x] `PUT` creates or updates the JWT learner's record and returns saved values.
- [x] Removed fields and `subject` in the request body are rejected with 422.
- [x] `user_id` and unknown fields are rejected with 422.
- [x] `advanced`, invalid proficiency-style values, invalid minutes, invalid or
      duplicate days, missing required fields and invalid/past target dates
      return 422.
- [x] Responses do not expose removed fields, `user_id`, answer keys, BKT
      probabilities or internal grading data.
- [x] Two learners have isolated records; one cannot see the other's.
- [x] Preferences survive logout/login and a fresh database engine.

## Frontend

- [x] `/onboarding` and `/onboarding/complete` are both protected.
- [x] The form renders DSA active domain, disabled other subjects, Learning
      Track with scope explanations, daily minutes, available days and target
      date.
- [x] Primary goal, additional goal and proficiency controls are absent.
- [x] Advanced track option is disabled and marked Coming soon.
- [x] Validation covers missing track, minutes range, empty days and past
      target date.
- [x] Save shows loading state, disables the button and sends exactly one `PUT`
      on double-click.
- [x] Offline save error is visible, values are preserved, retry succeeds.
- [x] Completion page re-fetches and shows domain, track + scope, minutes,
      days and target date (or "Not set"); no fake percentage is shown.
- [x] Revisiting prefills saved values; values survive reload and logout/login.
- [x] Sidebar Preferences link opens `/onboarding`.
- [x] A second learner sees an empty form.
- [x] No uncaught runtime exceptions were observed.

## Learner-model separation

- [x] Saving preferences creates zero `bkt_state`, `bkt_trace`, `responses` or
      assessment rows (backend tests and live DB counts).
- [x] No BKT parameter, probability or mastery label is read or written by
      onboarding code.

## Verified commands and results (2026-12-14, redesign)

```bash
backend/.venv/bin/pytest -q backend/tests/test_onboarding.py
# 44 passed, 1 warning

backend/.venv/bin/pytest -q backend/tests
# 95 passed, 1 warning

cd frontend && npm run build
# tsc -b succeeded
# dist/assets/index-*.css   43.52 kB (gzip  9.92 kB)
# dist/assets/index-*.js   340.88 kB (gzip 105.85 kB)

git diff --check
# no whitespace errors
```

Migration (development database, role `akademos_app` owns the table):

```text
target_date DATE nullable; primary_goal/additional_goals/current_proficiency
now nullable; desired_depth remains NOT NULL
existing row id 8: every pre-migration field verified UNCHANGED
new records: deprecated columns NULL, target_date persisted as DATE
startup migration run twice: ok (idempotent)
```

Live API and headless browser:

```text
unauthenticated GET/PUT -> 401
advanced / removed fields / subject / user_id / unknown field -> 422
past target date -> 422; omitted target_date on PUT -> cleared (null)
two users isolated; logout/login retrieval preserved
temporary learners: bkt_state=0, bkt_trace=0, responses=0; deleted afterwards
headless Chromium: 49/49 checks passed
```

Details in `docs/testing/day-04-onboarding.md`.

## Deviations and limitations

- No frontend unit-test framework was added (consistent with Day 3);
  verification used the production build plus a headless-Chromium session.
- No Alembic revision was added. The additive change is applied by the
  idempotent startup helper in `app/migrations.py` (see ADR-0004).
- Interview-ready selects all ten KCs, but only ARR, REC, STKQ and MEMO have
  primary-KC questions today. Ten-KC completion is therefore not yet
  measurable; the UI states this and no completion engine exists.
