# Akademos — Product Brief

## Product definition
Akademos is a DSA concept-gap diagnosis prototype for computer science students preparing for technical interviews. When a learner answers a target DSA question incorrectly, the system uses the prerequisite graph and the learner's answer history to select a small number of targeted diagnostic questions and identify a likely earlier knowledge gap.

## Research contribution
The project evaluates whether selecting prerequisite probes using both the graph and learner answer history can identify the likely root gap in fewer questions than:
1. Repeating the failed topic.
2. Always probing the nearest prerequisite.

This is a diagnostic-method comparison. It is not a claim that Akademos improves learning, measures general job readiness, or outperforms established adaptive-learning products.

## Core loop
1. Assess a DSA concept with an in-platform question.
2. Update evidence for the question's primary KC using BKT.
3. If a target question is wrong, select prerequisite hypotheses from the graph and tagged-KC hints.
4. Ask fresh diagnostic probes to confirm or reject hypotheses.
5. Recommend an appropriate next activity using explicit deterministic rules.
6. Present a reviewed lesson and curated external resources.
7. Reassess with fresh in-platform questions. Resource clicks and self-reported study events do not update BKT.

## Product limits
- One domain: DSA.
- No automatic code execution or code sandbox.
- No public-dataset BKT calibration for DSA.
- No forgetting model or review schedule in the MVP.
- No claim of measured job readiness or learning gains.
