# Plan 3.1 Summary: Goal Threading — CLI Flag + Architect Agent Prompt Injection

## What Was Done
- Added `--goal` repeatable CLI flag to `create` command in `cli.py`
- Goals are echoed at CLI startup when provided
- `_interactive_architect_loop` accepts and forwards `goals` param
- Created `build_system_prompt(goals)` helper in `architect/agent.py`
  - Returns unmodified `SYSTEM_PROMPT` when no goals
  - Appends "User-Defined Learning Goals" section when goals provided
- `run_architect()` now accepts `goals: list[str] | None = None`
- `HumanMessage` is customized to mention goals when provided

## Files Modified
- `src/scorm_agents/cli.py` — --goal flag, goal echoing, forwarding
- `src/scorm_agents/architect/agent.py` — build_system_prompt, run_architect goals param

## Verification
- `CLI imports OK` ✅
- `goals param present` in run_architect signature ✅
- `--goal` visible in help output ✅
- 19/20 tests pass (1 pre-existing e2e failure) ✅
