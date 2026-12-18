# Day 4 Requirements — Learner Onboarding and Persistent Preferences

## Objective

Provide a functional, authenticated onboarding experience that saves
self-reported curriculum scope, study availability and an optional target date
to PostgreSQL and retrieves them on later visits.

> **Day 4 redesign (refinement).** The original Day 4 form collected a primary
> goal, an additional goal and a global current-proficiency label. Inspection
> showed those fields do not provide reliable curriculum information: the
> supported goals are only the two target KCs, and a single proficiency label
> cannot represent per-KC knowledge. The redesigned form therefore collects a
> **Learning Track / Curriculum Scope** instead, plus study availability and an
> optional target date. Assessment evidence — not self-report — establishes the
> learner's knowledge state.

## Preconditions

- Base branch: `feat/day03-frontend-integration` at `eb8693f`.
- Work branch: `feat/day04-onboarding`.
- Day 1–3 behaviour (graph, BKT, labels, questions, auth, assessments, frontend
  integration, unmounted legacy router) is preserved.
- The legacy `X-Student-ID` router and legacy `POST /api/onboarding` remain
  unmounted and unused.
- BKT, assessment responses, question content and the knowledge graph are
  untouched by onboarding.

## Learning domain

- The only supported domain is Data Structures and Algorithms (`dsa`).
- DSA is shown as the active domain; it is not a learner selection and is not
  accepted in the request body. The backend stores it as a server-controlled
  value for future extensibility.
- Other subjects may be displayed as disabled "Coming soon" options. They must
  not be selectable or submitted.

## Learning Track / Curriculum Scope

The internal column keeps the historical `desired_depth` name; user-facing copy
calls it the Learning Track / Curriculum Scope because the choice determines
which KCs belong to the curriculum.

| Track | Curriculum scope | Status |
|---|---|---|
| Fundamentals | 8 foundational KCs: ARR, BIGO, REC, STKQ, TREE, HEAP, GRAPH, MEMO | Selectable |
| Interview-ready | All 10 KCs: the 8 foundational KCs plus DP and DIJK | Selectable |
| Advanced | Deeper treatment of the same 10 KCs | **Coming soon — disabled** |

Rules:

- Advanced is disabled because no advanced question bank or learning content
  exists. The API rejects `advanced` while unsupported.
- Interview-ready must communicate that content coverage is still in
  progress. It must not claim that completion across all ten KCs is currently
  measurable: only ARR, REC, STKQ and MEMO have primary-KC questions today.
- The interface must communicate that a deeper curriculum may require more
  time.
- No KCs are invented and graph relationships are unchanged.

### Proposed completion rules (not implemented in Day 4)

Completion is defined by evidence, not by onboarding choices:

- **Fundamentals:** every one of the 8 foundational KCs reaches the existing
  `looks_solid` label (at least 2 answers and `p_known > 0.70`).
- **Interview-ready:** every one of the 10 KCs reaches `looks_solid`.
- **Advanced:** undefined until advanced assessment and learning content
  exist; Advanced completion must not be claimed before then.

BKT thresholds are not modified to create depth levels. No completion engine
is implemented in this task.

## Removed fields

The active API and UI no longer expose:

- `primary_goal`
- `additional_goals`
- `current_proficiency`

There is no global self-reported proficiency. Someone may know recursion well
and heaps poorly; assessment answers establish per-KC evidence. Onboarding
must never assign BKT probabilities, create mastery states, or modify BKT
parameters.

## Study availability

- `daily_study_minutes`: integer minutes, accepted range 10–480.
- `available_days`: canonical lowercase weekdays, at least one required,
  duplicates rejected, persisted Monday-first.

These fields will later influence the study scheduler. No scheduler is
implemented in Day 4.

## Target date

- `target_date`: optional PostgreSQL `DATE`, ISO `YYYY-MM-DD` in the API.
- Blank is allowed; an omitted or `null` value on `PUT` clears any previously
  saved date (replace semantics).
- Past dates are rejected; today is accepted.
- The UI explains that this is a target, not a guaranteed completion date.
- The date is collected and persisted only. A future scheduling engine may
  estimate whether the scope fits the available time and explain exclusions
  or postponements; no such engine exists in Day 4.

## Persistence and migration

- One `learner_preferences` record per authenticated user (`UNIQUE(user_id)`,
  FK to `users` with cascade delete).
- The redesign adds nullable `target_date DATE` and makes the deprecated
  `primary_goal`, `additional_goals` and `current_proficiency` columns
  nullable. Existing rows and their values are preserved; deprecated columns
  are never exposed or written by the active API.
- Applied by the idempotent startup helper in `app/migrations.py` after the
  existing `create_all`. No Alembic revision, no table drops or recreation.
- The startup migration runs as the application role (`akademos_app`), which
  owns the table; the superuser is not used.

## API

Both endpoints require `Authorization: Bearer <token>` and derive the learner
only from the verified JWT.

```text
GET /api/onboarding
200 {"completed": false, "preferences": null}   # no record yet
200 {"completed": true,  "preferences": {...}}  # saved record

PUT /api/onboarding
{
  "desired_depth": "interview_ready",
  "daily_study_minutes": 60,
  "available_days": ["monday", "wednesday", "friday"],
  "target_date": "2027-01-15"
}
200 {"completed": true, "preferences": {
  "id": 1, "subject": "dsa", "desired_depth": "interview_ready",
  "daily_study_minutes": 60,
  "available_days": ["monday", "wednesday", "friday"],
  "target_date": "2027-01-15", "created_at": "...", "updated_at": "..."
}}
401 unauthenticated
422 invalid, missing or unknown fields
```

Rejected with 422: `user_id`, `subject`, removed fields, unknown fields,
`advanced`, minutes outside 10–480, empty/duplicate/invalid days, and past or
malformed target dates.

## Frontend

- `/onboarding` renders: fixed DSA domain (plus disabled "Coming soon" other
  subjects), Learning Track selector with scope explanations, daily minutes,
  available days, optional target date.
- `/onboarding/complete` re-fetches and displays learning domain, track,
  daily commitment, available days and target date ("Not set" when blank).
- Both routes are protected; the sidebar Preferences link is retained.
- No fake curriculum progress or completion percentages are shown.
