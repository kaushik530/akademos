# Day 3 Requirements — Frontend Integration with Authentication and Assessment

## Objective

Connect the existing React frontend to the Day 2 FastAPI contracts without
redesigning it. Day 3 replaces mocked frontend data with real authenticated API
calls, presents server-graded assessment feedback, and removes fake learner data
from pages whose APIs do not exist yet.

## Preconditions

- Base branch: `feat/day02-auth-assessment` at `c58183a`
  ("Complete Day 2: PostgreSQL auth and assessment APIs").
- Work branch: `feat/day03-frontend-integration`.
- Backend contracts are fixed: no BKT, label, question-content, schema, or
  authentication changes are required beyond CORS development origins.

## Shared API client

- One environment-driven base URL (`VITE_API_URL`), documented in
  `frontend/.env.example`; no hardcoded origins in pages.
- Reuse the project's existing `fetch`-based convention; do not add a second
  HTTP library.
- Attach `Authorization: Bearer <token>` to protected requests using the existing
  token storage convention.
- Surface network failures, 400, 401, 403, 409, 422 and 500 responses with the
  FastAPI `detail` message where available. Never return fabricated success data.
- A 401 from a protected request clears the stored token and returns the learner
  to login exactly once (no redirect loop). Network failures and 5xx responses
  keep the token and show an error. Failed login credentials stay on the login
  page without a global redirect.

## Authentication integration

- Signup and login call the real `/api/auth/signup` and `/api/auth/login`.
- Authentication state derives from a stored token verified with
  `GET /api/auth/me`, not a hardcoded boolean.
- Submit buttons are disabled while a request is in flight.
- Duplicate signup, wrong credentials and backend-unavailable errors are shown
  in readable form.
- Signup routes to an honest onboarding placeholder; onboarding persistence is
  not implemented and must not be claimed.

## Assessment integration

- `GET /api/assessments` supplies the next question, including `done: true`
  completion.
- MCQ items render options and submit the selected option ID; typed items render
  a text input, reject blank input, and submit the learner's text.
- Question kind and primary KC are shown. Answer keys, accepted variants,
  explanations (before submission), misconception metadata and BKT probabilities
  are never displayed.
- `POST /api/assessments/submit` sends `question_id`, `answer`, `request_id`.
- One `crypto.randomUUID()` per submission attempt; retries of the same attempt
  reuse it; a new question or a deliberately changed answer uses a new one.
  Repeated clicks cannot create duplicate submissions.
- Feedback shows server correctness, explanation, mastery label and whether a
  next question exists. The server remains the only grader.
- "Next question" re-fetches `GET /api/assessments` and resets answer/submission
  state. Completion is an explicit state.

## Mastery label component

- Reusable component mapping `no_evidence`, `needs_practice`, `unclear` and
  `looks_solid` to "No evidence yet", "Needs practice", "Unclear" and
  "Looks solid".
- Unknown or missing values render safely; labels are never derived in the
  frontend and no raw probability is shown.

## Removing misleading fallback data

- Remove silent fallback helpers, mock question arrays, default mastery values,
  fabricated names/progress and hardcoded API URLs.
- Pages whose APIs belong to later milestones keep their shell and show an
  honest "not connected yet" state. No requests are made to endpoints that do not
  exist for those pages.
- No fabricated overall mastery percentage is presented as learner data.

## States, CORS and verification

- Every API-connected page handles loading, empty/completed, error, and
  authentication failure without a blank screen.
- A typed answer survives a transient submission failure.
- Backend CORS explicitly allows the Vite development origins
  `http://localhost:5173` and `http://127.0.0.1:5173`; no wildcard.
- `cd frontend && npm run build` succeeds and
  `backend/.venv/bin/pytest -v backend/tests` continues to pass.

## Security follow-up: legacy router

- The pre-existing legacy router (`backend/app/api/routes.py`) authenticates only
  with a client-supplied `X-Student-ID` header and exposes learner reads and
  writes without a JWT. It must not be mounted by the application.
- Its source files, models, services and database tables are preserved for a
  future authenticated migration. They must not be deleted by Day 3.
- Day 4 onboarding must be implemented against the authenticated `users` system;
  the legacy `POST /api/onboarding` endpoint must not be re-enabled or reused.
