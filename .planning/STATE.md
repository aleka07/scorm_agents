---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: "Question Bank & Assessment SCOs"
current_phase: 5
status: initialized
last_updated: "2026-04-03T00:00:00Z"
progress:
  total_phases: 4
  completed_phases: 0
  total_plans: 11
  completed_plans: 0
---

# State: SCORM Agents — v1.3 Question Bank & Assessment SCOs

**Milestone:** v1.3 Question Bank & Assessment SCOs
**Current Phase:** 5 (Question Bank Infrastructure)
**Last Updated:** 2026-04-03
**Status:** Milestone initialized, ready for Phase 5 planning

---

## Milestone Overview

**Goal:** Implement Question Bank with 3-pass question generation, separate Assessment SCOs (LessonSCO, ModuleTestSCO, FinalTestSCO), and updated SCORM 1.2 packaging.

**Key Deliverables:**
1. SQLite Question Bank with 3-pass generation storage
2. Separate SCO types: content-only lessons, module tests, final test
3. mastery_score=80% for all assessments
4. Random question selection from bank
5. Updated manifest structure with SCO hierarchy
6. Navigation removal from lesson templates

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 5 | Question Bank Infrastructure | 📝 Planned | — | — |
| 6 | SCO Types & Templates | 📝 Planned | — | — |
| 7 | Manifest & Assessment Integration | 📝 Planned | — | — |
| 8 | Testing & Validation | 📝 Planned | — | — |

---

## Current Blockers

None. Milestone initialized. Ready to begin Phase 5 planning.

---

## Completed Work

None yet — fresh milestone initialization.

---

## Active Work

None — awaiting first plan creation.

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2026-04-03 | Initialize v1.3 milestone | User request for Question Bank and separate SCOs | 📝 Planned |
| 2026-04-03 | Separate SCOs for assessments | Enables independent LMS tracking, SCORM best practice | 📝 Planned |
| 2026-04-03 | 3-pass question generation | Ensures coverage and variety | 📝 Planned |
| 2026-04-03 | SQLite for Question Bank | Existing infrastructure, no new deps | 📝 Planned |
| 2026-04-03 | mastery_score=80% | Standard corporate training threshold | 📝 Planned |
| 2026-04-03 | Remove lesson navigation | LMS provides navigation, reduces complexity | 📝 Planned |

---

## Open Questions

| Question | Context | Priority |
|----------|---------|----------|
| Parallel vs sequential trade-offs? | Module tests need lessons complete first | High — Phase 5 |
| Deduplication strategy? | Semantic similarity vs exact match | Medium — Phase 7 |
| Question quality scoring? | Filter questions or just store scores? | Low — Phase 6 |
| RAG vs full-content for questions? | Context source for generation | Medium — Phase 5 |

---

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| 3-pass generation time increase | High | Medium | Profile and optimize, consider parallel passes |
| Database migration conflicts | Medium | Low | Test brownfield paths thoroughly |
| LMS compatibility with separate SCOs | High | Medium | Early testing in Chamilo, fallback to combined SCO |
| Question bank storage bloat | Medium | Low | Pruning strategy for old variations |
| Sequential pipeline deadlock | High | Low | Careful LangGraph state management |

---

## Next Actions

1. Create Phase 5-01 Plan: Question Bank database schema
2. Create Phase 5-02 Plan: 3-pass question generation implementation
3. Create Phase 5-03 Plan: Pipeline integration and sequencing

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-03)
See: `.planning/REQUIREMENTS.md` (v1.3 requirements defined)
See: `.planning/ROADMAP.md` (phases 5-8 planned)

**Core value:** Users receive SCORM courses with comprehensive assessment coverage via Question Bank, separate SCO types for lessons and assessments, and randomized test generation.

---

*State tracking for GSD workflow*
*Last updated: 2026-04-03*
