---
phase: 10
plan: 1
wave: 1
---

# Plan 10.1: Systemd Unit + Environment File

## Objective
Create a production-ready systemd service unit that runs the Telegram bot as a background daemon, with proper auto-restart, journal logging, environment file loading, and security hardening. Also create the environment file template that systemd loads.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/main.py
- .env.example
- Dockerfile (for reference on the entry point pattern)
- pyproject.toml

## Tasks

<task type="auto">
  <name>Create systemd service unit file</name>
  <files>deploy/scorm-agents.service</files>
  <action>
    Create `deploy/scorm-agents.service` with:
    - [Unit] section: Description, After=network-online.target, Wants=network-online.target
    - [Service] section:
      - Type=exec
      - User=gx10-5 (current user — runs in user's home directory)
      - WorkingDirectory=/home/gx10-5/projects/scorm_agents
      - ExecStart=/home/gx10-5/projects/scorm_agents/.venv/bin/python -m scorm_agents.bot.main
      - EnvironmentFile=/home/gx10-5/projects/scorm_agents/.env
      - Restart=on-failure
      - RestartSec=5
      - StandardOutput=journal
      - StandardError=journal
      - SyslogIdentifier=scorm-agents
      - Security hardening: NoNewPrivileges=true, ProtectSystem=strict, ProtectHome=read-only, ReadWritePaths for ./data
    - [Install] section: WantedBy=multi-user.target
    - Do NOT use `uv run` — point directly to the `.venv/bin/python` so systemd does not depend on uv being installed system-wide
    - Do NOT hardcode absolute paths in the unit file — use a template with commented instructions for customization
  </action>
  <verify>cat deploy/scorm-agents.service && systemd-analyze verify deploy/scorm-agents.service 2>&1 || true</verify>
  <done>Service unit file exists at deploy/scorm-agents.service with all required directives</done>
</task>

<task type="auto">
  <name>Create environment file template for systemd</name>
  <files>deploy/scorm-agents.env.example</files>
  <action>
    Create `deploy/scorm-agents.env.example` — a systemd-compatible env file (KEY=VALUE format, no `export`, no quotes around values).
    Copy all variables from `.env.example` but converted to systemd EnvironmentFile format.
    Add a header comment explaining that this is for systemd, not shell sourcing.
    Note: systemd EnvironmentFile does NOT support shell-style quoting or export statements.
  </action>
  <verify>grep -c "^SCORM_" deploy/scorm-agents.env.example</verify>
  <done>Environment file template exists with all SCORM_ variables in systemd-compatible format</done>
</task>

## Success Criteria
- [ ] `deploy/scorm-agents.service` is a valid systemd unit file
- [ ] `deploy/scorm-agents.env.example` contains all environment variables in systemd format
- [ ] Service unit uses direct `.venv/bin/python` (no uv dependency at runtime)
- [ ] Auto-restart on failure with 5s delay
- [ ] Journal logging configured (no file-based logging)
- [ ] Security hardening directives present
