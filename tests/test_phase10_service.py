"""Tests for Phase 10 — Systemd Service Packaging.

Validates that deploy artifacts (service unit, env template, manage.sh)
exist and are well-formed. Pure file-based tests — no systemd required.
"""

from __future__ import annotations

import configparser
import os
import stat
import subprocess

import pytest

# All paths relative to the project root (two levels up from tests/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPLOY_DIR = os.path.join(PROJECT_ROOT, "deploy")
SERVICE_FILE = os.path.join(DEPLOY_DIR, "scorm-agents.service")
ENV_EXAMPLE = os.path.join(DEPLOY_DIR, "scorm-agents.env.example")
MANAGE_SCRIPT = os.path.join(DEPLOY_DIR, "manage.sh")


# ── Service unit file tests ──────────────────────────────────────────


class TestServiceUnit:
    """Tests for deploy/scorm-agents.service."""

    def test_service_unit_exists(self):
        """Service unit file must exist."""
        assert os.path.isfile(SERVICE_FILE), f"Missing: {SERVICE_FILE}"

    def test_service_unit_has_required_sections(self):
        """Service unit must have [Unit], [Service], and [Install] sections."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        for section in ("Unit", "Service", "Install"):
            assert section in parser.sections(), f"Missing [{section}] section"

    def test_service_unit_exec_start(self):
        """ExecStart must use python -m scorm_agents.bot.main."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        exec_start = parser.get("Service", "ExecStart")
        assert "python -m scorm_agents.bot.main" in exec_start

    def test_service_unit_no_uv_dependency(self):
        """ExecStart must NOT use uv run (no runtime uv dependency)."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        exec_start = parser.get("Service", "ExecStart")
        assert "uv run" not in exec_start
        assert "uv " not in exec_start

    def test_service_unit_restart_policy(self):
        """Restart must be on-failure."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        assert parser.get("Service", "Restart") == "on-failure"

    def test_service_unit_journal_logging(self):
        """StandardOutput and StandardError must be journal."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        assert parser.get("Service", "StandardOutput") == "journal"
        assert parser.get("Service", "StandardError") == "journal"

    def test_service_unit_security_hardening(self):
        """Security hardening directives must be present."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        assert parser.get("Service", "NoNewPrivileges") == "true"
        assert parser.get("Service", "ProtectSystem") == "strict"

    def test_service_unit_syslog_identifier(self):
        """SyslogIdentifier must be scorm-agents."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(SERVICE_FILE)
        assert parser.get("Service", "SyslogIdentifier") == "scorm-agents"


# ── Environment file tests ───────────────────────────────────────────


class TestEnvExample:
    """Tests for deploy/scorm-agents.env.example."""

    def test_env_example_exists(self):
        """Environment example file must exist."""
        assert os.path.isfile(ENV_EXAMPLE), f"Missing: {ENV_EXAMPLE}"

    def test_env_example_has_required_variables(self):
        """All required SCORM_ variables must be present."""
        with open(ENV_EXAMPLE) as f:
            content = f.read()

        required = [
            "SCORM_LLM_BASE_URL",
            "SCORM_LLM_MODEL",
            "SCORM_LLM_API_KEY",
            "SCORM_EMBEDDING_BASE_URL",
            "SCORM_EMBEDDING_MODEL",
            "SCORM_RERANKER_BASE_URL",
            "SCORM_RERANKER_MODEL",
            "SCORM_CHROMA_PERSIST_DIR",
            "SCORM_OUTPUT_DIR",
            "SCORM_TELEGRAM_BOT_TOKEN",
            "SCORM_TELEGRAM_ADMIN_IDS",
            "SCORM_TELEGRAM_DB_PATH",
            "SCORM_LANGFUSE_ENABLED",
        ]

        for var in required:
            assert var in content, f"Missing variable: {var}"

    def test_env_example_no_export_statements(self):
        """Systemd env files must not contain 'export' statements."""
        with open(ENV_EXAMPLE) as f:
            for lineno, line in enumerate(f, 1):
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    assert not stripped.startswith("export "), (
                        f"Line {lineno}: systemd env files must not use 'export'"
                    )

    def test_env_example_no_shell_quotes(self):
        """Values must not be shell-quoted (systemd treats quotes literally)."""
        with open(ENV_EXAMPLE) as f:
            for lineno, line in enumerate(f, 1):
                stripped = line.strip()
                if stripped and not stripped.startswith("#") and "=" in stripped:
                    _key, _, value = stripped.partition("=")
                    # Empty values are OK (e.g. SCORM_TELEGRAM_BOT_TOKEN=)
                    if value:
                        assert not (value.startswith('"') and value.endswith('"')), (
                            f"Line {lineno}: remove quotes — systemd reads them literally"
                        )
                        assert not (value.startswith("'") and value.endswith("'")), (
                            f"Line {lineno}: remove quotes — systemd reads them literally"
                        )

    def test_env_example_variable_count(self):
        """Must have at least 20 SCORM_ variables."""
        with open(ENV_EXAMPLE) as f:
            scorm_vars = [
                l for l in f if l.strip().startswith("SCORM_") and "=" in l
            ]
        assert len(scorm_vars) >= 20, (
            f"Expected ≥20 SCORM_ variables, got {len(scorm_vars)}"
        )


# ── Manage script tests ─────────────────────────────────────────────


class TestManageScript:
    """Tests for deploy/manage.sh."""

    def test_manage_script_exists(self):
        """manage.sh must exist."""
        assert os.path.isfile(MANAGE_SCRIPT), f"Missing: {MANAGE_SCRIPT}"

    def test_manage_script_is_executable(self):
        """manage.sh must have the executable bit set."""
        mode = os.stat(MANAGE_SCRIPT).st_mode
        assert mode & stat.S_IXUSR, "manage.sh is not executable (user)"

    def test_manage_script_help_output(self):
        """Running manage.sh with no args shows usage text."""
        result = subprocess.run(
            ["bash", MANAGE_SCRIPT],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0
        assert "Usage" in result.stdout
        assert "install" in result.stdout
        assert "start" in result.stdout
        assert "stop" in result.stdout
        assert "logs" in result.stdout
