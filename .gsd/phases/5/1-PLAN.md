---
phase: 5
plan: 1
wave: 1
---

# Plan 5.1: V1.1 Integration Test Suite

## Objective
Create a comprehensive integration test that validates all four v1.1 features working together in a single pipeline run: (1) structured progress events are emitted for every stage, (2) Langfuse tracing produces a valid handler with callbacks threaded through, (3) `--goal` flag influences architect prompt construction, (4) light theme CSS renders with WCAG AA compliant colors. This test uses mocks for LLM calls to run without live infrastructure.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md
- tests/test_e2e_pipeline.py
- tests/test_tracing.py
- tests/test_progress.py
- tests/test_goals.py
- src/scorm_agents/progress.py
- src/scorm_agents/tracing.py
- src/scorm_agents/cli.py
- src/scorm_agents/scorm/templates/style.css

## Tasks

<task type="auto">
  <name>Create integration test for v1.1 features</name>
  <files>tests/test_v11_integration.py</files>
  <action>
    Create `tests/test_v11_integration.py` with the following test cases:

    1. **test_progress_events_emitted_for_all_stages** — Instantiate a ConsoleReporter, wire it as `on_progress` callback, simulate events for all 4 visual stages (INGESTION, ARCHITECT, CONTENT_GENERATION, PACKAGING), verify that `summary()` contains all stages and timings.

    2. **test_langfuse_handler_threads_to_pipeline_signature** — Verify that when `get_langfuse_handler()` returns a handler, it gets passed as `callbacks=[handler]` to `run_pipeline`, `ingest_documents`, `run_architect`, `write_lesson`, and `generate_lesson_assessment`. Use `inspect.signature` to confirm all accept `callbacks` with default `None`.

    3. **test_goal_flag_modifies_architect_system_prompt** — Call `build_system_prompt(goals=["Safety", "Equipment"])` and verify the output contains the goals section AND the original SYSTEM_PROMPT as prefix. Then call with `goals=None` and verify it equals SYSTEM_PROMPT exactly.

    4. **test_light_theme_css_wcag_aa_contrast** — Read `style.css` from the templates directory, extract CSS custom properties (design tokens), compute relative luminance and contrast ratios for text/background pairs, verify all meet WCAG AA minimum (4.5:1 for normal text, 3:1 for large text/UI components).

    5. **test_cli_create_help_shows_all_v11_flags** — Run `scorm-agents create --help` and assert all v1.1 flags are present: `--goal`, `--langfuse/--no-langfuse`, `--verbose`.

    6. **test_health_command_exists** — Run `scorm-agents --help` and verify the `health` command is listed.

    Do NOT mock progress or tracing internals unnecessarily — test real behavior where possible.
    Avoid flaky tests — no network calls, no filesystem side effects beyond /tmp.
  </action>
  <verify>uv run pytest tests/test_v11_integration.py -v</verify>
  <done>All 6 tests pass. No skips, no xfails.</done>
</task>

<task type="auto">
  <name>Run full unit test suite to verify no regressions</name>
  <files>tests/</files>
  <action>
    Run the entire test suite (excluding E2E tests that need live infra) to confirm no regressions from v1.1 changes.
  </action>
  <verify>uv run pytest tests/ -v --ignore=tests/test_e2e_pipeline.py</verify>
  <done>All existing tests pass with 0 failures. Total test count ≥ 27 (existing 23+ plus 6 new integration tests).</done>
</task>

## Success Criteria
- [ ] 6 new integration tests in `test_v11_integration.py` all pass
- [ ] Full test suite (minus E2E) passes with 0 failures
- [ ] No new dependencies added (tests use stdlib + existing packages only)
