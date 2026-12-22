# Akademos — Product Brief

## Product definition

Akademos is a learning-first adaptive learning platform for Data Structures and Algorithms (DSA). It helps a learner understand a concept, see how it depends on earlier concepts, practise with questions, and decide what to study next.

The learner-facing experience is organised around:
- **Concept lessons and learning activities** as the primary experience.
- A **Knowledge Graph** that visualises the canonical DSA curriculum and lets learners navigate between concepts.
- **Assessments** that gather evidence about what a learner currently understands.
- **Bayesian Knowledge Tracing (BKT)** that estimates knowledge for an individual knowledge component from accepted, server-graded answers.
- **Prerequisite diagnosis** that can investigate possible earlier-topic difficulties when the learner explicitly chooses it.
- A future **recommendation and Roadmap loop** that will turn learner evidence and preferences into a manageable sequence of study activities.

Diagnosis is a supporting capability, not the product's only purpose. Opening or completing a lesson does not itself update BKT or prove mastery.

## Current MVP scope

- One subject domain: DSA.
- Ten canonical knowledge components, four recommended curriculum stages and nine directed prerequisite edges (five required, four helpful). Big-O is a cross-cutting analytical skill with no direct prerequisite edges.
- Target tasks: Dynamic Programming (coin change) and Dijkstra's Algorithm.
- A 52-question target bank; the current bank has 28 items and incomplete guided/reassessment coverage.
- React + TypeScript + Vite frontend; FastAPI + PostgreSQL backend.
- JWT-authenticated learner-specific assessment, onboarding and diagnosis.
- Deterministic, explainable BKT, grading and prerequisite diagnosis. No live LLM is used to grade answers, update BKT, diagnose gaps or rank recommendations.

The Day 9 graph experience separates recommended curriculum stages from actual prerequisite relationships. Solid arrows are required; dashed arrows are helpful routes and do not block learning. Big-O appears as a cross-cutting analysis skill with no direct dependency arrows. Selecting a concept opens an inspector; lesson navigation and diagnosis are separate explicit actions. The stages are not completion locks yet. Full authored lessons, the lesson API, guided learning flow, evidence-backed stage gates, adaptive recommendations and a generated learner Roadmap remain later milestones.

## Research contribution

The project evaluates whether selecting prerequisite probes using both the graph and learner answer history can identify a likely root gap in fewer questions than:
1. Repeating the failed topic.
2. Always probing the nearest prerequisite.

This is a diagnostic-method comparison. It is not a claim that Akademos improves learning, measures general job readiness, or outperforms established adaptive-learning products.

## Intended learning loop

1. Navigate to a DSA concept through the Knowledge Graph or concept library.
2. Study validated lesson material and worked examples.
3. Complete guided practice and receive instructional feedback.
4. Submit fresh assessment answers; only accepted server-graded answers update the primary KC's BKT evidence.
5. When evidence warrants it, explicitly investigate possible prerequisite difficulties with ordered diagnostic probes.
6. Receive a deterministic, explainable next-activity recommendation.
7. Follow a time-aware Roadmap and reassess with fresh questions.

The complete loop is not implemented yet. Each milestone must describe planned functionality as planned until it has been built and verified.

## Product limits

- No additional subject domains in the MVP.
- No learner code execution or code sandbox.
- No arbitrary learner-file upload or automatic graph generation.
- No runtime LLM grading, BKT, diagnosis or recommendation ranking.
- BKT parameters remain assumptions unless an appropriate calibration study is performed.
- No forgetting model or spaced-review scheduler in the MVP.
- No claim of measured job readiness or learning gains.
