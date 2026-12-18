# Day 4 — Onboarding Verification (redesigned form)

Day 4 was verified at four levels: focused and full PostgreSQL test suites, the
production frontend build, a live API/database walkthrough including the schema
migration, and a driven headless-browser session.

## Automated checks

```bash
backend/.venv/bin/pytest -q backend/tests/test_onboarding.py   # 44 passed
backend/.venv/bin/pytest -q backend/tests                      # 95 passed
cd frontend && npm run build                                   # tsc -b + vite build
git diff --check                                               # clean
```

The focused file covers: unauthenticated GET/PUT, empty GET envelope, create,
retrieve, update (same row), repeated-PUT single row, two-user isolation,
fresh-engine persistence, canonical day order, supported tracks, `advanced`
rejection, minutes/day validation, optional/today/future/past/malformed
`target_date`, omitted-date clearing, removed-field/`subject`/`user_id`/
unknown-field rejection, nullable deprecated columns for new rows,
idempotent startup migration and legacy-schema repair, and zero
BKT/assessment-row side effects.

## Migration and data preservation

The application role was verified first: `current_user = akademos_app` and
`akademos_app` owns `public.learner_preferences`. No superuser was used.

The existing development row (id 8) was snapshotted before migration and
compared field-by-field afterwards:

```text
target_date DATE nullable; primary_goal/additional_goals/current_proficiency
now nullable; desired_depth remains NOT NULL
row id 8: id, user_id, subject, primary_goal, additional_goals,
current_proficiency, desired_depth, daily_study_minutes, available_days,
created_at, updated_at — all UNCHANGED
startup migration run twice: ok (idempotent)
new API-created records: deprecated columns NULL
```

## Live API walkthrough

```text
unauthenticated GET/PUT /api/onboarding -> 401
learner A before save -> {"completed": false, "preferences": null}
learner A save (interview_ready, 90 min, future target_date) -> 200
A response omits primary_goal/additional_goals/current_proficiency/user_id
A repeat PUT without target_date -> same id, target_date cleared to null
learner B isolated; A's record unchanged by B's save
advanced / primary_goal / additional_goals / current_proficiency / subject /
user_id / unknown field -> 422
past or malformed target_date -> 422
logout/login (new token) -> same preferences retrieved
temporary learners: bkt_state=0, bkt_trace=0, responses=0; deleted afterwards
```

## Headless browser checklist

A temporary Chromium profile and temporary accounts were used; the accounts
were deleted afterwards. **49/49 checks passed**, including:

1. Signup lands on the redesigned onboarding form.
2. DSA shown as the active domain; other subjects shown disabled as Coming
   soon; nothing else is selectable.
3. "Learning Track" heading with scope copy: Fundamentals = 8 foundational
   KCs; Interview-ready = all 10 KCs including DP and Dijkstra, with the
   coverage-in-progress note; Advanced disabled and marked Coming soon.
4. No primary goal, additional goal or proficiency controls anywhere.
5. Empty save shows validation; a past target date is blocked client-side.
6. 800 ms emulated latency shows the saving state, disables the button, and a
   double-click produces exactly one `PUT`.
7. Completion page shows domain, track + scope, `1 h 30 min`, available days
   and the saved target date; no fake percentage. Survives a reload.
8. Edit returns with track, minutes, days and target date prefilled.
9. Offline save shows a visible error and preserves values; retry succeeds.
10. Update to Fundamentals clears the target date; summary shows "Not set".
11. Sidebar Preferences link loads saved values after logout/login.
12. Unauthenticated `/onboarding` and `/onboarding/complete` redirect to login.
13. A second learner sees an empty form.
14. No uncaught runtime exceptions were reported.

## Known gaps

- No frontend unit-test framework exists; the build plus browser session are
  the frontend checks (unchanged from Day 3).
- Only ARR, REC, STKQ and MEMO have primary-KC questions. Fundamentals and
  Interview-ready completion are therefore not yet measurable end-to-end;
  the UI says so for Interview-ready and no completion engine exists.
- Advanced is disabled until advanced questions and learning content exist.
- `target_date` is persisted only. No scheduling/feasibility engine reads it.
- `frontend/node_modules/` and `frontend/dist/` remain tracked build
  artifacts from earlier milestones.
