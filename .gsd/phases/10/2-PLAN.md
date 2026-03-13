---
phase: 10
plan: 2
wave: 1
---

# Plan 10.2: Operator Convenience Script + Tests

## Objective
Create a shell script with `install`, `start`, `stop`, `restart`, `status`, `logs` subcommands for operator convenience. Add tests to verify the service artifacts exist and are well-formed.

## Context
- .gsd/SPEC.md
- deploy/scorm-agents.service (created in Plan 10.1)
- deploy/scorm-agents.env.example (created in Plan 10.1)
- tests/ (existing test infrastructure)
- tests/conftest.py

## Tasks

<task type="auto">
  <name>Create operator convenience script</name>
  <files>deploy/manage.sh</files>
  <action>
    Create `deploy/manage.sh` — a Bash script with subcommands:
    - `install` — copies .service to /etc/systemd/system/, runs daemon-reload, enables the service. Copies .env to the project's .env if not present. Prints instructions.
    - `start` — systemctl start scorm-agents
    - `stop` — systemctl stop scorm-agents
    - `restart` — systemctl restart scorm-agents
    - `status` — systemctl status scorm-agents
    - `logs` — journalctl -u scorm-agents -f (follow mode)
    - `logs-since [time]` — journalctl -u scorm-agents --since [time]
    - `uninstall` — stops, disables, removes .service file, daemon-reload
    - No arguments: show usage help
    - Must be executable (chmod +x)
    - Use `sudo` only for systemctl commands that need root (install, start, stop, restart, uninstall)
    - Script should detect its own location to find the .service and .env files relative to itself
  </action>
  <verify>bash deploy/manage.sh --help || bash deploy/manage.sh</verify>
  <done>Script runs, shows help text, and all subcommands are implemented</done>
</task>

<task type="auto">
  <name>Write Phase 10 test suite</name>
  <files>tests/test_phase10_service.py</files>
  <action>
    Create test file that validates the deploy artifacts without requiring systemd (pure file-based tests):
    - test_service_unit_exists: assert deploy/scorm-agents.service exists
    - test_service_unit_has_required_sections: parse .service file, verify [Unit], [Service], [Install] sections exist
    - test_service_unit_exec_start: verify ExecStart contains "python -m scorm_agents.bot.main"
    - test_service_unit_restart_policy: verify Restart=on-failure
    - test_service_unit_journal_logging: verify StandardOutput=journal
    - test_env_example_exists: assert deploy/scorm-agents.env.example exists
    - test_env_example_variables: verify all required SCORM_ variables are present
    - test_manage_script_exists: assert deploy/manage.sh exists and is executable
    - test_manage_script_help: run `bash deploy/manage.sh` and check for usage output
    - Run full regression after: `uv run pytest tests/ -x --timeout=30`
  </action>
  <verify>uv run pytest tests/test_phase10_service.py -v</verify>
  <done>All Phase 10 tests pass, full regression passes with zero new failures</done>
</task>

## Success Criteria
- [ ] `deploy/manage.sh` exists, is executable, and shows usage when run without arguments
- [ ] All 9 Phase 10 tests pass
- [ ] Full regression passes (128+ tests, zero new failures)
