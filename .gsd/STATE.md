# STATE.md — Project Memory

> **Last Updated**: 2026-03-11T12:58
> **Current Phase**: 2 (planned, NOT yet executed)
> **Status**: Plans written, Langfuse infra ready, execution not started

## Current Position
- **Milestone**: v1.1 — Observability & UX
- **Phase**: 2 — Langfuse Integration for Observability
- **Status**: 📋 PLANNED — ready for `/execute 2`

## What Is Done
- Phase 2 plans created: `.gsd/phases/2/1-PLAN.md` (wave 1) and `.gsd/phases/2/2-PLAN.md` (wave 2)
- Langfuse Docker stack running on this machine (docker ps confirms all containers healthy)
- Langfuse org "scorm-agents" + project "scorm-pipeline" created in UI
- API keys generated (see Langfuse Credentials below)

## What Is NOT Done (Execute Next)
- **Plan 2.1** (wave 1): Add `langfuse` dep to pyproject.toml, add Langfuse settings to `config.py`, create `tracing.py` module
- **Plan 2.2** (wave 2): Instrument all LLM call sites with callbacks, wire CLI `--langfuse` flag, expose trace URL, write tests
- **None of the code changes have been made yet**

## Langfuse Credentials
```
SCORM_LANGFUSE_PUBLIC_KEY=pk-lf-293adece-031a-4c63-a17c-65f3093c8920
SCORM_LANGFUSE_SECRET_KEY=sk-lf-79394c5c-5d5f-4db9-a20f-eb0215d1458b
SCORM_LANGFUSE_HOST=http://192.168.8.10:3000
SCORM_LANGFUSE_ENABLED=true
```
These should go into `.env` file (with SCORM_ prefix matching pydantic-settings config).

## Langfuse Infrastructure
- Web UI: http://192.168.8.10:3000 (langfuse/langfuse:3)
- Worker: localhost:3030 (langfuse/langfuse-worker:3)
- ClickHouse: localhost:8123/9000
- Postgres: localhost:5432
- Redis: localhost:6379
- MinIO: localhost:9090
- Login: admin@example.com (created during setup)

## Key Decisions (from planning)
- Langfuse disabled by default (`langfuse_enabled: bool = False`) — opt-in via env/flag
- Callback handler threaded explicitly (not global state) for testability
- Graceful degradation: pipeline works identically without Langfuse
- `from langfuse.langchain import CallbackHandler` — pass via `config={"callbacks": [handler]}` on `.ainvoke()` calls

## Previous Phase Summary
- **Phase 1** ✅ Complete + Verified: Pipeline transparency / progress visibility. Created `progress.py` with `ProgressEvent`, `StageTracker`, `ConsoleReporter`. 8 unit tests passing.

## Next Steps
1. `/execute 2` — Execute Phase 2 plans (start with Plan 2.1 wave 1, then Plan 2.2 wave 2)
2. `/verify 2` — Verify Langfuse traces appear in dashboard

## Blockers
- None
