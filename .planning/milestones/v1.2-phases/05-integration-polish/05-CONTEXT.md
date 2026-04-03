# Phase 5: Integration & Polish - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Final integration phase bringing together all v1 features (language selection, terminology localization, small document handling, user guidance workflow) into a production-ready system. Focus on end-to-end validation, documentation, and release preparation.

Scope: Integration testing, performance validation, documentation updates, and final polish — no new features, only integration of existing capabilities from Phases 1-4.

</domain>

<decisions>
## Implementation Decisions

### End-to-End Test Coverage
- **D-01:** Run 2 comprehensive E2E tests before release: (1) Russian document with structure guidance, (2) Kazakh document with complete preservation mode
- **D-02:** Test small document (3-5 pages) with safety/compliance content to verify 100% preservation
- **D-03:** Reuse existing test fixtures from `tests/fixtures/` — Russian DOCX and Kazakh PDF already available
- **D-04:** Test via Telegram bot flow (not just CLI) to validate full user journey

### Performance Benchmarking
- **D-05:** Document baseline metrics from prior phases, no new performance work required
- **D-06:** Measure: 10-page document → course generation under 5 minutes (acceptable threshold)
- **D-07:** Small document (<10 pages) preservation mode should not exceed 20% time increase per constraint
- **D-08:** Use existing Langfuse tracing to capture timing data — no additional instrumentation needed

### Documentation Updates
- **D-09:** Update README.md with new features: language selection, terminology, small doc mode, structure guidance
- **D-10:** Add `.env.example` comments for new Phase 3-4 configuration options
- **D-11:** Create usage summary in docs/ showing Telegram bot workflow with screenshots (optional, post-release)
- **D-12:** Document known limitations: manual language selection only (no auto-detection), max 3 structure modification rounds

### Final Polish & Quality Gates
- **D-13:** Run `uv run pytest` — all 60+ tests must pass (currently 41+ terminology tests, 25 guidance tests, small doc tests)
- **D-14:** Verify Russian and Kazakh translations have matching keys across ru.yaml and kk.yaml
- **D-15:** Check database migrations apply cleanly on fresh install (migration #1, #2 tested)
- **D-16:** Review INFO-level logs for operational messages, DEBUG for development
- **D-17:** No orphaned data cleanup required — proposed structures stored per-job and cleaned after approval/cancellation

### Release Readiness
- **D-18:** Success criteria: 2 successful E2E runs (ru + kk documents) with structure guidance workflow
- **D-19:** Phase 5 completes when: tests pass, README updated, no critical issues in logs
- **D-20:** Ready for user testing after Phase 5 — no additional gates beyond successful integration test

### the agent's Discretion
- Specific error message phrasing improvements
- Button emoji choices and ordering refinements
- Minor CSS adjustments for SCORM templates
- Documentation formatting and organization

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Prior Phase Contexts (Critical for Integration)
- `.planning/phases/01-project-cleanup-language-detection/01-CONTEXT.md` — Language selection system, D-07 through D-20
- `.planning/phases/02-terminology-anglicism-removal/02-CONTEXT.md` — Terminology glossaries, smart justification, D-01 through D-23
- `.planning/phases/03-small-document-handling/03-CONTEXT.md` — Detection logic, preservation mode, D-01 through D-23
- `.planning/phases/04-user-guidance-integration/04-CONTEXT.md` — Structure guidance workflow, D-01 through D-30

### Testing Infrastructure
- `.planning/codebase/TESTING.md` — Test patterns, fixtures, E2E test approach
- `tests/fixtures/` — Real Russian and Kazakh test documents
- `tests/test_terminology.py` — 19 terminology tests (Phase 2)
- `tests/test_small_document_handling.py` — Small doc detection and preservation tests (Phase 3)

### Code Conventions
- `.planning/codebase/CONVENTIONS.md` — Python 3.12 patterns, error handling, async patterns
- `.planning/codebase/STRUCTURE.md` — Directory layout, where to add integration code

### Requirements
- `.planning/REQUIREMENTS.md` — All v1 requirements (LANG, TERM, CONT, GUID, ORG, TEST series)

### Project Documentation
- `.planning/PROJECT.md` — Core value, constraints, success criteria
- `README.md` — User-facing documentation (to be updated)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Test fixtures** (`tests/fixtures/ru/`, `tests/fixtures/kk/`): Real documents for E2E testing
- **Translation system** (`src/scorm_agents/translations/`): Complete ru.yaml and kk.yaml with all keys
- **Bot handlers** (`src/scorm_agents/bot/handlers/`): Full workflow implemented — language, guidance, review
- **Small doc detection** (`src/scorm_agents/ingestion/pipeline.py`): Already integrated and tested
- **Database migrations** (`src/scorm_agents/bot/migrations.py`): Migration #1 (language column), #2 (structure columns) — both applied

### Established Patterns
- **E2E testing**: `tests/test_e2e_pipeline.py` — pattern for full pipeline tests with live infra
- **Integration tests**: Use in-memory SQLite, mock external services only
- **No mock tests policy**: All tests use real documents, real database, real LLM calls per PROJECT.md constraints
- **FSM state flow**: Language → Syllabus → Guidance (optional) → Review → Job creation

### Integration Points
- **Bot main.py**: All routers registered — language, upload, syllabus, structure handlers
- **Pipeline runner**: Checks `structure_approved` before content generation
- **Architect agent**: Accepts `guidance` parameter for seed structure
- **Ingestion pipeline**: Small doc detection runs before chunking
- **Renderer**: Uses `language` parameter for UI string localization

### Files to Validate
1. `README.md` — Update with Phase 1-4 features
2. `.env.example` — Add Phase 3 config options (SCORM_SMALL_DOC_*)
3. `docs/` — Optional: usage guide for Telegram bot
4. All tests pass: `uv run pytest`

</code_context>

<specifics>
## Specific Ideas

### E2E Test Documents
- Russian: Use existing `tests/fixtures/ru/*.docx` (corporate policy document)
- Kazakh: Use existing `tests/fixtures/kk/*.pdf` (safety instruction)
- Small doc: Any 3-5 page compliance document from fixtures

### Performance Baseline
- Prior phases demonstrate acceptable performance with current vLLM setup
- No optimization work required — integration phase focuses on validation only

### Documentation Priority
1. README.md updates (high priority — user-facing)
2. .env.example comments (medium priority — configuration reference)
3. docs/ usage guide (low priority — can be post-release)

</specifics>

<deferred>
## Deferred Ideas

### Reviewed Todos (not folded)
None — Phase 5 scope is integration only, no additional feature work.

### Post-Release Enhancements (v1.2 or v2)
- Visual course structure editor with drag-and-drop
- Save/load user structure templates
- Uzbek language support
- Advanced analytics dashboard
- Scheduled backup jobs
- Mobile-optimized SCORM templates

</deferred>

---

*Phase: 05-integration-polish*
*Context gathered: 2026-03-31*
*Note: All prior phases (1-4) complete and tested. Phase 5 focuses on integration validation and release preparation.*
