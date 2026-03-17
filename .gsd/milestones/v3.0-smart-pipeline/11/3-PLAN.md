---
phase: 11
plan: 3
wave: 2
---

# Plan 11.3: Tests + Full Regression

## Objective
Write comprehensive tests for all Phase 11 changes and verify zero regressions across the full test suite.

## Context
- .gsd/phases/11/1-PLAN.md
- .gsd/phases/11/2-PLAN.md
- tests/test_phase9_dashboard.py (test pattern reference)
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/states.py
- src/scorm_agents/architect/agent.py
- src/scorm_agents/bot/pipeline_runner.py

## Tasks

<task type="auto">
  <name>Write Phase 11 test suite</name>
  <files>
    tests/test_phase11_syllabus_config.py
  </files>
  <action>
    Create `tests/test_phase11_syllabus_config.py` with the following test categories:

    **DB tests** (async, using temp DB fixture like test_phase9):
    - `test_upsert_syllabus_config_creates`: upsert creates a new config
    - `test_upsert_syllabus_config_updates`: upsert on same user_id updates values
    - `test_get_syllabus_config`: retrieves stored values correctly
    - `test_get_syllabus_config_not_found`: returns None for unknown user
    - `test_delete_syllabus_config`: deletes and subsequent get returns None

    **FSM state tests** (sync imports):
    - `test_syllabus_config_states_importable`: states are importable and have correct substates
    - `test_syllabus_config_states_are_states_group`: verify StateGroup structure

    **Architect prompt tests** (sync):
    - `test_build_system_prompt_no_constraints`: default prompt unchanged (backward compat)
    - `test_build_system_prompt_with_hours_and_sections`: constraints section appended
    - `test_build_system_prompt_with_goals_and_constraints`: both goals and constraints in prompt

    **Syllabus display tests** (sync):
    - `test_pluralize_lessons`: test all Russian plural forms (1, 2, 5, 11, 21, 22)
    - `test_build_syllabus_compact`: generates correct HTML for a sample CourseStructure
    - `test_build_module_detail`: generates correct detail for a sample Module

    **Model tests** (sync):
    - `test_syllabus_config_model`: SyllabusConfig model instantiation and defaults

    Follow existing test patterns:
    - Use `pytest_asyncio.fixture` for DB
    - Use `tempfile.TemporaryDirectory` for DB path
    - Use `@pytest.mark.asyncio` for async tests
    - Import from public API of each module
  </action>
  <verify>uv run pytest tests/test_phase11_syllabus_config.py -v</verify>
  <done>All Phase 11 tests pass.</done>
</task>

<task type="auto">
  <name>Run full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the full test suite to verify zero regressions:
    ```
    uv run pytest tests/ -v --tb=short
    ```
    
    Expected: All 156+ tests pass (plus new Phase 11 tests), with only the 1 known pre-existing e2e failure.
    
    If any regressions found:
    - Fix immediately
    - Re-run affected test files
    - Re-run full suite to confirm fix
  </action>
  <verify>uv run pytest tests/ -v --tb=short 2>&1 | tail -5</verify>
  <done>Full regression passes: 170+ tests pass (156 existing + ~15 new), 1 known pre-existing e2e failure, zero new failures.</done>
</task>

## Success Criteria
- [ ] All Phase 11 tests pass (15/15)
- [ ] Full regression: all existing tests pass
- [ ] Zero new failures
