# Day 5 — Acceptance Criteria

- [x] No prior evidence / missing BKT state → `insufficient_evidence`, never a confirmed gap.
- [x] Target evidence is classified from overall label/counts/conflicts, not the latest answer: `looks_solid` without conflict → `no_struggle`; `needs_practice`/confirmed/suspected → prerequisite investigation; single correct (`no_evidence`) and conflicting `unclear`/`looks_solid` without wrong majority → `insufficient_evidence`; single wrong still triggers investigation.
- [x] Explicit `target_struggle=True/False` overrides derived target status.
- [x] Incorrect target answer triggers investigation; correct/`looks_solid` target → `no_struggle`.
- [x] One wrong prerequisite answer → `suspected` (not proof); WW with wrong majority → `confirmed`.
- [x] Multiple suspected prerequisites reported deterministically (distance, hard-before-soft, state, KC id).
- [x] `looks_solid` prerequisite without conflicting answers → gap `rejected`.
- [x] Conflicting evidence (e.g. CCCWWW needs_practice tie → `suspected`; WC typed looks_solid → `inconclusive`) never confirms or rejects a gap.
- [x] Multiple confirmed hard prerequisites → deepest is the primary root.
- [x] Missing target evidence → `insufficient_evidence`, never silently `no_struggle`.
- [x] Soft prerequisite (TREE→HEAP→DIJK) deprioritised and non-blocking while hard evidence unresolved.
- [x] Transitive prerequisites (REC behind MEMO) investigated only through a suspected/confirmed immediate prerequisite.
- [x] Cyclic or unknown-KC graph/evidence inputs raise `DiagnosisError`; canonical graph unaffected.
- [x] Already-answered diagnostic questions never re-recommended; exhausted pools annotated (`all_probes_answered`, `bank_missing`).
- [x] No BKT parameter/label changes, no new tables, no new API in Day 5; diagnosis recomputed on demand.
- [x] Focused tests pass, then full backend suite passes.
