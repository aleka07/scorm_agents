---
phase: 4
plan: 3
wave: 2
---

# Plan 4.3: Tests + Full Regression

## Objective
Write Phase 4 tests mirroring the TestPerLessonDocIds pattern from Phase 13, covering schema, parsing, prompt injection, fallback, and pipeline routing. Run full regression suite.

## Context
- .gsd/phases/4/RESEARCH.md (section 5 — test patterns)
- tests/test_phase13_rag_context_isolation.py (TestPerLessonDocIds pattern)
- src/scorm_agents/architect/schema.py
- src/scorm_agents/architect/agent.py
- src/scorm_agents/writer/agent.py

## Tasks

<task type="auto">
  <name>Write test_phase4_architect_writer_integration.py</name>
  <files>tests/test_phase4_architect_writer_integration.py</files>
  <action>
    Create `tests/test_phase4_architect_writer_integration.py` with these test classes:

    **TestRelevantHeadingsSchema** (3 tests):
    1. `test_lesson_has_relevant_headings_default` — `Lesson(title='X').relevant_headings == []`
    2. `test_from_dict_parses_relevant_headings` — `_from_dict({"relevant_headings": ["H1", "H2"]})` → field populated
    3. `test_from_dict_missing_relevant_headings` — `_from_dict({})` → field is `[]` (backward compat)

    **TestArchitectPrompt** (1 test):
    4. `test_system_prompt_includes_relevant_headings` — assert `"relevant_headings"` in `SYSTEM_PROMPT`

    **TestQueryAugmentation** (2 tests):
    5. `test_generate_queries_with_headings_includes_hint` — Mock LLM, call `_generate_queries(relevant_headings=["Ch 3"])`, assert prompt contains "Focus your queries on content from these document sections" AND "Ch 3"
    6. `test_generate_queries_without_headings_no_hint` — Call with `relevant_headings=None`, assert prompt does NOT contain "Focus your queries"

    **TestWriteCourseIntegration** (2 tests):
    7. `test_write_course_passes_relevant_headings` — Create CourseStructure with lesson having `relevant_headings=["H1"]`, mock `write_lesson`, call `write_course`, assert `write_lesson` called with `relevant_headings=["H1"]`
    8. `test_write_course_empty_headings_passes_none` — Lesson with `relevant_headings=[]`, assert `write_lesson` called with `relevant_headings=None`

    Follow Phase 13 test patterns:
    - Use `unittest.mock.patch` and `AsyncMock`
    - Use `@pytest.mark.asyncio` for async tests
    - Import from production modules
  </action>
  <verify>uv run pytest tests/test_phase4_architect_writer_integration.py -v</verify>
  <done>8 tests pass covering schema, parsing, prompt injection, fallback, and pipeline routing</done>
</task>

<task type="auto">
  <name>Run full regression suite</name>
  <files>tests/</files>
  <action>
    Run the complete test suite to verify no regressions:
    ```bash
    uv run pytest tests/ -x -q
    ```
    
    If any test fails, diagnose and fix — the failure is likely a test that hardcodes the `write_lesson` signature or `_generate_queries` parameters.
    
    Check specifically:
    - Tests that mock `write_lesson` — may need `relevant_headings` in expected calls
    - Tests that call `_generate_queries` directly — may need the new parameter
  </action>
  <verify>uv run pytest tests/ -x -q</verify>
  <done>Full test suite passes with 0 failures</done>
</task>

## Success Criteria
- [ ] 8 new tests in `test_phase4_architect_writer_integration.py` all pass
- [ ] Full regression suite passes with 0 failures
