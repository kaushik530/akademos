# Day 4 Out of Scope

Day 4 (including the onboarding redesign) deliberately does not implement:

- Diagnosis or backward prerequisite probing.
- Recommendation ranking or roadmap generation.
- Completion measurement engine (completion rules are documented in
  `requirements.md` only).
- Study scheduling or feasibility estimation from `target_date`. The date is
  collected and persisted for a future scheduler; **no adaptive scheduler
  exists merely because the target date is stored.**
- Advanced curriculum content or questions; Advanced remains Coming soon.
- AI-generated lessons or resource recommendations.
- New knowledge components, graph changes, or question-bank changes.
- New BKT behaviour, parameter changes, or mastery assignment from self-report.
- Multi-domain support (other subjects are disabled placeholders only).
- Legacy student-table integration or re-enabling the legacy router.
- Dashboard analytics, progress aggregation, or graph visualization.
- Refresh tokens, password reset, email verification, social login or roles.

Saved preferences are inputs for later milestones only; no diagnosis, pacing,
scheduling or recommendation engine reads them in Day 4.
