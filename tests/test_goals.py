"""Unit tests for user-defined course goals (Phase 3)."""

import inspect
import subprocess


def test_system_prompt_includes_goals_when_provided():
    """When goals are provided, the prompt contains the goals section."""
    from scorm_agents.architect.agent import SYSTEM_PROMPT, build_system_prompt

    goals = ["Safety procedures", "Equipment handling"]
    prompt = build_system_prompt(goals)

    assert "User-Defined Learning Goals" in prompt
    assert "Safety procedures" in prompt
    assert "Equipment handling" in prompt
    # Original SYSTEM_PROMPT should be a prefix
    assert prompt.startswith(SYSTEM_PROMPT)


def test_system_prompt_unchanged_when_no_goals():
    """When goals are None or empty, the prompt is exactly SYSTEM_PROMPT."""
    from scorm_agents.architect.agent import SYSTEM_PROMPT, build_system_prompt

    assert build_system_prompt(None) == SYSTEM_PROMPT
    assert build_system_prompt([]) == SYSTEM_PROMPT


def test_cli_help_shows_goal_option():
    """The create --help output contains --goal."""
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "create", "--help"],
        capture_output=True,
        text=True,
    )
    assert "--goal" in result.stdout


def test_run_architect_signature_has_goals():
    """run_architect() function signature includes a 'goals' parameter."""
    from scorm_agents.architect.agent import run_architect

    sig = inspect.signature(run_architect)
    assert "goals" in sig.parameters
    # Should default to None
    param = sig.parameters["goals"]
    assert param.default is None
