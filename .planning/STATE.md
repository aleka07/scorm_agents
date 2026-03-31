---
gsd_state_version: 1.0
milestone: v1.1
milestone_name: milestone
current_phase: 02
status: unknown
last_updated: "2026-03-31T09:28:45.715Z"
progress:
  total_phases: 5
  completed_phases: 2
  total_plans: 8
  completed_plans: 8
---

# State: SCORM Agents — Language & UX Enhancement

**Milestone:** v1.1 Language & UX  
**Current Phase:** 02
**Last Updated:** 2026-03-31

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2025-03-31)

**Core value:** Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

**Current focus:** Phase 02 — Terminology & Anglicism Removal

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 1 | Cleanup & Language Detection | ✅ Complete | 2026-03-31 | 2026-03-31 |
| 2 | Terminology & Anglicism Removal | ✅ Complete | 2026-03-31 | 2026-03-31 |
| 3 | Small Document Handling | 📝 Context Ready | — | — |
| 4 | User Guidance Integration | 🔒 Blocked | — | — |
| 5 | Integration & Polish | 🔒 Blocked | — | — |

---

## Current Blockers

None. Phase 2 complete. All terminology requirements satisfied. Ready for Phase 3.

---

## Completed Work

### Phase 01 — All Plans Complete

- [x] **Plan 01-01** — Project cleanup and reorganization
  - Archive non-essential files to `archive/`
  - Clean root directory
  - Update documentation
  - Commits: 0e78529, 84cad72, 28a6050

- [x] **Plan 01-02** — Translation infrastructure for Russian and Kazakh
  - Russian translation file (ru.yaml) with all required keys
  - Kazakh translation file (kk.yaml) with matching structure
  - Translation loader module with dot-notation access, caching, fallback
  - Commits: ed996d1, 057e51c

- [x] **Plan 01-03** — Bot integration for language selection
  - LanguageStates FSM group with `selecting` state
  - Language selection keyboard with 🇷🇺 Русский / 🇰🇿 Қазақша buttons
  - Database schema extended with `language` column (default 'ru')
  - Language selection handlers with DB persistence
  - Commits: 66e0503, d5d1302

- [x] **Plan 01-04** — Test infrastructure with real documents
  - Test fixtures: real Russian DOCX and Kazakh PDF documents
  - Async test fixtures in conftest.py
  - test_language_selection.py (language storage, translation lookup, real documents)
  - test_translations.py (YAML validation, key matching, loader functionality)
  - Language router registered in bot main.py
  - 22 tests passing
  - Satisfies: TEST-01, TEST-02, TEST-06, TEST-08, ORG-07
  - Commits: bc1c9bf, 9569d0d, f02043f, a9b6b79, afeb2af, d41a27a, ff0ed1b

### Quick Tasks — Completed

- [x] **Quick Task 260331-gdc** — Create DB migrations
  - SQLite migration system with version tracking
  - Automatic migration on startup via `init_db()`
  - Migration #1: Add `language` column to `syllabus_config`
  - 13 new tests validating migration behavior
  - All 38 bot tests passing (25 existing + 13 new)
  - SUMMARY: `.planning/quick/260331-gdc-create-db-migrations/260331-gdc-SUMMARY.md`
  - Commits: 5e6498c, 8eb4a0a, 59c6624

---

## Phase 02 — All Plans Complete

- [x] **Plan 02-01** — Terminology Glossary and Smart Justification CSS
  - Russian terminology section (ru.yaml) with 19 educational terms
  - Kazakh terminology section (kk.yaml) matching Russian structure
  - Smart justification CSS for Cyrillic typography
  - Satisfies: TERM-07, TERM-08, D-18 through D-20
  - SUMMARY: `.planning/phases/02-terminology-anglicism-removal/02-01-SUMMARY.md`
  - Commits: 4e67b1d, f95df5b, df86b7a

- [x] **Plan 02-02** — Renderer UI String Localization and Template Updates
  - _prepare_ui_strings() function for pre-translating UI strings
  - _apply_smart_justification() for paragraph CSS classes
  - render_lesson() with language parameter
  - lesson.html.j2 with parameterized UI strings (no hardcoded English)
  - Satisfies: TERM-04, TERM-11, D-18 through D-20
  - SUMMARY: `.planning/phases/02-terminology-anglicism-removal/02-02-SUMMARY.md`
  - Commits: fc6794a, b92754e, d76c7c7, d69c78f

- [x] **Plan 02-03** — Agent Prompt Localization and Pipeline Language Threading
  - PipelineState and LessonState with language field
  - Assessment agent with language parameter and terminology substitution
  - Architect agent with _build_system_prompt() and localized terms
  - Language threading from syllabus_config through all pipeline stages
  - Satisfies: TERM-01, TERM-02, TERM-03, TERM-05, TERM-06, TERM-09, TERM-10, D-08 through D-11
  - SUMMARY: `.planning/phases/02-terminology-anglicism-removal/02-03-SUMMARY.md`
  - Commits: 2760600, 713a1bf, dd33c25, 82ae0dc

- [x] **Plan 02-04** — Test Suite and Bot Integration
  - Test fixtures: expected_terminology.yaml with 19 required keys
  - Comprehensive test suite: 19 tests covering TERM-01 through TERM-11
  - Bot integration verified: language flows from DB → config → pipeline
  - Satisfies: TERM-07, TERM-08, TERM-09, TERM-10, TERM-11
  - SUMMARY: `.planning/phases/02-terminology-anglicism-removal/02-04-SUMMARY.md`
  - Commits: 9405c40, 8960f7d

## Active Work

None. All Phase 02 plans complete. Ready for Phase 03.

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
| 2026-03-31 | Quote boolean keys in YAML | Prevent YAML 'true:' from becoming Python True | ✓ Committed |
| 2026-03-31 | Language flows through pipeline state | Enables per-lesson localization with LangGraph Send API | ✓ Committed |
| 2026-03-31 | Dynamic prompt construction with get_text() | Eliminates anglicisms at the source (agent prompts) | ✓ Committed |

---

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Language detection inaccuracy | High | Medium | SKIP auto-detection per D-07, use manual selection |
| Project cleanup breaks code | High | Low | Checkpoint commit, incremental moves |
| UX complexity in guidance | Medium | Medium | User testing early in Phase 4 |
| Performance regression | Medium | Low | Benchmark before/after |

---

## Next Actions

1. Plan Phase 03: Small Document Handling
2. Implement document size detection and complete preservation mode

---

## Notes

- Phase 1 complete with all 4 plans executed
- Phase 2 complete with all 4 plans executed
- All TERM-01 through TERM-11 requirements satisfied
- Language threading fully implemented from DB through agents
- Terminology glossary integrated in all agent prompts
- Test infrastructure: 41 tests (22 existing + 19 new terminology tests)
- Language selection system fully integrated
- All D-07 through D-11 constraints satisfied
- 19 terminology keys per language in use across renderer and agents

---

*State tracking for GSD workflow*  
*Last updated: 2026-03-31*
