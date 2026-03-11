---
phase: 2
plan: 1
wave: 1
---

# Plan 2.1: Langfuse Foundation

## Objective
Add the `langfuse` Python package as a dependency, introduce configuration settings for Langfuse credentials, and create a `tracing.py` module that provides a reusable `CallbackHandler` factory. This plan establishes the foundation so Plan 2.2 can instrument every LLM call site without repeating boilerplate.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 2 description)
- src/scorm_agents/config.py — existing Settings class (pydantic-settings)
- src/scorm_agents/clients/llm.py — `create_llm()` factory
- src/scorm_agents/clients/embeddings.py — `create_embeddings()` factory

## Tasks

<task type="auto">
  <name>Add langfuse dependency</name>
  <files>pyproject.toml</files>
  <action>
    Add `"langfuse"` to `dependencies` list in `pyproject.toml`.
    Run `uv sync` to install.
  </action>
  <verify>python -c "from langfuse.langchain import CallbackHandler; print('OK')"</verify>
  <done>langfuse importable in the project venv</done>
</task>

<task type="auto">
  <name>Add Langfuse settings to config.py</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    Add the following fields to the `Settings` class:

    ```python
    # Langfuse Observability (optional — disabled by default)
    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"
    ```

    These map to env vars `SCORM_LANGFUSE_ENABLED`, `SCORM_LANGFUSE_PUBLIC_KEY`, etc.
    The `enabled` flag ensures the pipeline works identically when Langfuse is not configured.
  </action>
  <verify>python -c "from scorm_agents.config import Settings; s=Settings(); print(s.langfuse_enabled)"</verify>
  <done>Settings class has all four Langfuse fields with correct defaults</done>
</task>

<task type="auto">
  <name>Create tracing.py module</name>
  <files>src/scorm_agents/tracing.py [NEW]</files>
  <action>
    Create `src/scorm_agents/tracing.py` with:

    1. `get_langfuse_handler(settings: Settings) -> CallbackHandler | None`
       — Returns a Langfuse `CallbackHandler` when `settings.langfuse_enabled` is True.
       — Returns `None` when disabled, so call sites can use `callbacks=[h for h in [handler] if h]`.
       — Initializes the handler with `public_key`, `secret_key`, `host` from settings.
       — Catches import errors / connection failures gracefully (logs warning, returns None).

    2. `get_trace_url(handler: CallbackHandler | None) -> str | None`
       — Extracts and returns the Langfuse trace URL from the handler after a run.
       — Returns None if handler is None or no trace was recorded.

    Keep it simple — no caching, no global state. Each pipeline run gets a fresh handler.
  </action>
  <verify>python -c "from scorm_agents.tracing import get_langfuse_handler; print('OK')"</verify>
  <done>tracing.py exists with get_langfuse_handler and get_trace_url functions</done>
</task>

## Success Criteria
- [ ] `langfuse` is installed and importable
- [ ] `Settings` loads Langfuse config from env vars
- [ ] `get_langfuse_handler()` returns None when disabled, returns handler when enabled
- [ ] Existing tests still pass (`pytest tests/`)
