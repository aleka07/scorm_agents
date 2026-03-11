---
phase: 3
plan: 1
wave: 1
---

# Plan 3.1: Goal Threading — CLI Flag + Architect Agent Prompt Injection

## Objective
Add the `--goal` CLI flag and thread user-defined learning goals through the call
chain into the Architect Agent's system prompt. When goals are provided, the Agent
prioritises relevant topics, scopes modules to stated objectives, and filters
irrelevant content. The human-message sent to the agent also mentions goals so the
agent can reference them during exploration.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 3 description)
- src/scorm_agents/cli.py
- src/scorm_agents/architect/agent.py
- src/scorm_agents/architect/schema.py

## Tasks

<task type="auto">
  <name>Add --goal flag to CLI create command</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    1. Add a new Typer Option to the `create` command:
       ```python
       goal: list[str] | None = typer.Option(None, "--goal", help="Learning goal(s) to guide the architect (repeatable)")
       ```
       This allows `--goal "Safety procedures" --goal "Equipment handling"`.
    2. Pass `goals=goal` to `_interactive_architect_loop()`.
    3. Echo the goals at the top of the CLI output if provided:
       `🎯 Goals: Safety procedures, Equipment handling`
    4. Update `_interactive_architect_loop` to accept `goals: list[str] | None = None`
       and forward it to `run_architect()`.
    — Do NOT add an interactive prompt here (that's Plan 3.2).
  </action>
  <verify>uv run python -c "from scorm_agents.cli import app; print('CLI imports OK')"</verify>
  <done>CLI accepts --goal flag (repeatable), forwards goals to _interactive_architect_loop and run_architect</done>
</task>

<task type="auto">
  <name>Inject goals into Architect Agent system prompt</name>
  <files>src/scorm_agents/architect/agent.py</files>
  <action>
    1. Add `goals: list[str] | None = None` parameter to `run_architect()`.
    2. Build a dynamic system prompt:
       - Start with the existing SYSTEM_PROMPT constant.
       - If `goals` is provided and non-empty, append a new section:
         ```
         ## User-Defined Learning Goals

         The user has specified the following learning goals for this course.
         You MUST prioritise these topics when structuring the course:

         1. Safety procedures
         2. Equipment handling

         Focus modules and lessons on content that directly addresses these goals.
         Filter out document content that is not relevant to these objectives.
         ```
    3. Also update the HumanMessage to mention goals:
       - Without goals: keep existing message.
       - With goals: "Explore the documents and design a course structure focused on: {goals}"
    4. Use the dynamic prompt string in `create_react_agent(prompt=...)`.
    — IMPORTANT: Keep the original SYSTEM_PROMPT constant unchanged for tests.
  </action>
  <verify>uv run python -c "from scorm_agents.architect.agent import run_architect; import inspect; sig = inspect.signature(run_architect); assert 'goals' in sig.parameters; print('goals param present')"</verify>
  <done>run_architect accepts goals param, injects them into system prompt and human message</done>
</task>

## Success Criteria
- [ ] `scorm-agents create --help` shows `--goal` option
- [ ] `run_architect()` signature includes `goals: list[str] | None = None`
- [ ] When goals are provided, system prompt contains "User-Defined Learning Goals" section
- [ ] When goals are empty/None, system prompt is unchanged from current behavior
- [ ] All existing tests pass: `uv run pytest tests/ -v`
