# Day 3 — Frontend Integration Verification

Day 3 was verified at three levels: backend regression tests, the production
frontend build, and a driven headless-browser session against a live backend.
Browser verification is reported separately from the build because a successful
build does not prove the runtime flow works.

## Prerequisites

```bash
# PostgreSQL 16 must be running on 127.0.0.1:5433 with backend/.env configured.
cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

cd frontend && npm install && npm run dev   # http://localhost:5173
```

`frontend/.env.example` documents the single base URL:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Backend CORS allows both `http://localhost:5173` and `http://127.0.0.1:5173`
(`CORS_ORIGINS` in `backend/.env`, or the safe default in `backend/app/main.py`).

## Automated checks

```bash
backend/.venv/bin/pytest -q backend/tests     # 51 passed
cd frontend && npm run build                 # tsc -b + vite build
git diff --check                             # no whitespace errors
```

## Manual / browser checklist

The recorded session used a throwaway headless Chromium profile and a temporary
account, then deleted the account. All 37 checks passed:

1. Login page renders; switching to signup shows the name field.
2. Signup creates a real account, stores the JWT and lands on onboarding.
3. Onboarding states "Onboarding is not connected yet." and "Not saved yet" —
   no interactive form, no autosave claim.
4. "Go to assessment" fetches the first question from FastAPI (typed item,
   `ARR-DIAG-01`) and shows kind and primary KC.
5. Submitting `3` (double-clicked) sends exactly one `POST /api/assessments/submit`.
6. Feedback shows the server verdict "Correct", the server explanation, and the
   mastery label "No evidence yet".
7. "Next question" fetches the next unseen item (MCQ) and renders four options.
8. Logout clears the token and returns to login.
9. A wrong password shows "Invalid email or password." and stays on login.
10. Correct credentials reach the overview page, which greets the real learner
    and shows the real name in the sidebar.
11. Replacing the stored token with an invalid one and opening `/assessment`
    returns to login, clears the token, and does not loop.
12. With the network emulated offline, the assessment shows
    "Cannot reach the Akademos API…" and no question or mock data; restoring the
    network and pressing "Try again" loads a real question.
13. No uncaught runtime exceptions were reported by the browser session.

## Known gaps

- No frontend unit-test framework exists in this repository and none was added;
  the build plus the browser session are the current frontend checks.
- Onboarding, dashboard, roadmap, knowledge graph, progress, resources and
  lessons show explicit "not connected yet" states.
- The overview page does not show any mastery percentage because no aggregate
  mastery API exists.
