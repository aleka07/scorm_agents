---
gsd_state_version: 1.0
milestone: v1.1
milestone_name: milestone
current_phase: 01
status: in_progress
last_updated: "2026-03-31T11:35:00.000Z"
progress:
  total_phases: 5
  completed_phases: 0
  total_plans: 4
  completed_plans: 3
---

# State: SCORM Agents — Language & UX Enhancement

**Milestone:** v1.1 Language & UX  
**Current Phase:** 01
**Last Updated:** 2026-03-31

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2025-03-31)

**Core value:** Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

**Current focus:** Phase 01 — Cleanup & Language Detection

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 1 | Cleanup & Language Detection | 🔄 In Progress | 2026-03-31 | — |
| 2 | Terminology & Anglicism Removal | 🔒 Blocked | — | — |
| 3 | Small Document Handling | 🔒 Blocked | — | — |
| 4 | User Guidance Integration | 🔒 Blocked | — | — |
| 5 | Integration & Polish | 🔒 Blocked | — | — |

---

## Current Blockers

None. Phase 1 is 75% complete.

---

## Completed Work

- [x] Project initialization
- [x] Git checkpoint created (a1e0d72)
- [x] Planning documents created
- [x] Requirements defined (38 v1 requirements)
- [x] Roadmap created (5 phases)
- [x] **Plan 01-02 complete** — Translation infrastructure for Russian and Kazakh
  - Russian translation file (ru.yaml) with all required keys
  - Kazakh translation file (kk.yaml) with matching structure
  - Translation loader module with dot-notation access, caching, fallback
  - Commits: ed996d1, 057e51c, 5e1776c
- [x] **Plan 01-03 complete** — Bot integration for language selection
  - LanguageStates FSM group with `selecting` state
  - Language selection keyboard with 🇷🇺 Русский / 🇰🇿 Қазақша buttons
  - Database schema extended with `language` column (default 'ru')
  - Language selection handlers (`language.py`) with DB persistence
  - Upload flow modified to transition to language selection
  - Flow: Upload → Language selection → Syllabus config → Processing
  - Satisfies: LANG-02, LANG-03, D-08, D-09, D-10, D-11
  - Commits: 66e0503, d5d1302, 596109d, 4282b9a, 5d0f022

---

## Active Work

Plan 01-03 complete. Next: Plan 01-04 — Testing infrastructure.

### In Progress

- [ ] Awaiting execution of Plan 01-04 (Testing: real documents in ru/kk fixtures)

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2025-03-31 | Initialize GSD planning | Project needs structured approach | ✓ Committed |
| 2025-03-31 | Create checkpoint commit | Safety rollback point | ✓ Committed |
| 2025-03-31 | 5-phase roadmap | Logical dependency grouping | ✓ Committed |
| 2026-03-31 | Use YAML for translations | Supports comments for translators (D-15) | ✓ Committed |
| 2026-03-31 | Cache translations at startup | Avoid I/O overhead on every message | ✓ Committed |
| 2026-03-31 | Russian as default fallback | Most common user language | ✓ Committed |
| 2026-03-31 | Store language in syllabus_config table | Single table keeps config atomic | ✓ Committed |
| 2026-03-31 | Language selection after upload, before syllabus config | Natural flow: content first, then customize | ✓ Committed |

---

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Language detection inaccuracy | High | Medium | Add manual override, test with diverse docs |
| Project cleanup breaks code | High | Low | Checkpoint commit, incremental moves |
| UX complexity in guidance | Medium | Medium | User testing early in Phase 4 |
| Performance regression | Medium | Low | Benchmark before/after |

---

## Next Actions

1. Execute Plan 01-04 — Testing: Real documents in tests/fixtures/ru/ and tests/fixtures/kk/
2. Transition to Phase 2 — Terminology & Anglicism Removal

---

## Notes

- Project is brownfield with existing codebase map in `.planning/codebase/`
- Russian and Kazakh are priority languages (not English optimization)
- Small compliance documents are critical use case
- User guidance is essential for accuracy

---

*State tracking for GSD workflow*
