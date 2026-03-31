---
gsd_state_version: 1.0
milestone: v1.1
milestone_name: milestone
current_phase: 5
status: in_progress
last_updated: "2026-03-31T20:45:00.000Z"
progress:
  total_phases: 5
  completed_phases: 4
  total_plans: 16
  completed_plans: 16
---

# State: SCORM Agents — Language & UX Enhancement

**Milestone:** v1.1 Language & UX  
**Current Phase:** 5
**Last Updated:** 2026-03-31
**Status:** Plan 05-04 complete — Critical language bug fixed

---

## Phase 05 — Plan 05-04 Complete

**Plan 05-04 executed:** Agent language respect fix (critical bug)
- ✅ Architect Agent: SYSTEM_PROMPT updated to use TARGET LANGUAGE
- ✅ Writer Agent: GENERATION_PROMPT updated, language parameter added
- ✅ Assessment Agent: system prompt updated with target language
- ✅ Summarizer: language parameter added to all functions, prompts templated
- ✅ Test suite: 22 tests verifying language respect
- All files modified successfully
- 22 tests passing

**Debug investigation resolved:** Language mismatch bug fixed
- Root cause: Agents instructed to use "SAME LANGUAGE as source documents"
- Fix: Updated all prompts to respect user-selected language (ru/kk)
- Debug log: `.planning/debug/language-detection-bug.md`

---

# State: SCORM Agents — Language & UX Enhancement

**Milestone:** v1.1 Language & UX  
**Current Phase:** 5
**Last Updated:** 2026-03-31
**Status:** Plan 05-04 created — Critical language bug fix ready for execution

---

## Phase 05 — New Plan Added

**Plan 05-04 created:** Agent language respect fix (critical bug)
- Files modified: architect/agent.py, writer/agent.py, assessment/agent.py, ingestion/summarizer.py, tests/test_agent_language_respect.py
- Wave: 1 (prerequisite for E2E testing)
- Status: Ready for execution
- See: `.planning/phases/05-integration-polish/05-04-PLAN.md`

---

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2025-03-31)

**Core value:** Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

**Current focus:** Phase 04 — User Guidance Integration

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 1 | Cleanup & Language Detection | ✅ Complete | 2026-03-31 | 2026-03-31 |
| 2 | Terminology & Anglicism Removal | ✅ Complete | 2026-03-31 | 2026-03-31 |
| 3 | Small Document Handling | 🔄 In Progress | 2026-03-31 | — |
| 4 | User Guidance Integration | 🔄 In Progress | 2026-03-31 | — |
| 5 | Integration & Polish | 🔒 Blocked | — | — |

---

## Current Blockers

None. Plan 04-04 complete. Phase 04 complete. Ready for Phase 05 — Integration & Polish.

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

### Phase 04 — Plan 04-04 Complete

- [x] **Plan 04-03** — Review and Modification Workflow
  - Architect Agent guidance parameter with prompt injection
  - LLM-powered structure modification agent (`modify_structure`)
  - Review keyboard builders: `structure_review_keyboard`, `structure_modification_keyboard`
  - Review handlers: approve, modify, cancel with FSM state management
  - Iteration limit enforcement (max 3 rounds)
  - Bilingual translation strings (16 keys × 2 languages)
  - Satisfies: GUID-04, GUID-05, GUID-06, GUID-07
  - SUMMARY: `.planning/phases/04-user-guidance-integration/04-03-SUMMARY.md`
  - Commits: 12630ca, d53b508, fa3d20e, 0b57bbe, dd54280

- [x] **Plan 04-04** — Integration and Testing
  - Structure router registered in bot main.py
  - Pipeline runner checks for approved structure before Architect
  - Architect call with timeout handling in structure.py
  - 25 tests covering GUID-01 through GUID-08
  - All imports verified, all tests passing
  - Satisfies: GUID-01, GUID-02, GUID-03, GUID-08
  - SUMMARY: `.planning/phases/04-user-guidance-integration/04-04-SUMMARY.md`
  - Commits: e029a60, 9ef2a63, 0774404, 543833f, 2541310

**Phase 04 Complete.** All 8 GUID requirements satisfied.
**Next:** Phase 05 — Integration & Polish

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
| 2026-03-31 | OR condition for small document detection (D-05) | Document is small if EITHER page count OR word count threshold met | ✓ Committed |
| 2026-03-31 | Function return tuples for destructuring | Clean integration into pipeline code without intermediate variables | ✓ Committed |
| 2026-03-31 | StructureGuidanceStates FSM with 3 states | Collecting → Reviewing → Modifying → Approved flow for human-in-the-loop | ✓ Committed |
| 2026-03-31 | Guidance collection as optional step | User can skip guidance; AI decides structure autonomously if no input | ✓ Committed |
| 2026-03-31 | Guidance as seed/recommendation not strict requirement | Architect needs flexibility to create best educational structure per D-08 | ✓ Committed |
| 2026-03-31 | LLM-powered modification not structured NLP | More natural for users, handles complex requests per D-16 | ✓ Committed |
| 2026-03-31 | Max 3 modification rounds per D-17 | Balance user control with practical limits | ✓ Committed |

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

1. Execute Plan 03-02: Pipeline Integration — integrate detection into chunking pipeline
2. Execute Plan 03-03: Preservation Mode Integration — apply strategy to actual chunking
3. Execute Plan 03-04: Test Suite — verify detection and preservation behavior

---

## Notes

- Phase 3 started with Plan 03-01 complete
- Configuration infrastructure: 4 new settings fields with defaults
- Detection functions: hybrid page/word count algorithm implemented
- Requirements CONT-01, CONT-04, CONT-05 satisfied
- Ready for Plan 03-02: Pipeline Integration
- All TERM-01 through TERM-11 requirements satisfied
- Language threading fully implemented from DB through agents
- Terminology glossary integrated in all agent prompts
- Test infrastructure: 41 tests (22 existing + 19 new terminology tests)
- Language selection system fully integrated
- All D-07 through D-11 constraints satisfied
- 19 terminology keys per language in use across renderer and agents
- **Plan 04-02 Complete**: FSM states for guidance collection implemented
- StructureGuidanceStates with collecting/reviewing/modifying ready for 04-03
- Guidance collection handlers support text and file upload
- Integration with upload.py redirects to guidance after sections selection
- **Plan 04-03 Complete**: Review and modification workflow implemented
- Architect Agent accepts guidance parameter with prompt injection
- LLM-powered structure modification with natural language requests
- Review handlers: approve/modify/cancel with iteration tracking
- 3-round modification limit enforced per D-17
- Bilingual UI for all review and modification elements
- Requirements GUID-04, GUID-05, GUID-06, GUID-07 satisfied
- **Plan 04-04 Complete**: Integration and Testing
- Structure router registered in bot main.py
- Pipeline runner checks for approved structure before calling Architect
- Timeout handling with "Still working..." message per D-29
- 25 comprehensive tests covering GUID-01 through GUID-08
- All 8 GUID requirements satisfied
- Phase 04 complete, ready for Phase 05 — Integration & Polish

---

*State tracking for GSD workflow*  
*Last updated: 2026-03-31*
