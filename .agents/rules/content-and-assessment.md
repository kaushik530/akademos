---
trigger: glob
globs: "backend/content/**/*.json, backend/app/content/**/*.json, backend/app/data/**/*.json"
description: "Use when creating or editing Akademos knowledge-graph, DSA question-bank, lesson, or resource JSON content."
---

# Content and Assessment Rules

- Treat content files as versioned product data, not casual prose. Keep IDs stable and unique.
- Validate all KC references against the canonical graph. Reject unknown IDs rather than dropping them.
- Every assessment item has one primary KC. Secondary KCs are diagnostic hints unless an explicit integrated-assessment rule says otherwise.
- A normal incorrect answer updates only its primary KC. Do not blame every tagged prerequisite.
- Keep the answer key in backend-only content. Never serialize it into learner-facing API responses.
- Four-option MCQs must have exactly four uniquely identified options and one valid correct option. Tag each distractor with the misconception it is intended to reveal.
- Keep diagnostic, guided-practice, and reassessment items distinct. Reassessment must use fresh items not previously used for that learner's diagnosis.
- Mark difficulty as an author estimate until pilot data supports something stronger. Do not call content peer-reviewed unless a real reviewer did so.
- Change content through validated data files; do not hardcode a parallel copy in Python source or frontend components.
