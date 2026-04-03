# Roadmap: SCORM Agents

**Current Milestone:** v1.3 Question Bank & Assessment SCOs 🚧 IN PROGRESS
**Previous Milestone:** v1.2 Language & UX ✅ SHIPPED 2026-04-03

---

## Milestones

- ✅ **v1.2 Language & UX** — Phases 1-4 shipped 2026-04-03 ([archive](./milestones/v1.2-ROADMAP.md))
- 🚧 **v1.3 Question Bank & Assessment SCOs** — Phases 5-8 planned

---

## Phases

<details>
<summary>✅ v1.2 Language & UX (Phases 1-4) — SHIPPED 2026-04-03</summary>

- [x] Phase 1: Project Cleanup & Language Detection (4/4 plans) — 2026-03-31
- [x] Phase 2: Terminology & Anglicism Removal (4/4 plans) — 2026-03-31
- [x] Phase 3: Small Document Handling (3/3 plans) — 2026-03-31
- [x] Phase 4: User Guidance Integration (4/4 plans) — 2026-03-31

</details>

### 🚧 v1.3 Question Bank & Assessment SCOs (Phases 5-8)

| Phase | Name | Plans | Status | Requirements |
|-------|------|-------|--------|--------------|
| 5 | Question Bank Infrastructure | 3/3 | ✅ Complete | QBANK-01, QBANK-02, QBANK-03, PIPE-01, PIPE-02 |
| 6 | SCO Types & Templates | 3/3 | ✅ Complete | SCO-01, SCO-02, SCO-06, TMPL-01, TMPL-03, PIPE-03 |
| 7 | Manifest & Assessment Integration | 3/3 | ✅ Complete | SCO-03, SCO-04, SCO-05, TMPL-02, QBANK-04, QBANK-05 |
| 8 | Testing & Validation | 1/2 | 🔄 In Progress | TEST-09, TEST-10, TEST-11 |

---

## Phase Details

### Phase 5: Question Bank Infrastructure
**Goal:** Database schema, 3-pass generation, and pipeline integration
**Requirements:** QBANK-01, QBANK-02, QBANK-03, PIPE-01, PIPE-02
**Estimated Plans:** 3 plans in 2 waves

**Completed Plans:**
- ✅ **5-01-PLAN.md** — Database schema and migration: Question Bank table, indexes, brownfield migration (QBANK-01) — COMPLETE 2026-04-03
- ✅ **5-02-PLAN.md** — 3-pass question generation: Multi-pass generation agent, variation strategy, storage (QBANK-02, QBANK-03) — COMPLETE 2026-04-03
- **5-03-PLAN.md** — Pipeline integration: Sequential module test generation, lesson completion tracking, no mocks (PIPE-01, PIPE-02)

**Success Criteria:**
1. ✅ Question Bank schema deployed and migrated
2. ✅ 3-pass generation produces varied questions
3. Module tests wait for lesson completion
4. All generation uses real LLM calls

---

### Phase 6: SCO Types & Templates
**Goal:** Create separate SCO types and update lesson templates
**Requirements:** SCO-01, SCO-02, SCO-06, TMPL-01, TMPL-03, PIPE-03
**Estimated Plans:** 3 plans in 2 waves

**Planned Plans:**
- ✅ **6-01-PLAN.md** — LessonSCO implementation: Content-only SCO type, template updates, navigation removal (SCO-01, TMPL-01, TMPL-03) — COMPLETE 2026-04-03
- ✅ **6-02-PLAN.md** — ModuleTestSCO implementation: Assessment SCO type, mastery_score=80%, test template (SCO-02, SCO-06, TMPL-02) — COMPLETE 2026-04-03 (via 07-03)
- ✅ **6-03-PLAN.md** — Quality filtering: Optional quality scoring, filtering logic, statistics (PIPE-03) — COMPLETE 2026-04-03

**Success Criteria:**
1. ✅ Lesson SCOs have no internal navigation (SCO-01)
2. ✅ Module test SCOs created with 80% mastery score (SCO-02, SCO-06)
3. ✅ Quality scoring implemented (PIPE-03)
4. ✅ Templates fully localized (ru/kk)
5. ✅ Assessment template supports all question types (MCQ, T/F, Matching)

---

### Phase 7: Manifest & Assessment Integration
**Goal:** Complete SCO packaging with manifest updates and final test
**Requirements:** SCO-03, SCO-04, SCO-05, TMPL-02, QBANK-04, QBANK-05
**Estimated Plans:** 3 plans in 2 waves

**Planned Plans:**
- ✅ **7-01-PLAN.md** — Manifest structure: Separate SCO items, hierarchy, prerequisites (SCO-04, SCO-05) — COMPLETE 2026-04-03
- ✅ **7-02-PLAN.md** — Question selection and deduplication: Random selection algorithm, deduplication logic, test assembly (QBANK-04, QBANK-05) — COMPLETE 2026-04-03
- ✅ **7-03-PLAN.md** — FinalTestSCO and packaging: Comprehensive final test, full package assembly, end-to-end integration (SCO-03, TMPL-02) — COMPLETE 2026-04-03

**Success Criteria:**
1. ✅ Manifest has proper SCO hierarchy (lessons → module tests → final test)
2. ✅ Random selection produces valid test compositions (31 tests passing)
3. ✅ Deduplication prevents question repetition (exact-match per D-14)
4. ✅ Final test draws from all modules (20 questions proportionally distributed)
5. ✅ Test template renders all question types (MCQ, T/F, Matching)
6. ✅ Test files included in ZIP package
7. ✅ mastery_score=80% on all assessment SCOs

---

### Phase 8: Testing & Validation
**Goal:** Comprehensive test coverage and LMS validation
**Requirements:** TEST-09, TEST-10, TEST-11
**Estimated Plans:** 2 plans in 1 wave

**Planned Plans:**
- **8-01-PLAN.md** — Question bank E2E tests: Real document tests, generation verification, bank storage tests (TEST-09)
- ✅ **8-02-PLAN.md** — SCO integration and LMS validation: Selection algorithm tests, package import tests, LMS compatibility checklist (TEST-10, TEST-11) — COMPLETE 2026-04-03

**Success Criteria:**
1. ✅ All tests use real documents and real LLM calls
2. ✅ Random selection statistically validated
3. ✅ LMS import and tracking verified
4. v1.3 milestone complete

---

## Timeline Estimate

```
Week 1: Phase 5 (Question Bank Infrastructure)
Week 2: Phase 6 (SCO Types & Templates)
Week 3: Phase 7 (Manifest & Integration) + Phase 8 (Testing)
```

---

## Critical Path

1. **Question Bank schema** (Phase 5) → Unblocks all question storage
2. **3-pass generation** (Phase 5) → Unlocks question variety
3. **Sequential pipeline** (Phase 5) → Enables module test coordination
4. **SCO types** (Phase 6) → Core packaging change
5. **Manifest structure** (Phase 7) → Final integration point

---

## Definition of Done (v1.3 Milestone)

- [ ] All 20 v1.3 requirements implemented
- [ ] All success criteria for each phase met
- [ ] **End-to-end tests use REAL data and REAL LLM calls** — NO mocks
- [ ] Question Bank populated with real variations
- [ ] Separate SCOs verified in Chamilo LMS
- [ ] Documentation updated

**Testing Principle:** MOCK TESTS ARE FORBIDDEN. Every test must verify actual functionality with real documents, real database, real question generation, and real SCORM packaging.

---

## Open Questions for Discussion

| Question | Current Thinking | Decision Needed By |
|----------|------------------|-------------------|
| Parallel vs sequential trade-offs? | Module tests sequential after lessons | Phase 5 planning |
| Question quality filtering? | Store scores, don't filter initially | Phase 6 planning |
| RAG vs full-content context? | Hybrid: RAG default, full-content for small docs | Phase 5 planning |

**Resolved Questions:**

| Question | Resolution | Date |
|----------|-----------|------|
| Deduplication strategy? | Exact-match deduplication with normalized text (strip + lowercase). Semantic similarity (0.85 threshold) deferred to future if needed. | 2026-04-03 |

---

*Last updated: 2026-04-03 — Plan 08-02 complete (SCO Integration E2E Test and LMS Validation Checklist)*
