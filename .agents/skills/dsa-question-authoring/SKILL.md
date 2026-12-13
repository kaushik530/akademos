---
name: dsa-question-authoring
description: Authors and validates DSA assessment items for Akademos, including primary and tagged KCs, diagnostic/guided/reassessment kinds, typed answers, MCQ distractor misconceptions, and answer explanations. Use when building question-bank content; do not use for scoring or learner-state updates.
---

# DSA Question Authoring Skill

## Per-KC Day 1 allocation
For each of `REC` and `MEMO`, author:
- 2 diagnostic items.
- 1 guided-practice item with a full explanation.
- 2 reassessment items.

Total: 10 items. Aim for at least 5 typed-answer items across these 10; 6 is preferable if quality remains high.

## Authoring workflow
1. Identify the one learning objective the item measures.
2. Assign exactly one primary KC (`kc`).
3. Add secondary/tagged KCs (`also`) only when the question genuinely provides diagnostic evidence about them. These tags do not automatically become BKT update targets.
4. Write an unambiguous stem and identify the expected reasoning, not just the final answer.
5. For MCQs, use exactly four options with unique IDs. Give each wrong option a misconception tag and keep the correct answer in the backend content only.
6. For typed answers, define a precise expected answer and acceptable variants where appropriate. Avoid brittle evaluation rules that have not been specified.
7. Explain why the answer is correct and address the core concept. For guided practice, include a worked explanation.
8. Make reassessment items genuinely fresh: do not copy or merely reword diagnostic/guided questions.
9. Record author, review status, and an estimated difficulty. Do not claim peer review if no independent reviewer checked it.
10. Run the content validator and manually sanity-check every answer key.

## Guardrails
- Do not execute submitted code; no code sandbox is part of this MVP.
- Prefer tracing, reasoning, conceptual understanding, and small hand-worked examples.
- Do not expose the answer key in public or learner-facing response objects.
- Do not make difficulty or discrimination claims based on intuition alone; label them as author estimates.
