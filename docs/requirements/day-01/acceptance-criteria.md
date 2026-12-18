# Day 1 Acceptance Criteria

## Backend
- [x] FastAPI app imports successfully.
- [x] Uvicorn can start the app using the documented command.
- [x] Database URL is configurable from one settings location.
- [x] Tests do not use the developer's persistent database.

## Graph
- [x] Approved graph loads with exactly 10 unique KCs and 9 edges.
- [x] All 10 IDs and edge directions match `requirements.md`.
- [x] Unknown endpoint, duplicate ID/edge, self-edge, unsupported type, and cycle are rejected.
- [x] A cycle error is readable and useful.

## BKT
- [x] First correct MCQ answer from 0.40 -> approximately 0.75.
- [x] Second consecutive correct MCQ answer -> approximately 0.93.
- [x] First wrong MCQ answer from 0.40 -> approximately 0.22.
- [x] Second consecutive wrong MCQ answer -> approximately 0.18.
- [x] One wrong MCQ answer from 0.90 -> approximately 0.61.
- [x] Typed answer uses `P(G)=0.05`.
- [x] Invalid probabilities are rejected.
- [x] Observation update occurs before learning transition.
- [x] BKT module has no FastAPI/database/frontend/LLM imports.

## Labels
- [x] Fewer than two answers yields `no_evidence` even at p=0.40.
- [x] Sufficient evidence and p below 0.30 yields `needs_practice`.
- [x] p exactly 0.30 or 0.70 yields `unclear`.
- [x] Sufficient evidence and p above 0.70 yields `looks_solid`.

## Questions
- [x] Exactly 10 initial items load: 5 `REC`, 5 `MEMO`.
- [x] Each KC has 2 diagnostic, 1 guided, and 2 reassessment items.
- [x] At least half of the 10 items are typed-answer format.
- [x] All answer keys and explanations have been sanity-checked.
- [x] Reassessment questions are fresh, not copies of earlier items.
- [x] Unknown KC references, duplicate IDs, malformed formats, invalid MCQs, and missing answers are rejected.
- [x] No learner-facing API returns answer keys.

## Scope and handoff
- [x] No Day 2+ functionality or frontend changes are introduced.
- [x] `docs/development/DAILY_LOG.md` records what was actually completed and tested.
- [x] Final report lists files changed, exact commands, pass/fail results, assumptions, and outstanding issues.

## Verification Record (2026-12-12)

Commands executed from the repository root after implementation:

```bash
backend/.venv/bin/pytest -v backend/tests
# 21 passed, 1 warning in ~0.5s

cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8123
# GET /health -> 200 {"status":"ok","service":"akademos-api"}

cd backend && .venv/bin/python -c "from app.content.graph import load_graph; from app.content.questions import load_questions; g=load_graph(); q=load_questions(graph=g); print(len(g.kcs), len(g.edges), len(q), sum(x.format=='typed' for x in q))"
# 10 9 10 6
```

All BKT parameters remain uncalibrated assumptions (`P(L0)=0.40`, `P(T)=0.15`, `P(S)=0.10`, `P(G)=0.25` MCQ, `P(G)=0.05` typed); no real DSA learner data has been used to fit them. Question review status remains `author_checked_pending_peer_review` because no independent reviewer has checked the items.
