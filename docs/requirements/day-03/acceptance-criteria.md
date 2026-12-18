# Day 3 Acceptance Criteria

## Branch and scope

- [x] Day 2 branch remains unchanged at `c58183a`.
- [x] Day 3 work exists on `feat/day03-frontend-integration`, based on the Day 2
      commit.
- [x] No Day 4+ feature (onboarding persistence, diagnosis, recommendation,
      roadmap, lessons, LLM, resource tracking, progress analytics, graph API)
      was introduced.
- [x] Backend domain logic (BKT, labels, grading, question content, schema,
      authentication) is unchanged apart from development CORS origins.

## Shared API client and authentication

- [x] One configurable base URL (`VITE_API_URL`), documented in
      `frontend/.env.example`; no hardcoded origins in pages.
- [x] Protected requests send `Authorization: Bearer <token>`.
- [x] Error handling covers network failure, 400, 401, 403, 409, 422 and 500 and
      surfaces the FastAPI `detail` message.
- [x] A 401 on a protected request clears the token and returns to login once.
- [x] Network failures and 5xx responses keep the token and show an error.
- [x] Incorrect credentials display an error on the login page without a global
      redirect.
- [x] Login works against the real backend and stores the returned token.
- [x] Authentication state is verified with `GET /api/auth/me`.
- [x] Submit buttons are disabled while a request is in flight.
- [x] Signup shows an honest onboarding placeholder and claims no saved data.

## Assessment

- [x] Questions come from `GET /api/assessments`.
- [x] MCQ options render and submit the selected option ID.
- [x] Typed questions render a text input and reject blank input.
- [x] Question kind and primary KC are displayed.
- [x] No answer key, accepted variants, pre-submission explanation,
      misconception metadata or BKT probability is exposed.
- [x] `POST /api/assessments/submit` receives `question_id`, `answer` and a UUID
      `request_id`.
- [x] Server-generated correctness, explanation and mastery label are displayed.
- [x] Next-question retrieval works and resets answer/submission state.
- [x] Completion state is explicit.
- [x] A retry reuses the same request ID; a new question uses a new one.
- [x] Double-clicking submit produces exactly one submission.

## Reliability and fallbacks

- [x] Loading, error, empty and completion states are visible; no blank screens.
- [x] A stopped/unreachable backend produces a visible error and no mock data.
- [x] A typed answer is preserved when a submission fails.
- [x] Mock question arrays, fallback loaders, default mastery values and
      fabricated learner progress were removed.
- [x] Pages without a Day 3 API show a "not connected yet" state instead of
      invented data.
- [x] No overall mastery percentage is presented as real learner data.

## Build and test results (2026-12-14)

```bash
backend/.venv/bin/pytest -q backend/tests
# 51 passed, 1 warning in 4.07s

cd frontend && npm run build
# tsc -b + vite build succeeded
# dist/assets/index-*.js   327.07 kB (gzip 102.29 kB)
# dist/assets/index-*.css   40.47 kB (gzip   9.45 kB)

git diff --check
# no whitespace errors
```

Live API flow (`uvicorn` on `127.0.0.1:8000`, development database):

```text
signup 200; duplicate signup 409; wrong password 401; /api/auth/me 200;
unauthenticated GET /api/assessments 401
GET question: id=ARR-DIAG-01, format=typed, no answer-key fields
submit 200 correct=True label=no_evidence next=question
identical retry with same request_id: 200, identical body (no second response)
same request_id with a different answer: 409
questions answered to completion: 20 of 20
final GET /api/assessments: {"done": true, "question": null}
```

Persistence for the live smoke learner: `responses=20`, `bkt_state=4`,
`bkt_trace=20`; the temporary learner was then deleted (cascade removed all
children). A pre-existing development account and its row were left untouched.

CORS preflight from `Origin: http://127.0.0.1:5173` returned
`access-control-allow-origin: http://127.0.0.1:5173`.

Headless Chromium (37/37 checks passed) covered signup, onboarding placeholder,
typed question, double-click submit (one POST), server feedback, mastery label,
next MCQ question, logout, wrong-password error without redirect, invalid-token
401 redirect with no loop, offline error state with no mock question, and recovery
via retry. Details in `docs/testing/day-03-frontend.md`.

## Security follow-up: legacy router unmounted (2026-12-14)

The pre-existing legacy router (`backend/app/api/routes.py`) authenticated only
with a client-supplied `X-Student-ID` header. It allowed unauthenticated reads
(name, goal, mastery, resources) and writes (onboarding, resource upload,
assessment submission) for any known student UUID. It is no longer mounted.

- [x] `app.include_router(router, prefix="/api")` removed from
      `backend/app/main.py`; the module is no longer imported there.
- [x] Legacy source files, models, services and database tables are preserved
      (all ten legacy tables still exist in PostgreSQL).
- [x] JWT auth endpoints (`/api/auth/signup`, `/api/auth/login`,
      `/api/auth/me`) are unchanged and still work.
- [x] JWT assessment endpoints (`GET /api/assessments`,
      `POST /api/assessments/submit`) are unchanged and still work.
- [x] BKT, schemas, frontend behaviour and Day 3 scope are unchanged.
- [x] No legacy uploaded files or database records were deleted.
- [x] Day 4 onboarding will be built on the authenticated `users` system; the
      legacy unauthenticated onboarding route must not be re-enabled.

### Verified unmounted (returns 404 even with a fabricated `X-Student-ID`)

```text
GET  /api/student                                      404
GET  /api/dashboard                                    404
GET  /api/roadmap                                      404
GET  /api/progress                                     404
GET  /api/resources                                    404
POST /api/resources/upload                             404
GET  /api/learning/{concept_key}                       404
GET  /api/knowledge-graph                              404
GET  /api/assessment                                   404
POST /api/assessment/{assessment_id}/submit            404
POST /api/onboarding                                   404
GET  /api/health                                       404 (removed with the router; GET /health still 200)
```

Registered OpenAPI paths after the change:

```text
PUBLIC  POST /api/auth/signup
PUBLIC  POST /api/auth/login
JWT     GET  /api/auth/me
JWT     GET  /api/assessments
JWT     POST /api/assessments/submit
PUBLIC  GET  /health
```

### Live re-verification after the change

```text
GET  /health 200
GET  /api/dashboard (no auth) 404
signup 200; login 200; /api/auth/me 200
GET /api/assessments 200 (real question)
POST /api/assessments/submit 200 (correct=True, label=no_evidence, next=question)
backend/.venv/bin/pytest -q backend/tests -> 51 passed, 1 warning
cd frontend && npm run build -> succeeded (JS 327.07 kB, CSS 40.47 kB)
```

The temporary verification learner was deleted afterwards; an unrelated
pre-existing development account was left untouched.
