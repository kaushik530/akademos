# Akademos Frontend

React 19 + TypeScript + Vite SPA for the Akademos adaptive learning platform.

## Run

```bash
cp .env.example .env      # adjust VITE_API_URL if the API is not on :8000
npm install
npm run dev
```

Open http://localhost:5173. The FastAPI backend must be running at the URL in
`VITE_API_URL` (default `http://127.0.0.1:8000`).

```env
VITE_API_URL=http://127.0.0.1:8000
```

## Architecture notes

- `src/services/api.ts` is the only HTTP client. It reads `VITE_API_URL`,
  attaches the stored bearer token to protected requests, and throws a typed
  `ApiError` (status + FastAPI `detail`) instead of returning fallback data.
- `src/services/session.ts` owns the stored session (`akademosToken`,
  `akademosUser`). The old `akademosAuthenticated` flag is retired.
- `src/context/AuthContext.tsx` verifies the stored token with
  `GET /api/auth/me`. A 401 on a protected request clears the token and returns
  to login once; network and 5xx failures keep the token and show an error.
- `src/components/auth/ProtectedRoute.tsx` guards authenticated pages.
- `src/components/ui/MasteryLabel.tsx` renders the backend's canonical mastery
  labels (`no_evidence`, `needs_practice`, `unclear`, `looks_solid`).

## Connected today

- Signup and login (`/api/auth/signup`, `/api/auth/login`).
- Diagnostic assessment (`GET /api/assessments`, `POST /api/assessments/submit`)
  with server grading, mastery labels and an explicit completion state.

## Not connected yet

Onboarding persistence, dashboard, roadmap, knowledge graph, progress,
resources and lesson content show an explicit "not connected yet" state. No mock
or fallback learner data is rendered for them.

Visual system: palette `#000500`, `#362417`, `#92817A`, `#F1DABF`; editorial,
minimalist layout.
