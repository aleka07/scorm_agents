---
phase: 3
plan: 2
wave: 2
---

# Plan 3.2: Interactive Goal Prompt + Unit Tests

## Objective
When `--goal` is NOT provided on the CLI, prompt the user interactively to enter
learning goals before the architect runs. Add unit tests that verify goal threading
and prompt injection without requiring live LLM/infra.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 3 description)
- src/scorm_agents/cli.py (modified in Plan 3.1)
- src/scorm_agents/architect/agent.py (modified in Plan 3.1)
- tests/test_e2e_pipeline.py (existing test patterns)
- tests/test_tracing.py (existing test patterns)

## Tasks

<task type="auto">
  <name>Add interactive goal prompt to CLI</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    1. In the `create` command, after printing initial info and before Stage 1
       (ingestion), add an interactive goal collection step:
       - If `goal` is None or empty AND `config` is None (auto-structure mode):
         ```
         typer.echo("\n📋 Enter learning goals to guide the course structure.")
         typer.echo("   (Enter one per line, blank line to finish, or press Enter to skip)\n")
         goals = []
         while True:
             line = typer.prompt("  Goal", default="", show_default=False)
             if not line:
                 break
             goals.append(line)
         if not goals:
             goals = None
         ```
       - If `goal` is provided via CLI flag, use those directly.
       - If `config` is provided, skip goals entirely (YAML override).
    2. Pass the collected goals to `_interactive_architect_loop(goals=goals, ...)`.
    — Avoid importing anything new; this is pure Typer interaction.
  </action>
  <verify>uv run python -c "from scorm_agents.cli import app; print('CLI OK')"</verify>
  <done>Interactive goal prompt appears when no --goal flag and no --config; goals are collected and forwarded</done>
</task>

<task type="auto">
  <name>Write unit tests for goal threading</name>
  <files>tests/test_goals.py</files>
  <action>
    1. Create `tests/test_goals.py` with these test cases:

    **test_system_prompt_includes_goals_when_provided**
    - Import `SYSTEM_PROMPT` from `architect.agent`.
    - Build the expected augmented prompt by appending the goals section.
    - Verify the augmented prompt contains "User-Defined Learning Goals"
      and each goal text.

    **test_system_prompt_unchanged_when_no_goals**
    - Verify that when goals is None or empty, the prompt equals SYSTEM_PROMPT.

    **test_cli_help_shows_goal_option**
    - Use `subprocess.run(["uv", "run", "scorm-agents", "create", "--help"])`
    - Assert "--goal" appears in stdout.

    **test_run_architect_signature_has_goals**
    - `inspect.signature(run_architect)` includes `goals` parameter.

    2. Use a helper that builds the prompt the same way agent.py does
       (import the builder function or replicate its logic in tests).
    — No mocking of LLM calls needed — these are pure unit tests.
  </action>
  <verify>uv run pytest tests/test_goals.py -v</verify>
  <done>4+ tests pass covering goal prompt injection, CLI flag, and signature</done>
</task>

## Success Criteria
- [ ] Interactive prompt appears when running without --goal and without --config
- [ ] User can enter 0+ goals interactively (empty = skip)
- [ ] All new tests pass: `uv run pytest tests/test_goals.py -v`
- [ ] All existing tests still pass: `uv run pytest tests/ -v`
- [ ] Full test count ≥ 22 (18 existing + 4 new)
